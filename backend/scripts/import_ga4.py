"""Proof of OKF interop: fetch Google's real GA4 OKF bundle from GitHub and
import it into the running Cortex instance (localhost:8000)."""
from __future__ import annotations

import io
import sys
import zipfile

import httpx

BASE = "https://raw.githubusercontent.com/GoogleCloudPlatform/knowledge-catalog/main/okf/bundles/ga4/"
FILES = [
    "index.md",
    "datasets/index.md", "datasets/ga4_obfuscated_sample_ecommerce.md",
    "tables/index.md", "tables/events_.md",
    "references/index.md",
    "references/joins/index.md", "references/joins/events___ads_clickstats.md",
    "references/metrics/index.md",
    "references/metrics/event_count.md", "references/metrics/user_count.md",
    "references/metrics/day_count.md", "references/metrics/new_user_count.md",
    "references/metrics/avg_pageviews.md", "references/metrics/avg_transactions_per_purchaser.md",
    "references/metrics/avg_spend_per_purchase_session_by_user.md",
    "references/metrics/overall_avg_spend_per_purchase_session.md",
]

buf = io.BytesIO()
got, failed = [], []
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    for f in FILES:
        try:
            r = httpx.get(BASE + f, timeout=25, follow_redirects=True)
            if r.status_code == 200:
                z.writestr(f, r.text)
                got.append(f)
            else:
                failed.append((f, r.status_code))
        except Exception as e:  # noqa: BLE001
            failed.append((f, str(e)[:60]))

print(f"fetched {len(got)} files, {len(failed)} failed")
if failed:
    print("  failures:", failed[:6])
if not got:
    sys.exit("no files fetched — is outbound network available?")

resp = httpx.post(
    "http://localhost:8000/bundles/import",
    files={"file": ("ga4-okf.zip", buf.getvalue(), "application/zip")},
    data={"name": "GA4 (Google's real OKF sample)", "slug": "ga4-google"},
    headers={"X-User-Email": "maya.creator@cortex.local"},
    timeout=40,
)
print("import HTTP", resp.status_code)
print(resp.json())
