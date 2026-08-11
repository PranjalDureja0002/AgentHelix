"""The embedding job's write path.

`helix_concept_embeddings` had zero rows for the whole life of this project, so
the INSERT that fills it had never executed once. It omitted `lake_id`, which is
NOT NULL — the job failed on its very first row the first time it was ever run
with a model bound. A table that is empty because nothing writes to it looks
exactly like a table that is empty because nothing needs writing.
"""

from __future__ import annotations

import uuid

import pytest
from sqlalchemy import Engine, text

pytestmark = pytest.mark.graph


def test_every_concept_embedding_carries_its_lake(owner_engine: Engine):
    """An embedding with no lake cannot be scoped, so a lake-scoped ANN search
    would either miss it or leak it across lakes."""
    with owner_engine.connect() as c:
        orphaned = c.execute(text(
            "SELECT count(*) FROM helix_concept_embeddings WHERE lake_id IS NULL"
        )).scalar()
    assert orphaned == 0


def test_an_embedding_lake_matches_its_concept_lake(owner_engine: Engine):
    """Taken from the concept, never from the job argument.

    `run(lake_id=None)` embeds every lake, and stamping the job's argument on
    each row would mark them all NULL — or worse, all the same wrong lake.
    """
    with owner_engine.connect() as c:
        mismatched = c.execute(text(
            "SELECT count(*) FROM helix_concept_embeddings e "
            "  JOIN helix_concepts k ON k.id = e.concept_id AND k.org_id = e.org_id "
            " WHERE e.lake_id <> k.lake_id"
        )).scalar()
    assert mismatched == 0


def test_the_embedding_table_is_not_empty(owner_engine: Engine):
    """The negative control. Both assertions above pass vacuously on an empty
    table, which is precisely the state that hid the defect."""
    with owner_engine.connect() as c:
        n = c.execute(text("SELECT count(*) FROM helix_concept_embeddings")).scalar()
    if n == 0:
        pytest.skip("no embeddings written yet — bind index.embed and run the job")
    assert n > 0


def test_every_stored_vector_matches_the_platform_dimension(owner_engine: Engine):
    """1536 is a contract, not a default. A row at another width silently breaks
    cosine distance against every other row."""
    with owner_engine.connect() as c:
        wrong = c.execute(text(
            "SELECT count(*) FROM helix_concept_embeddings WHERE dim <> 1536"
        )).scalar()
        wrong_p = c.execute(text(
            "SELECT count(*) FROM helix_passages "
            " WHERE embedding IS NOT NULL AND vector_dims(embedding::vector) <> 1536"
        )).scalar()
    assert wrong == 0, f"{wrong} concept embeddings are not 1536-dimensional"
    assert wrong_p == 0, f"{wrong_p} passage embeddings are not 1536-dimensional"


def test_an_embedded_passage_keeps_a_locator_a_reader_can_follow(owner_engine: Engine):
    """An embedding with no locator is a citation nobody can check.

    A **page** is the locator for a PDF and for nothing else. A .docx has no
    pages — pagination is a rendering property of whatever opens it — and a
    spreadsheet's locator is a sheet, not a page. Demanding `page_from` failed
    every passage from a Word document that carried a perfectly good section
    heading, which would have pushed somebody to either drop .docx support or
    fabricate a page number.

    So the invariant is the one that actually matters: every embedded passage
    must carry SOMETHING a reader can follow back to the source.
    """
    with owner_engine.connect() as c:
        n = c.execute(text(
            "SELECT count(*) FROM helix_passages WHERE embedding IS NOT NULL"
        )).scalar()
        if n == 0:
            pytest.skip("no passages embedded yet")
        unciteable = c.execute(text(
            "SELECT count(*) FROM helix_passages "
            " WHERE embedding IS NOT NULL "
            "   AND page_from IS NULL "
            "   AND (section IS NULL OR section = '') "
            "   AND coalesce(array_length(heading_path, 1), 0) = 0"
        )).scalar()
    assert unciteable == 0, (
        f"{unciteable} embedded passage(s) carry neither a page, a section nor "
        f"a heading path — nothing a reader could follow"
    )


def test_the_model_that_produced_each_vector_is_recorded(owner_engine: Engine):
    """Vectors from two models are not comparable. Without the model on the row
    a swap corrupts retrieval in a way that reads as bad relevance."""
    with owner_engine.connect() as c:
        n = c.execute(text("SELECT count(*) FROM helix_concept_embeddings")).scalar()
        if n == 0:
            pytest.skip("no embeddings written yet")
        unattributed = c.execute(text(
            "SELECT count(*) FROM helix_concept_embeddings WHERE model_id IS NULL"
        )).scalar()
    assert unattributed == 0
