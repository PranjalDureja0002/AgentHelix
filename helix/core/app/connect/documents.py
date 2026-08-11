"""
Document conversion — the docling adapter.

Turns a file into :class:`~app.connect.passages.Segment` objects carrying the
author's own structure. Everything downstream of that (normalisation, furniture,
sizing) lives in ``passages.py`` and knows nothing about docling, so the
converter can be replaced without touching the chunking rules.

**Why docling rather than the pypdf path it replaces.** Measured against the
Fortis corpus, three things change, and each was a silent failure before:

* ``Scanned_Consent_Form_MRN-2019-000145.pdf`` yielded **0 characters** from
  ``pypdf`` and yields **1046** here, including the MRN — the only identifier
  that document shares with the hospital system. Every scanned document in the
  estate was previously ingested as an empty ``draft`` concept.
* The tariff table extracted as a column-major token run —
  ``Category ⏎ Room type ⏎ A ⏎ General ward ⏎ 3,500`` — in which no cap can be
  attributed to a category. Docling binds cells to their headers:
  ``A, Cap per day (INR) = 3,500``.
* Headings were lost entirely, so the exclusions clause arrived with nothing
  saying it was an exclusion. Docling attaches ``4.2 Exclusions`` to that chunk,
  which is what stops the retrieved passage from inverting.

**The torch setting at the top of this module is load-bearing, not tidiness.**
Docling's layout model calls ``torch.compile``. On Windows that invokes
TorchInductor, which shells out to the MSVC compiler ``cl.exe``; on a machine
without Visual Studio Build Tools the conversion fails outright with
``InvalidCxxCompiler``. Eager mode is slower per page and always available, which
is the correct trade for a converter that must not fail on a developer laptop.
It has to be set **before** torch is imported, so it cannot move into a function.
"""

from __future__ import annotations

import os

# Must precede any torch import. See the module docstring — without this,
# conversion raises InvalidCxxCompiler on any machine lacking MSVC.
os.environ.setdefault("TORCHDYNAMO_DISABLE", "1")
os.environ.setdefault("TORCH_COMPILE_DISABLE", "1")

import logging  # noqa: E402
from dataclasses import dataclass, field  # noqa: E402
from pathlib import Path  # noqa: E402

from .passages import Passage, Segment, build_passages, detect_furniture  # noqa: E402

log = logging.getLogger(__name__)

#: Extensions docling handles. Compared with the pypdf-era set this adds
#: presentations and images, which is most of what a hospital's SharePoint
#: actually contains.
SUPPORTED = {
    ".pdf", ".docx", ".pptx", ".xlsx", ".xls",
    ".md", ".markdown", ".txt", ".rst", ".log", ".csv", ".tsv",
    ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp",
    ".html", ".htm", ".adoc",
}

#: Formats where a missing text layer means OCR did the work.
_RASTER = {".pdf", ".png", ".jpg", ".jpeg", ".tiff", ".tif", ".bmp", ".webp"}

_converter = None


def _get_converter():
    """One converter, built lazily.

    Construction loads the layout model and the OCR engine — several seconds and
    several hundred megabytes of RAM. Building one per file would dominate the
    cost of a 20,000-document ingest.
    """
    global _converter
    if _converter is None:
        from docling.document_converter import DocumentConverter

        _converter = DocumentConverter()
    return _converter


def available() -> bool:
    """Whether docling can be used at all.

    A deployment that has not installed the converter should degrade to the
    legacy text path with that fact recorded on the concept, rather than fail
    the ingest — but it must never do so *silently*, which is why callers are
    expected to surface this.
    """
    try:
        import docling  # noqa: F401

        return True
    except ImportError:
        return False


@dataclass
class Conversion:
    """The outcome of converting one file."""

    passages: list[Passage] = field(default_factory=list)
    page_count: int = 0
    extraction: str = ""
    title: str | None = None
    #: Set when nothing could be extracted. The caller writes a `draft` concept
    #: carrying this text, so a reader is told why a document is empty rather
    #: than being handed silence.
    failure: str | None = None

    @property
    def ok(self) -> bool:
        return self.failure is None and bool(self.passages)

    @property
    def used_ocr(self) -> bool:
        return "ocr" in self.extraction


def _had_text_layer(path: Path) -> bool:
    """Did the PDF already carry extractable text?

    This is how ``extraction`` distinguishes ``docling/pdf`` from
    ``docling/pdf+ocr``, and the distinction is not cosmetic: an answer sourced
    from OCR carries transcription risk that an answer sourced from a text layer
    does not, and a reader is entitled to know which they are looking at.
    """
    if path.suffix.lower() != ".pdf":
        return True
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        # Only the first few pages: a document whose text layer starts on page 1
        # has one, and reading 400 pages to find out is waste.
        for page in reader.pages[:5]:
            if (page.extract_text() or "").strip():
                return True
        return False
    except Exception:  # noqa: BLE001
        # An unreadable header is not evidence either way; assume a text layer so
        # the extraction label does not over-claim that OCR ran.
        return True


def _page_span(chunk) -> tuple[int | None, int | None]:
    pages: set[int] = set()
    for item in (getattr(chunk.meta, "doc_items", None) or []):
        for prov in (getattr(item, "prov", None) or []):
            page_no = getattr(prov, "page_no", None)
            if page_no:
                pages.add(int(page_no))
    if not pages:
        return None, None
    return min(pages), max(pages)


def _kind(chunk) -> str:
    """Map docling's item labels onto our passage kinds.

    ``table`` wins over everything else present in the same chunk: a chunk that
    contains a table plus its lead-in sentence is a table, and treating it as
    prose would let the sizing stage split it.
    """
    labels = {
        str(getattr(item, "label", "")).lower()
        for item in (getattr(chunk.meta, "doc_items", None) or [])
    }
    if any("table" in label for label in labels):
        return "table"
    if any("list" in label for label in labels):
        return "list"
    if any("caption" in label for label in labels):
        return "caption"
    if any("code" in label for label in labels):
        return "code"
    # Docling's layout model classifies running headers and footers on the
    # VISUAL page, and its chunker already drops them — measured on the Fortis
    # policy, zero chunks carry the footer. This branch exists for the case
    # where a labelled item reaches us anyway: mark it rather than let it embed
    # as prose, because "Fortis Healthcare Limited — Confidential — Page 2"
    # embedded once per page makes every passage slightly similar to every other.
    if labels and all("page_header" in l or "page_footer" in l for l in labels):
        return "furniture"
    if labels and all("title" in l or "heading" in l or "section_header" in l for l in labels):
        return "heading"
    return "prose"


def convert(path: str | Path, *, document_title: str | None = None) -> Conversion:
    """Convert one file into passages.

    Never raises for a bad document. A corrupt file, an unsupported format and a
    scan with nothing legible on it are all *outcomes*, and each returns a
    ``Conversion`` carrying the reason — because a batch of twenty thousand
    documents in which one bad file aborts the run is not an ingest pipeline.
    """
    path = Path(path)
    suffix = path.suffix.lower()

    if suffix not in SUPPORTED:
        return Conversion(
            failure=f"{suffix or 'A file with no extension'} is not a format this "
                    f"connector can extract.",
            extraction="unsupported",
        )
    if not available():
        return Conversion(
            failure="The document converter is not installed on this deployment, "
                    "so this file was catalogued but not read.",
            extraction="unavailable",
        )
    if not path.exists():
        return Conversion(failure="The file was listed by discovery and is now gone.",
                          extraction="missing")

    had_text = _had_text_layer(path)

    try:
        result = _get_converter().convert(str(path))
    except Exception as exc:  # noqa: BLE001
        # Docling raises a single ConversionError carrying the underlying causes.
        # The message is kept because it names the real problem — a missing
        # compiler, a password-protected PDF — and a generic string would not.
        log.warning("conversion failed for %s: %s", path.name, exc)
        return Conversion(
            failure=f"The converter could not read this file: {str(exc)[:300]}",
            extraction="failed",
        )

    doc = result.document
    page_count = len(getattr(doc, "pages", {}) or {})

    if suffix in _RASTER:
        extraction = "docling/pdf+ocr" if not had_text else "docling/pdf"
    else:
        extraction = f"docling/{suffix.lstrip('.')}"

    try:
        from docling_core.transforms.chunker.hybrid_chunker import HybridChunker

        chunks = list(HybridChunker().chunk(doc))
    except Exception as exc:  # noqa: BLE001
        log.warning("chunking failed for %s: %s", path.name, exc)
        return Conversion(page_count=page_count, extraction=extraction,
                          failure=f"The document was read but could not be segmented: {exc}")

    segments: list[Segment] = []
    for chunk in chunks:
        text = (chunk.text or "").strip()
        if not text:
            continue
        page_from, page_to = _page_span(chunk)
        segments.append(Segment(
            text=text,
            kind=_kind(chunk),
            page_from=page_from,
            page_to=page_to,
            heading_path=list(getattr(chunk.meta, "headings", None) or []),
        ))

    if not segments:
        return Conversion(
            page_count=page_count,
            extraction=extraction,
            failure=("No text could be extracted. For a scanned document this usually "
                     "means the page images are too degraded to read."
                     if not had_text else
                     "The file was read successfully and contains no text."),
        )

    # Furniture is detected across PAGES, not chunks — a running header repeats
    # per page, and chunk boundaries do not align with page boundaries.
    page_texts: dict[int, list[str]] = {}
    for seg in segments:
        if seg.page_from:
            page_texts.setdefault(seg.page_from, []).append(seg.text)
    furniture = detect_furniture(["\n".join(v) for v in page_texts.values()])

    passages = build_passages(segments, extraction=extraction, furniture=furniture)

    title = document_title
    if title is None:
        first = next((s for s in segments if s.heading_path), None)
        title = first.heading_path[0] if first else path.stem

    return Conversion(passages=passages, page_count=page_count,
                      extraction=extraction, title=title)
