from pathlib import Path

import pytest

from app.ingestion.loaders.document_loader import PermanentIngestionError, load_documents

FIXTURES = Path(__file__).parent / "fixtures"


def _minimal_pdf(text: str) -> bytes:
    stream = f"BT /F1 12 Tf 20 80 Td ({text}) Tj ET\n".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (
            b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 144] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>"
        ),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"endstream",
    ]
    pdf = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, object_body in enumerate(objects, start=1):
        offsets.append(len(pdf))
        pdf.extend(f"{index} 0 obj\n".encode() + object_body + b"\nendobj\n")
    xref_offset = len(pdf)
    pdf.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        pdf.extend(f"{offset:010} 00000 n \n".encode())
    pdf.extend(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_offset}\n%%EOF".encode()
    )
    return bytes(pdf)


def test_text_loader_reads_utf8_and_preserves_page_metadata() -> None:
    content = (FIXTURES / "sample.txt").read_bytes()

    documents = load_documents("sample.txt", "text/plain", content)

    assert len(documents) == 1
    assert documents[0].page_content.startswith("Enterprise RAG ingestion sample.")
    assert documents[0].metadata == {"page_number": 1, "source_page_count": 1}


def test_pdf_loader_extracts_text_and_uses_one_based_page_numbers() -> None:
    documents = load_documents("sample.pdf", "application/pdf", _minimal_pdf("PDF sample text."))

    assert len(documents) == 1
    assert "PDF sample text." in documents[0].page_content
    assert documents[0].metadata["page_number"] == 1
    assert documents[0].metadata["source_page_count"] == 1


def test_scanned_or_empty_pdf_is_rejected_without_embedding_empty_content() -> None:
    with pytest.raises(PermanentIngestionError, match="no extractable text"):
        load_documents("empty.pdf", "application/pdf", _minimal_pdf(""))


def test_invalid_utf8_and_mismatched_type_are_rejected() -> None:
    with pytest.raises(PermanentIngestionError):
        load_documents("bad.txt", "text/plain", b"\xc3(")
    with pytest.raises(PermanentIngestionError):
        load_documents("bad.pdf", "text/plain", b"%PDF-")
