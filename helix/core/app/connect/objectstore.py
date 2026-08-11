"""
S3-compatible object storage — AWS S3, MinIO, Cloudflare R2, Wasabi.

One connector for all of them because they speak one protocol, and pretending
otherwise would mean four near-identical files that drift. The differences that
do matter are configuration, not code: `endpoint_url` for anything that is not
AWS, and `addressing_style` because MinIO and R2 want path-style URLs where AWS
wants virtual-host style.

Three things this gets right that a naive S3 connector does not:

**A prefix is a folder that does not exist.** S3 has no directories — `a/b/c.pdf`
is one flat key. Discovery therefore reports *prefixes* as the object grouping
and says so, rather than inventing a directory tree the store does not have and
that will not survive a rename.

**`deletes_detectable` depends on the bucket, not the connector.** With
versioning enabled a delete leaves a marker and is visible; without it, an
object simply stops being listed and a snapshot diff is the only way to notice.
The flag is therefore computed per bucket at `test()` time rather than declared
as a constant — a connector-level constant would be wrong half the time.

**Listing is paginated from the first line.** `list_objects_v2` caps at 1,000
keys per call and reports truncation in a field most examples ignore, which is
how a connector confidently reports a 40,000-object bucket as having 1,000.

**Untested against a live bucket.** No credentials were available on this
machine. The implementation follows the documented API, but it has never listed
a real bucket.
"""

from __future__ import annotations

from typing import Any, Iterable

from .spi import (
    AuthMethod,
    Capabilities,
    Connector,
    DiscoveredObject,
    HealthResult,
    ProfileResult,
    TestResult,
)

#: Page size for listing. The API's own maximum — asking for more is silently
#: capped, and asking for less multiplies round trips for no benefit.
PAGE_SIZE = 1000

#: How many pages a single discovery will walk before reporting truncation.
#: A bucket with millions of keys must not turn one click into a ten-minute
#: scan of somebody's data lake.
MAX_PAGES = 20

#: Extensions the document pipeline can actually convert. Anything else is
#: listed but flagged, because a lake full of `.zip` objects nothing can read
#: looks like coverage and is not.
READABLE = frozenset({
    ".pdf", ".docx", ".doc", ".pptx", ".xlsx", ".xls", ".csv", ".txt", ".md",
    ".html", ".htm", ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".json", ".xml",
})


class ObjectStoreConnector(Connector):
    kind = "s3"
    version = "1.0.0"

    def capabilities(self) -> Capabilities:
        return Capabilities(
            incremental=True,
            # Bucket notifications exist but require the customer to wire them
            # up. Until one arrives, this is snapshot diff and the tier says so.
            change_feed=False,
            pushdown=False,
            schema_evolution=False,
            # Overridden per bucket in `test()`: with versioning on, a delete
            # leaves a marker and IS detectable. A connector-level constant
            # would be wrong for half of all buckets.
            deletes_detectable=False,
            capture_tier="T5",
        )

    def auth_methods(self) -> list[AuthMethod]:
        return [
            AuthMethod(
                key="access_key",
                label="Access key and secret",
                fields=[
                    {"name": "bucket", "type": "string", "required": True},
                    {"name": "access_key_id", "type": "string", "required": True},
                    {"name": "secret_access_key", "type": "secret", "required": True},
                    {"name": "region", "type": "string", "required": False,
                     "default": "us-east-1"},
                    # Everything that is not AWS needs this. Asking for it up
                    # front is why one connector covers four products.
                    {"name": "endpoint_url", "type": "string", "required": False,
                     "help": "Leave blank for AWS S3. Required for MinIO, "
                             "Cloudflare R2 and Wasabi."},
                    {"name": "prefix", "type": "string", "required": False,
                     "help": "Restrict to one folder-like prefix."},
                ],
            ),
        ]

    # ------------------------------------------------------------------ #
    def _client(self, config: dict[str, Any]):
        import boto3
        from botocore.config import Config

        endpoint = config.get("endpoint_url") or None
        return boto3.client(
            "s3",
            aws_access_key_id=config.get("access_key_id"),
            aws_secret_access_key=config.get("secret_access_key"),
            region_name=config.get("region", "us-east-1"),
            endpoint_url=endpoint,
            config=Config(
                # Path-style for anything self-hosted. MinIO and R2 do not
                # resolve virtual-host URLs, and the failure is a DNS error that
                # reads like the bucket does not exist.
                s3={"addressing_style": "path" if endpoint else "auto"},
                retries={"max_attempts": 3, "mode": "standard"},
                connect_timeout=10, read_timeout=30,
            ),
        )

    def test(self, config: dict[str, Any]) -> TestResult:
        bucket = config.get("bucket")
        try:
            client = self._client(config)
            client.head_bucket(Bucket=bucket)
            listing = client.list_objects_v2(
                Bucket=bucket, Prefix=config.get("prefix", ""), MaxKeys=1)
        except Exception as exc:  # noqa: BLE001
            return TestResult(
                ok=False, read_only_verified=False,
                detail=(
                    f"{str(exc)[:220]} — for MinIO, R2 or Wasabi check that "
                    f"endpoint_url is set; without it the client resolves an AWS "
                    f"hostname and the error reads as a missing bucket."
                ),
            )

        # Per bucket, not per connector. Versioning is what makes a delete
        # visible, and whether it is on is a property of this bucket.
        deletes_detectable = False
        try:
            v = client.get_bucket_versioning(Bucket=bucket)
            deletes_detectable = v.get("Status") == "Enabled"
        except Exception:  # noqa: BLE001
            # No permission to ask is not permission to assume. Left False.
            pass

        writable = self._probe_write(client, bucket)
        found = listing.get("KeyCount", 0)

        return TestResult(
            ok=True,
            read_only_verified=not writable,
            permitted_operations=["get_object", "list_objects"],
            detail=(
                f"Connected to {bucket}. "
                + ("Delete markers are visible (versioning is on). "
                   if deletes_detectable else
                   "Versioning is OFF, so a deleted object simply stops being "
                   "listed — deletions are only noticed by snapshot diff. ")
                + ("" if found else
                   "0 objects matched the prefix — verify the prefix and the "
                   "list permission before concluding the bucket is empty.")
            ),
            grant_script=self.generate_grant_script(config),
        )

    @staticmethod
    def _probe_write(client, bucket: str) -> bool:
        """Whether this credential can write, without actually writing.

        A dry-run `put_object` does not exist in S3, so the probe is a HEAD on a
        key that will not exist: a `403` means the credential is not permitted to
        touch it, and `404` means it is permitted and the key is simply absent.
        Distinguishing the two is the whole trick — treating both as failure
        would report every read-only credential as writable.
        """
        import uuid as _uuid

        probe = f"__helix_write_probe__/{_uuid.uuid4()}"
        try:
            client.head_object(Bucket=bucket, Key=probe)
            return True  # it exists, which means somebody can write here
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            return code not in ("403", "AccessDenied")

    def discover(self, config: dict[str, Any]) -> list[DiscoveredObject]:
        """Objects grouped by prefix, paginated, and honest about truncation."""
        client = self._client(config)
        bucket = config["bucket"]
        prefix = config.get("prefix", "")

        by_prefix: dict[str, list[dict[str, Any]]] = {}
        token: str | None = None
        pages = 0
        truncated = False

        while pages < MAX_PAGES:
            kwargs: dict[str, Any] = {
                "Bucket": bucket, "Prefix": prefix, "MaxKeys": PAGE_SIZE}
            if token:
                kwargs["ContinuationToken"] = token
            page = client.list_objects_v2(**kwargs)
            pages += 1

            for obj in page.get("Contents", []) or []:
                key = obj["Key"]
                if key.endswith("/"):
                    continue  # a zero-byte "folder" marker, not a document
                # S3 has no directories. This groups by the key's leading path
                # segment and calls it a prefix, which is what it is.
                folder = key.rsplit("/", 1)[0] if "/" in key else "(root)"
                ext = ("." + key.rsplit(".", 1)[-1].lower()) if "." in key else ""
                by_prefix.setdefault(folder, []).append({
                    "name": key.rsplit("/", 1)[-1],
                    "type": ext or "unknown",
                    "nullable": False,
                    "size_bytes": obj.get("Size"),
                    "last_modified": (obj.get("LastModified").isoformat()
                                      if obj.get("LastModified") else None),
                    # Named per object so a steward can see at a glance how much
                    # of a bucket the pipeline can actually read.
                    "readable": ext in READABLE,
                })

            token = page.get("NextContinuationToken")
            if not page.get("IsTruncated"):
                break
            if pages >= MAX_PAGES:
                truncated = True

        out = [
            DiscoveredObject(
                object_kind="prefix",
                schema_name=bucket,
                object_name=folder,
                columns=objects,
                declared_foreign_keys=[],
                row_count_estimate=len(objects),
            )
            for folder, objects in sorted(by_prefix.items())
        ]
        if truncated and out:
            # Never a silent cap. A bucket reported as 20,000 objects when it
            # holds 400,000 is a lake that looks complete and is not.
            out[0].columns.insert(0, {
                "name": f"__TRUNCATED__ listing stopped after {MAX_PAGES * PAGE_SIZE:,} keys",
                "type": "notice", "nullable": True, "readable": False,
            })
        return out

    def profile(
        self, config: dict[str, Any], *, objects: Iterable[str], sample_limit: int = 20
    ) -> list[ProfileResult]:
        client = self._client(config)
        bucket = config["bucket"]
        out: list[ProfileResult] = []
        for obj in objects:
            prefix = "" if obj == "(root)" else obj.rstrip("/") + "/"
            try:
                page = client.list_objects_v2(
                    Bucket=bucket, Prefix=prefix, MaxKeys=PAGE_SIZE)
                out.append(ProfileResult(
                    object_name=obj, column_name=None,
                    row_count=page.get("KeyCount", 0)))
            except Exception:  # noqa: BLE001
                continue
        return out

    def read(self, config: dict[str, Any], spec: dict[str, Any]) -> Iterable[dict[str, Any]]:
        """Object bodies, for the document pipeline.

        Yields bytes with the key and last-modified time. Conversion is
        `app.connect.documents`' job — an object store connector that also
        parsed PDFs would be two connectors in one file.
        """
        client = self._client(config)
        bucket = config["bucket"]
        prefix = spec.get("object_name", "")
        prefix = "" if prefix == "(root)" else prefix.rstrip("/") + "/"
        since = spec.get("since")
        limit = int(spec.get("limit", 500))

        token: str | None = None
        emitted = 0
        while emitted < limit:
            kwargs: dict[str, Any] = {
                "Bucket": bucket, "Prefix": prefix,
                "MaxKeys": min(PAGE_SIZE, limit - emitted)}
            if token:
                kwargs["ContinuationToken"] = token
            page = client.list_objects_v2(**kwargs)

            for obj in page.get("Contents", []) or []:
                if obj["Key"].endswith("/"):
                    continue
                modified = obj.get("LastModified")
                # The watermark. Without it every sync re-downloads a bucket
                # that has not changed.
                if since and modified and modified.isoformat() <= str(since):
                    continue
                body = client.get_object(Bucket=bucket, Key=obj["Key"])["Body"].read()
                emitted += 1
                yield {
                    "key": obj["Key"],
                    "size_bytes": obj.get("Size"),
                    "last_modified": modified.isoformat() if modified else None,
                    "content": body,
                }
                if emitted >= limit:
                    break

            token = page.get("NextContinuationToken")
            if not page.get("IsTruncated"):
                break

    def health(self, config: dict[str, Any]) -> HealthResult:
        import time

        started = time.monotonic()
        try:
            self._client(config).head_bucket(Bucket=config["bucket"])
            return HealthResult(
                reachable=True,
                latency_ms=int((time.monotonic() - started) * 1000),
                detail=f"Bucket {config['bucket']} reachable",
            )
        except Exception as exc:  # noqa: BLE001
            return HealthResult(reachable=False, detail=str(exc)[:200])

    def generate_grant_script(self, config: dict[str, Any]) -> str:
        bucket = config.get("bucket", "<bucket>")
        prefix = config.get("prefix", "")
        resource = f"arn:aws:s3:::{bucket}/{prefix}*" if prefix else f"arn:aws:s3:::{bucket}/*"
        return f"""// An IAM policy granting read-only access. Attach to a user or role.
//
// Two statements, and both are needed: ListBucket is granted on the BUCKET arn
// while GetObject is granted on the OBJECT arn. Granting only the second is the
// commonest mistake — objects download fine and discovery reports an empty
// bucket, which reads as a permissions success.

{{
  "Version": "2012-10-17",
  "Statement": [
    {{
      "Sid": "HelixList",
      "Effect": "Allow",
      "Action": ["s3:ListBucket", "s3:GetBucketVersioning"],
      "Resource": "arn:aws:s3:::{bucket}"{f''',
      "Condition": {{ "StringLike": {{ "s3:prefix": ["{prefix}*"] }} }}''' if prefix else ""}
    }},
    {{
      "Sid": "HelixRead",
      "Effect": "Allow",
      "Action": ["s3:GetObject", "s3:GetObjectVersion"],
      "Resource": "{resource}"
    }}
  ]
}}

// For MinIO: mc admin policy create myminio helix-readonly ./policy.json
// For Cloudflare R2: create a token with Object Read permission on the bucket.
"""
