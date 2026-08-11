"""The local files and folders connector.

Unstructured sources are the half of the estate that structured connectors
cannot reach: the policy PDF, the process note, the spreadsheet somebody
maintains by hand. This connector discovers them as objects the same way the
SQL connector discovers tables, so a document lands in the same plan, gets the
same classification proposals, and is reviewed at the same gate.

Two rules that separate this from a document-loading script:

* **A file that yields no extractable text is a REPORTED FAILURE naming the
  file.** The POC fell back to a latin-1 decode, which turns a scanned PDF into
  a page of mojibake and ingests it as though it were prose — the concept then
  looks real, cites a real filename, and means nothing. Deliberately not ported.

* **Discovery reads structure only.** Filename, size, type, page or row count.
  The text itself is `profile`, a separate elevation — because the contents of
  `redundancy_list_q3.xlsx` are a disclosure and its existence is metadata.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from typing import Any, Iterable

from .spi import (
    AuthMethod,
    Capabilities,
    Connector,
    DiscoveredObject,
    HealthResult,
    ProfileResult,
    SilentFailure,
    TestResult,
)

#: What this connector will attempt. An extension outside this set is listed as
#: discovered-but-unsupported rather than skipped silently, so a folder of 400
#: files does not quietly become 12.
TEXT_EXTS = {".txt", ".md", ".markdown", ".rst", ".log"}
TABULAR_EXTS = {".csv", ".tsv", ".xlsx", ".xls"}
DOC_EXTS = {".pdf", ".docx"}
SUPPORTED = TEXT_EXTS | TABULAR_EXTS | DOC_EXTS

#: Bounded on purpose. A folder handed to a connector is often a mount, and a
#: mount can be a terabyte — discovery must return rather than walk a NAS.
MAX_FILES = 2_000
MAX_BYTES = 64 * 1024 * 1024


class FilesConnector(Connector):
    """A directory of documents, read in place."""

    kind = "files"
    version = "1.0.0"
    display_name = "Local Files & Folders"
    package_type = "connector"

    def capabilities(self) -> Capabilities:
        return Capabilities(
            # A folder listing gives modification times, so incremental capture
            # by watermark genuinely works.
            incremental=True,
            change_feed=False,
            pushdown=False,
            schema_evolution=True,
            # A file that disappears from a listing IS observable — unlike a
            # deleted database row under watermark polling. Snapshot diff on a
            # directory is cheap and complete, so this is honestly True.
            deletes_detectable=True,
            capture_tier="T5",
        )

    def auth_methods(self) -> list[AuthMethod]:
        return [
            AuthMethod(
                key="filesystem_path",
                label="Local folder path",
                secretless=True,
                fields=[
                    {"name": "root_path", "type": "string", "required": True},
                    {"name": "recursive", "type": "bool", "default": True},
                    {"name": "include_globs", "type": "string", "required": False},
                ],
            )
        ]

    # ------------------------------------------------------------------ #
    def _root(self, config: dict[str, Any]) -> Path | None:
        """The configured folder, or ``None`` when none was given.

        ``None`` rather than ``Path("")``, and the distinction is not stylistic.
        ``Path("")`` is ``Path(".")``, whose ``str()`` is ``"."`` — **truthy** —
        so a guard written as ``if not str(root)`` passes, and the walk then
        starts from the current working directory. A connection saved with a
        misspelled key therefore scanned the server's own install directory,
        virtualenv included, instead of failing.

        The failure was invisible in every way that matters: no error, no empty
        result, just a discovery that ran for a very long time and returned
        thousands of objects nobody asked for.
        """
        raw = str(config.get("root_path") or "").strip()
        if not raw:
            return None
        return Path(raw).expanduser().resolve()

    def test(self, config: dict[str, Any]) -> TestResult:
        """Reachability, and whether we could write — measured, not assumed."""
        root = self._root(config)
        if root is None:
            return TestResult(
                ok=False,
                detail=("No folder path was given. Set `root_path` — an unset root used "
                        "to resolve to the current working directory and scan it."),
            )
        if not root.exists():
            return TestResult(ok=False, detail=f"Path does not exist: {root}")
        if not root.is_dir():
            return TestResult(ok=False, detail=f"Path is not a directory: {root}")
        if not os.access(root, os.R_OK):
            return TestResult(ok=False, detail=f"Permission denied reading: {root}")

        # Read-only is a property of the filesystem, not of our intention. A
        # folder Helix can write to is reported as writable even though nothing
        # ever will — the same standard the SQL connector is held to.
        writable = os.access(root, os.W_OK)

        supported = 0
        unsupported: list[str] = []
        for i, p in enumerate(self._walk(root, config)):
            if i >= 200:
                break
            if p.suffix.lower() in SUPPORTED:
                supported += 1
            else:
                unsupported.append(p.suffix.lower() or "(no extension)")

        detail = f"{supported} readable file(s) found under {root}"
        if unsupported:
            kinds = sorted(set(unsupported))[:6]
            detail += f"; {len(unsupported)} unsupported ({', '.join(kinds)})"

        return TestResult(
            ok=True,
            detail=detail,
            read_only_verified=not writable,
            permitted_operations=["read"] if not writable else ["read", "write"],
        )

    def _walk(self, root: Path, config: dict[str, Any]) -> Iterable[Path]:
        recursive = bool(config.get("recursive", True))
        it = root.rglob("*") if recursive else root.glob("*")
        seen = 0
        for p in it:
            if seen >= MAX_FILES:
                return
            if not p.is_file() or p.name.startswith("."):
                continue
            seen += 1
            yield p

    def discover(self, config: dict[str, Any]) -> list[DiscoveredObject]:
        """Each file becomes one object. **Names and shapes, never contents.**"""
        root = self._root(config)
        if root is None:
            # Never fall through to the process's working directory.
            raise SilentFailure(
                "This connection has no folder path configured. Set `root_path`."
            )
        out: list[DiscoveredObject] = []

        for path in self._walk(root, config):
            ext = path.suffix.lower()
            try:
                size = path.stat().st_size
            except OSError:
                continue

            supported = ext in SUPPORTED
            kind = (
                "document"
                if ext in DOC_EXTS
                else "spreadsheet"
                if ext in TABULAR_EXTS
                else "text"
                if ext in TEXT_EXTS
                else "unsupported"
            )

            obj = DiscoveredObject(
                object_kind=kind,
                object_name=path.name,
                schema_name=str(path.parent.relative_to(root)) if path.parent != root else None,
            )
            # A file has no columns; its "shape" is its metadata. Modelled as
            # columns so the same classification rules run over documents and
            # tables without a second code path.
            obj.columns = [
                {"name": "filename", "type": "text", "value_sample": path.name},
                {"name": "extension", "type": "text", "value_sample": ext},
                {"name": "size_bytes", "type": "bigint", "value_sample": size},
                {"name": "relative_path", "type": "text",
                 "value_sample": str(path.relative_to(root))},
            ]
            if not supported:
                # Listed, not hidden. A folder of 400 files quietly becoming 12
                # is how a lake ends up missing the thing somebody asked about.
                obj.columns.append(
                    {"name": "_unsupported", "type": "text",
                     "value_sample": f"{ext or 'no extension'} is not extractable"}
                )
            if size > MAX_BYTES:
                obj.columns.append(
                    {"name": "_oversize", "type": "text",
                     "value_sample": f"{size // 1024 // 1024} MB exceeds the {MAX_BYTES // 1024 // 1024} MB read cap"}
                )
            out.append(obj)

        return out

    def profile(
        self, config: dict[str, Any], *, objects: Iterable[str], sample_limit: int = 20
    ) -> list[ProfileResult]:
        """Extract text. **A separate elevation from discovery.**

        A file that yields nothing readable is reported as a failure NAMING the
        file, never decoded with a lossy fallback and ingested as prose. The
        failure is returned as a row of its own rather than an omission, so a
        steward sees *"this PDF is a scan"* instead of a file that silently
        vanished between discovery and the lake.
        """
        root = self._root(config)
        if root is None:
            # Never fall through to the process's working directory.
            raise SilentFailure(
                "This connection has no folder path configured. Set `root_path`."
            )
        wanted = set(objects)
        by_name = {p.name: p for p in self._walk(root, config) if p.name in wanted}

        out: list[ProfileResult] = []
        for name in wanted:
            path = by_name.get(name)
            if path is None:
                out.append(
                    ProfileResult(
                        object_name=name,
                        column_name="_missing",
                        sample_values=["No longer present in the folder."],
                        masked=False,
                    )
                )
                continue

            text, note = _extract(path)
            if not text.strip():
                out.append(
                    ProfileResult(
                        object_name=name,
                        column_name="_extraction_failed",
                        sample_values=[note or "No extractable text."],
                        masked=False,
                    )
                )
                continue

            out.append(
                ProfileResult(
                    object_name=name,
                    column_name="text",
                    row_count=len(text.splitlines()),
                    # The excerpt is BOUNDED and marked masked: profiling is the
                    # data plane, and a profile call that returns a whole policy
                    # document has quietly become an extraction.
                    sample_values=[text[: 400 * sample_limit]],
                    masked=True,
                )
            )
        return out

    def read(self, config: dict[str, Any], spec: dict[str, Any]) -> Iterable[dict[str, Any]]:
        """Full extraction of one file — the ingestion path, not the preview."""
        root = self._root(config)
        if root is None:
            # Never fall through to the process's working directory.
            raise SilentFailure(
                "This connection has no folder path configured. Set `root_path`."
            )
        name = spec.get("object_name")
        for path in self._walk(root, config):
            if path.name != name:
                continue
            text, note = _extract(path)
            # The PATH is always yielded, including when this connector's own
            # extractor found nothing.
            #
            # It used to return early here with an error, which meant a scanned
            # PDF — no text layer, nothing for `pypdf` to find — never reached
            # the stage that could OCR it. Every scanned document in the estate
            # was recorded as an unreadable draft while being perfectly
            # readable. The connector reports what IT could extract; deciding
            # whether that is the last word belongs to the converter.
            yield {
                "object_name": name,
                "path": str(path),
                "text": text,
                "chars": len(text),
                "extraction": note,
                "error": None if text.strip() else (note or "no extractable text layer"),
            }
            return

    def capture(self, config: dict[str, Any], cursor: str | None) -> Iterable[dict[str, Any]]:
        """Snapshot diff by content hash — T5.

        A directory listing makes deletions genuinely observable, which is why
        this connector can claim `deletes_detectable` honestly where the
        watermark-polling SQL connector cannot.
        """
        root = self._root(config)
        if root is None:
            # Never fall through to the process's working directory.
            raise SilentFailure(
                "This connection has no folder path configured. Set `root_path`."
            )
        for path in self._walk(root, config):
            try:
                stat = path.stat()
            except OSError:
                continue
            yield {
                "object_name": path.name,
                "content_hash": hashlib.sha256(
                    f"{path}:{stat.st_size}:{stat.st_mtime_ns}".encode()
                ).hexdigest(),
                "modified_at": stat.st_mtime,
            }

    def health(self, config: dict[str, Any]) -> HealthResult:
        root = self._root(config)
        if root is None:
            # Never fall through to the process's working directory.
            raise SilentFailure(
                "This connection has no folder path configured. Set `root_path`."
            )
        return HealthResult(
            reachable=root.exists() and root.is_dir(),
            detail=None if root.exists() else f"{root} is not reachable",
        )

    def generate_grant_script(self, config: dict[str, Any]) -> str:
        root = self._root(config)
        if root is None:
            # Never fall through to the process's working directory.
            raise SilentFailure(
                "This connection has no folder path configured. Set `root_path`."
            )
        return (
            "# Helix reads this folder in place and never writes to it.\n"
            "# Grant read-only access to the account running the platform:\n"
            "#\n"
            f"#   Linux/macOS:  chmod -R a+rX '{root}'\n"
            f"#   Windows:      icacls \"{root}\" /grant \"IIS_IUSRS:(OI)(CI)(RX)\"\n"
            "#\n"
            "# Read-only is the FILESYSTEM's guarantee, not ours. If the platform\n"
            "# account can write here, the connection reports itself as\n"
            "# write-capable however carefully this connector behaves."
        )


def _extract(path: Path) -> tuple[str, str]:
    """Text plus a note on how it was obtained, or why it could not be.

    Every branch either returns real text or says plainly what stopped it. There
    is deliberately no encoding fallback: turning bytes into characters that
    were never characters produces confident nonsense.
    """
    ext = path.suffix.lower()
    try:
        if ext in TEXT_EXTS:
            return path.read_text(encoding="utf-8", errors="strict"), ""
        if ext in (".csv", ".tsv"):
            lines = path.read_text(encoding="utf-8", errors="strict").splitlines()[:200]
            return "\n".join(lines), f"first {len(lines)} rows"
        if ext in (".xlsx", ".xls"):
            try:
                import openpyxl

                wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
                parts = []
                for ws in wb.worksheets[:5]:
                    parts.append(f"# {ws.title}")
                    for row in ws.iter_rows(max_row=60, values_only=True):
                        parts.append(" | ".join("" if c is None else str(c) for c in row))
                return "\n".join(parts), "openpyxl, first 5 sheets"
            except ImportError:
                return "", "openpyxl is not installed on this deployment."
        if ext == ".pdf":
            try:
                from pypdf import PdfReader

                reader = PdfReader(str(path))
                text = "\n".join((pg.extract_text() or "") for pg in reader.pages[:60])
                if not text.strip():
                    return "", (
                        "The PDF has no text layer — it is most likely a scan. "
                        "OCR is not performed here."
                    )
                return text, f"pypdf, {min(len(reader.pages), 60)} page(s)"
            except ImportError:
                return "", "pypdf is not installed on this deployment."
        if ext == ".docx":
            try:
                import docx

                d = docx.Document(str(path))
                return "\n".join(p.text for p in d.paragraphs), "python-docx"
            except ImportError:
                return "", "python-docx is not installed on this deployment."
    except UnicodeDecodeError:
        return "", (
            "The file is not valid UTF-8. It was NOT re-decoded with a lossy fallback, "
            "because that produces text that looks like prose and is not."
        )
    except Exception as exc:  # noqa: BLE001
        return "", f"{type(exc).__name__} while reading."

    return "", f"{ext or 'This file type'} is not extractable."
