"""End-to-end verify for the Context Ops / two-connector / governed-data build.

Simulates the live demo path against a local SQLite source:
  1. seed 31 HR tables
  2. compile a Context Lake from BOTH a SQL source and a Directory Files source
  3. Context Ops: analyze the Q2 amendment pack, interpret a spoken instruction,
     apply a version_link merge
  4. governed data query returns live rows
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

from sqlalchemy import create_engine, select  # noqa: E402

from app import contextops, llm, models  # noqa: E402
from app import datasource as ds_svc  # noqa: E402
from app.authoring import ensure_hr_workforce_360  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.seed.hr_policy_docs import Q1_DIR, Q2_DIR, generate  # noqa: E402
from app.seed.seed_hr30 import seed as seed30  # noqa: E402
from app.services import bundle_okf_concepts, compile_datasource_events  # noqa: E402
from app.talk import answer_question  # noqa: E402

print("LLM:", llm.provider_name(), "| available:", llm.available())

# fresh source db
src = Path("data/ctxops_src.db")
src.parent.mkdir(parents=True, exist_ok=True)
if src.exists():
    src.unlink()
seed30(create_engine(f"sqlite:///{src.as_posix()}", connect_args={"check_same_thread": False}))
generate()  # ensure Q1 + Q2 docs exist
print("seeded 31 tables; docs at", Q1_DIR)

init_db()
db = SessionLocal()
from app.services import bootstrap_defaults  # noqa: E402
ws = bootstrap_defaults(db)
actor = "maya.creator@cortex.local"

sql_ds = models.DataSource(workspace_id=ws.id, kind="sqlite", name="HR Source (SQLite)",
                           file_path=str(src), status="ok")
files_ds = models.DataSource(workspace_id=ws.id, kind="files", name="HR Policies (Directory)",
                             file_path=str(Q1_DIR), status="ok")
db.add(sql_ds); db.add(files_ds); db.commit(); db.refresh(sql_ds); db.refresh(files_ds)

print("\n[1] Compiling Context Lake from TWO connectors (SQL + Directory) …")
final = None
for ev in compile_datasource_events(sql_ds.id, ws.id, "HR Production Lake", "hr-production-lake",
                                    actor, doc_datasource_ids=[files_ds.id]):
    if ev["stage"] in ("documents", "done", "error", "enrich"):
        print("   ", ev["stage"], "->", ev.get("message", ""))
    final = ev
assert final["stage"] == "done", final
bundle = db.get(models.Bundle, final["bundle_id"])
docs = [c for c in db.scalars(select(models.Concept).where(
    models.Concept.bundle_id == bundle.id, models.Concept.type == "Document")).all()]
print(f"    -> {final['concepts']} concepts, {final.get('documents')} documents folded in")
assert final.get("documents", 0) >= 8, "documents were not folded into the lake"

print("\n[2] Context Ops — analyze the Q2 amendment pack …")
res = contextops.analyze(db, bundle, str(Q2_DIR), actor)
for pl in res["plans"]:
    m = pl["match"]
    print(f"    {pl['file']}: match={m['title'] + ' v' + str(m['version']) if m else 'NEW'} "
          f"-> recommend {pl['recommended']}")
notice = next((p for p in res["plans"] if "Notice" in p["file"]), None)
assert notice and notice["match"], "Q2 Notice Period did not match the Q1 policy"
print("    diff summary:", (notice["diff"].get("summary") or "")[:130])

print("\n[3] Context Ops — interpret a spoken instruction …")
decision = contextops.interpret("Keep both versions and link them, make the new one current from April 1st",
                                notice["recommended"], notice["incoming"], notice["match"])
print("    decision:", decision["strategy"], "| effective:", decision.get("effective_date"),
      "| via", decision.get("source"))

print("\n[4] Context Ops — apply the merge …")
ap = contextops.apply(db, bundle, file_path=notice["file_path"], match_path=notice["match"]["path"],
                      strategy=decision["strategy"], effective_date=decision.get("effective_date"),
                      notes=decision.get("notes", ""), actor=actor)
print("    ", ap["message"])
after = {c.path: c for c in db.scalars(select(models.Concept).where(
    models.Concept.bundle_id == bundle.id, models.Concept.type == "Document")).all()}
old = db.scalar(select(models.Concept).where(models.Concept.bundle_id == bundle.id,
                                             models.Concept.path == notice["match"]["path"]))
assert old and old.status == "deprecated", "old version not marked deprecated"
assert ap["new_path"] in after, "new version not written"
log = (Path(bundle.path) / "log.md").read_text(encoding="utf-8")
assert "contextops.apply" in log, "Context Ops change not in log.md"
print("    old marked:", old.status, "| new current:", ap["new_path"], "| logged: yes")

print("\n[5] Governed data query (live rows) …")
product = db.scalar(select(models.ContextProduct).where(
    models.ContextProduct.bundle_id == bundle.id).order_by(models.ContextProduct.id.desc()))
admin = db.scalar(select(models.User).where(models.User.role == "admin"))
eng = ds_svc.get_engine(sql_ds)
out = answer_question(db, "How many training enrollments have status completed?", product, admin,
                      engine=eng, gate_unapproved=False)
print("    Q: completed trainings ->", (out.get("answer") or "")[:160])
print("    SQL:", (out.get("sql") or "").replace("\n", " ")[:140])
assert "hr_training_enrollment" in (out.get("sql") or ""), "free-form SQL did not use the real table name"
assert out.get("outcome") == "answered", f"data query outcome={out.get('outcome')}"

db.close()
print("\n[OK] VERIFY CONTEXT OPS — two-connector lake, voice-assisted governed merge, and live data all working.")
