"""The one place Helix talks to a language model.

Every LLM-assisted step in the platform goes through here, which buys three
things that are hard to retrofit:

* **One seam to swap.** A model is repointed in the catalogue, not in code.
* **Token accounting in one place**, so cost attribution is not a per-call
  discipline that decays.
* **A documented degradation on every call.** `complete()` returns a result
  that says whether a model answered or whether the deterministic fallback did.
  Nothing in the platform hard-requires a model — a flow that becomes
  undemonstrable the moment a key expires is not a product.

The wire is OpenAI's `/v1/chat/completions`, because every provider worth
supporting speaks it. Where they differ is the base URL and the key.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Completion:
    """What came back, and **who produced it**.

    `by_model` is the field that matters: a caller must be able to tell a real
    answer from a fallback, because presenting a scripted default as a model's
    reasoning is how a demo silently stops being one.
    """

    text: str
    by_model: bool
    model_name: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
    fallback_reason: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


#: Model names that are embedding models. Matched case-insensitively as
#: substrings, because a deployment is routinely named
#: `prod-text-embedding-3-small-eastus` and an exact list would miss it.
_EMBEDDING_HINTS = (
    "embedding", "embed", "text-embedding", "bge-", "gte-", "e5-",
    "voyage", "nomic-embed", "mxbai-embed", "all-minilm",
)


def is_embedding_model(model_name: str | None) -> bool:
    """Whether this name denotes an embedding model.

    A name test rather than a capability lookup, because the operator types the
    model name into a free-text field — a deployment can be called anything, and
    the registration has no reliable declaration of kind to read.
    """
    return any(h in (model_name or "").lower() for h in _EMBEDDING_HINTS)


def probe(*, base_url: str, api_key: str | None, model_name: str,
          timeout: int = 20) -> dict[str, Any]:
    """Call the endpoint once, minimally, to see whether it answers.

    Deliberately a real call rather than a `/models` listing: a key can list
    models it is not entitled to invoke, so listing proves less than the one
    thing the platform actually needs to know.

    **The call has to match the kind of model.** An embedding model cannot be
    sampled, and asking one to complete a sentence returns OpenAI's *"You are
    not allowed to sample from this model"* — a 403 that reads exactly like a
    billing problem and is nothing of the sort. Probing every registration with
    a chat payload therefore marked every correctly-configured embedding model
    `unreachable`, and because slot resolution requires `active`, testing an
    embedding model was enough to stop indexing working.
    """
    started = time.perf_counter()
    embedding = is_embedding_model(model_name)

    def _elapsed() -> int:
        return int((time.perf_counter() - started) * 1000)

    def _probe_chat() -> dict[str, Any]:
        # **The minimum that can possibly answer: a model and a message.**
        #
        # Nothing else is sent. Sampling and length caps are exactly the fields
        # providers disagree about — OpenAI's newer models reject `max_tokens`
        # in favour of `max_completion_tokens`, and reject any `temperature`
        # other than the default. A liveness probe that carries them fails on a
        # perfectly good endpoint and reports it as unreachable, which is a
        # false negative on the one question this call exists to answer.
        #
        # The reply is one word, so the absence of a cap costs nothing.
        body = _post(
            base_url, api_key,
            {"model": model_name,
             "messages": [{"role": "user", "content": "Reply with the single word: ready"}]},
            timeout=timeout,
        )
        return {
            "ok": True, "kind": "chat",
            "detail": f"answered in {_elapsed()}ms: {_text_of(body)[:60]!r}",
            "latency_ms": _elapsed(), "usage": body.get("usage", {}),
        }

    def _probe_embedding() -> dict[str, Any]:
        body = _post(
            base_url, api_key, {"model": model_name, "input": "ready"},
            timeout=timeout, path="/embeddings",
        )
        vec = ((body.get("data") or [{}])[0]).get("embedding") or []
        return {
            "ok": True, "kind": "embedding",
            # The DIMENSION is the useful fact, not a latency figure: two models
            # do not share a vector space, so a swap that changes this width
            # invalidates every vector already stored.
            "detail": f"answered in {_elapsed()}ms: {len(vec)}-dimensional vector",
            "latency_ms": _elapsed(), "dimensions": len(vec),
            "usage": body.get("usage", {}),
        }

    try:
        return _probe_embedding() if embedding else _probe_chat()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        # One corrective retry, the other way round. A name the hint list does
        # not recognise — `acme-vec-v2` — would otherwise be reported as a
        # permissions failure when it is simply the wrong endpoint. Only for the
        # signatures that actually mean "wrong endpoint for this model"; a real
        # 401 is never retried as something else.
        wrong_endpoint = (
            "not allowed to sample" in detail
            or "does not support" in detail.lower()
            or ("this is not a chat model" in detail.lower())
        )
        if wrong_endpoint:
            try:
                out = _probe_embedding() if not embedding else _probe_chat()
                out["detail"] += (
                    "  (probed as "
                    f"{'an embedding' if not embedding else 'a chat'} model — the "
                    "first attempt used the other endpoint)"
                )
                return out
            except Exception:  # noqa: BLE001
                pass
        return {
            "ok": False,
            "detail": f"HTTP {exc.code}: {detail}",
            "remediation": _remediation(exc.code, detail),
            "latency_ms": _elapsed(),
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "ok": False,
            "detail": f"{type(exc).__name__}: {exc}",
            "remediation": (
                "The endpoint could not be reached. Check the base URL and whether this "
                "deployment's egress is allowed to reach the provider."
            ),
            "latency_ms": _elapsed(),
        }


def complete(
    *,
    base_url: str | None,
    api_key: str | None,
    model_name: str | None,
    prompt: str,
    system: str | None = None,
    fallback: str,
    max_tokens: int = 900,
    temperature: float = 0.2,
    timeout: int = 60,
) -> Completion:
    """Ask a model, or return the fallback **saying that is what happened**.

    `fallback` is required, not optional. A caller that cannot describe what it
    would do without a model has not thought about the case where there is no
    model — and that case is a Tuesday, not an edge condition.
    """
    if not (base_url and model_name):
        return Completion(
            text=fallback,
            by_model=False,
            fallback_reason="No model is bound to this task slot.",
        )

    started = time.perf_counter()
    messages = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    try:
        body = _post_adaptive(
            base_url,
            api_key,
            {
                "model": model_name,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature,
            },
            timeout=timeout,
        )
        usage = body.get("usage", {}) or {}
        return Completion(
            text=_text_of(body),
            by_model=True,
            model_name=model_name,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
            latency_ms=int((time.perf_counter() - started) * 1000),
            raw=body,
        )
    except Exception as exc:  # noqa: BLE001
        # Degrade, never raise. A model outage must not take a build flow with
        # it — the work continues, plainer, and says so.
        return Completion(
            text=fallback,
            by_model=False,
            model_name=model_name,
            latency_ms=int((time.perf_counter() - started) * 1000),
            fallback_reason=f"{type(exc).__name__}: {str(exc)[:200]}",
        )


#: Parameters a provider may reject, and what to do about it. Keyed on the
#: parameter the PROVIDER names in its own error, never on a model name.
#:
#: A hardcoded list of "which models are reasoning models" is stale the week
#: after it is written, and this platform's whole stance is against baked-in
#: vocabularies. The provider already tells us precisely which field it refused
#: and why — `error.param` — so the correction is derived from the answer rather
#: than guessed from the question.
_PARAM_CORRECTIONS: dict[str, str | None] = {
    # OpenAI's newer models renamed it. Same meaning, different key.
    "max_tokens": "max_completion_tokens",
    # Reasoning models accept only the default; there is no equivalent to
    # rename to, so it is dropped and the request runs at the provider default.
    "temperature": None,
    "top_p": None,
    "frequency_penalty": None,
    "presence_penalty": None,
}


def _rejected_param(detail: str) -> str | None:
    """The parameter a 400 complained about, from the provider's own envelope.

    Falls back to scanning the message text, because OpenAI-compatible servers
    vary in how completely they fill the error object — vLLM and Ollama often
    send a message and no `param`.
    """
    try:
        err = (json.loads(detail) or {}).get("error") or {}
        if err.get("param"):
            return str(err["param"])
        message = str(err.get("message") or "")
    except Exception:  # noqa: BLE001
        message = detail

    for name in _PARAM_CORRECTIONS:
        if name in message:
            return name
    return None


def _post_adaptive(
    base_url: str, api_key: str | None, payload: dict[str, Any], *, timeout: int
) -> dict[str, Any]:
    """POST, and correct the payload once if the provider refuses a parameter.

    **One retry, not a loop.** A loop that keeps stripping fields until
    something works will eventually send a request nobody intended and report it
    as success. If a single correction does not clear it, the original error is
    raised so the caller reports what the provider actually said.

    The correction is logged into the returned body under `_adapted` so a caller
    can surface *"this provider does not accept `temperature`"* rather than
    silently sending something different from what was asked for.
    """
    try:
        return _post(base_url, api_key, payload, timeout=timeout)
    except urllib.error.HTTPError as exc:
        if exc.code != 400:
            raise
        detail = exc.read().decode("utf-8", "replace")
        rejected = _rejected_param(detail)
        # The guard is the CORRECTIONS TABLE, not the payload. Checking "is it
        # in the payload" looked equivalent and is not: a `model_not_found`
        # error names `model`, which IS in the payload — so that version would
        # strip the model and retry a request with no model at all, turning a
        # clear "that model does not exist" into something far stranger.
        #
        # Only parameters this module has a stated correction for are touched.
        if rejected is None or rejected not in _PARAM_CORRECTIONS or rejected not in payload:
            # Not a parameter problem, or not one we know how to correct.
            # Re-raise with the body intact — it has already been consumed, so
            # it is carried on the exception rather than lost.
            raise urllib.error.HTTPError(
                exc.url, exc.code, detail[:300], exc.headers, None
            ) from exc

        corrected = dict(payload)
        value = corrected.pop(rejected)
        replacement = _PARAM_CORRECTIONS.get(rejected)
        if replacement:
            corrected[replacement] = value

        body = _post(base_url, api_key, corrected, timeout=timeout)
        body["_adapted"] = {
            "removed": rejected,
            "renamed_to": replacement,
            "why": "The provider refused this parameter; the request was corrected and retried once.",
        }
        return body


def _post(base_url: str, api_key: str | None, payload: dict[str, Any], *, timeout: int,
          path: str = "/chat/completions") -> dict[str, Any]:
    """POST to an OpenAI-shaped endpoint.

    ``path`` exists because embeddings live at ``/embeddings`` and everything
    else about the call — auth header, the Anthropic version header, the error
    surface — is identical. A second transport function would be a second place
    for a provider quirk to be fixed only once.
    """
    url = base_url.rstrip("/") + path
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            **({"Authorization": f"Bearer {api_key}"} if api_key else {}),
            # Anthropic's OpenAI-compatible surface wants its own version header
            # and ignores it elsewhere, so sending it unconditionally is safe
            # and saves a per-provider branch.
            "anthropic-version": "2023-06-01",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _text_of(body: dict[str, Any]) -> str:
    try:
        return (body["choices"][0]["message"]["content"] or "").strip()
    except (KeyError, IndexError, TypeError):
        return ""


def _remediation(status: int, detail: str = "") -> str:
    # A 403 has two very different causes and one of them is ours. "Not allowed
    # to sample" means the wrong endpoint was used for the kind of model, not
    # that the key lacks entitlement — sending somebody to check their billing
    # for that costs them an afternoon.
    if status == 403 and "not allowed to sample" in detail:
        return (
            "This looks like an embedding model probed as a chat model. The key "
            "and the model are fine. Re-run the test — the probe now picks the "
            "endpoint by model kind."
        )
    return {
        401: "The API key was rejected. Re-enter it — keys are write-only here, so it cannot be read back to check.",
        403: "The key is valid but not entitled to this model. Check the provider's model access for this key.",
        404: "The model name was not found at this endpoint. Check spelling, and for Azure that the deployment name is in the URL.",
        429: "Rate limited by the provider. Retry, or raise the quota on the key.",
        500: "The provider returned an internal error. This is on their side; retry.",
    }.get(status, "The provider refused the request. The detail line carries exactly what it said.")


# ---------------------------------------------------------------------------
#  Embeddings
# ---------------------------------------------------------------------------
@dataclass
class Embeddings:
    """A batch of vectors, or the reason there are none."""

    vectors: list[list[float]]
    model: str
    dimensions: int
    error: str | None = None
    remediation: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and bool(self.vectors)


def embed(
    *,
    base_url: str | None,
    api_key: str | None,
    model_name: str | None,
    inputs: list[str],
    dimensions: int = 1536,
    timeout: int = 60,
) -> Embeddings:
    """Embed a batch of texts.

    **Order is the contract.** The provider returns each vector with an `index`,
    and this function sorts by it before returning rather than trusting arrival
    order. A batch that comes back reordered and is zipped positionally against
    the inputs assigns every vector to the wrong passage — retrieval then works,
    returns plausible results, and is wrong in a way no error surfaces.

    Failures return an `Embeddings` carrying the reason, never a partial batch.
    Half a batch written as though it were whole leaves rows that look embedded
    and are not.
    """
    if not (base_url and model_name):
        return Embeddings([], model_name or "", dimensions,
                          error="No model is bound to the index.embed slot.",
                          remediation="Bind one in Catalogue → Models, or retrieval stays lexical-only.")
    if not inputs:
        return Embeddings([], model_name, dimensions)

    payload: dict[str, Any] = {"model": model_name, "input": inputs}
    # `dimensions` is a Matryoshka-family parameter. Providers that do not know
    # it reject the request rather than ignoring it, so it is dropped and retried
    # once — the same adaptive shape the completion path uses for max_tokens.
    if dimensions:
        payload["dimensions"] = dimensions

    for attempt in (payload, {k: v for k, v in payload.items() if k != "dimensions"}):
        try:
            body = _post(base_url, api_key, attempt, timeout=timeout, path="/embeddings")
        except urllib.error.HTTPError as exc:  # noqa: PERF203
            detail = exc.read().decode("utf-8", "replace")[:400]
            if attempt is payload and "dimensions" in detail:
                continue  # the provider does not support it; retry without
            return Embeddings([], model_name, dimensions,
                              error=f"HTTP {exc.code}: {detail}",
                              remediation=_remediation(exc.code))
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            return Embeddings([], model_name, dimensions,
                              error=f"Could not reach the embedding endpoint: {exc}",
                              remediation="Check the base URL and that this host can reach it.")

        rows = body.get("data") or []
        if len(rows) != len(inputs):
            # A short batch silently mis-aligns everything after the gap.
            return Embeddings([], model_name, dimensions,
                              error=f"Asked for {len(inputs)} embeddings and received {len(rows)}.",
                              remediation="Nothing was written. Retry with a smaller batch.")
        rows = sorted(rows, key=lambda r: r.get("index", 0))
        vectors = [list(r.get("embedding") or []) for r in rows]
        got = len(vectors[0]) if vectors else 0
        if got != dimensions:
            # Wrong width is fatal, not adaptable: the column is halfvec(1536)
            # and a 3072-wide vector would be refused by the database anyway.
            return Embeddings([], model_name, got,
                              error=f"The model returned {got}-dimensional vectors; "
                                    f"this deployment stores {dimensions}.",
                              remediation="Bind a model of the right width, or migrate the "
                                          "column deliberately and re-embed everything.")
        return Embeddings(vectors, body.get("model") or model_name, got)

    return Embeddings([], model_name, dimensions, error="The embedding request could not be completed.")
