from pathlib import Path
from tempfile import NamedTemporaryFile

from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain_core.documents import Document

from app.ingestion.extractors.normalizer import normalize_text


class PermanentIngestionError(ValueError):
    """The stored document cannot be ingested without changing its contents."""


def load_documents(file_name: str, content_type: str, content: bytes) -> list[Document]:
    extension = Path(file_name).suffix.lower()
    if extension == ".pdf" and content_type.lower() == "application/pdf":
        if not content.startswith(b"%PDF-"):
            raise PermanentIngestionError("Stored document is not a valid PDF payload.")
        suffix = ".pdf"
        loader_type = "pdf"
    elif extension == ".txt" and content_type.lower().split(";", 1)[0].strip() == "text/plain":
        suffix = ".txt"
        loader_type = "text"
    else:
        raise PermanentIngestionError("Stored document type is outside the ingestion allowlist.")

    with NamedTemporaryFile(suffix=suffix) as temporary_file:
        temporary_file.write(content)
        temporary_file.flush()
        path = Path(temporary_file.name)
        try:
            documents = (
                PyPDFLoader(str(path)).load()
                if loader_type == "pdf"
                else TextLoader(str(path), encoding="utf-8", autodetect_encoding=False).load()
            )
        except (UnicodeDecodeError, OSError, RuntimeError, ValueError) as error:
            raise PermanentIngestionError("Stored document could not be decoded safely.") from error

    loaded: list[Document] = []
    source_page_count = len(documents) if loader_type == "pdf" else 1
    for document in documents:
        normalized = normalize_text(document.page_content)
        if not normalized:
            continue
        source_page = document.metadata.get("page")
        page_number = int(source_page) + 1 if source_page is not None else 1
        loaded.append(
            Document(
                page_content=normalized,
                metadata={
                    "page_number": page_number,
                    "source_page_count": source_page_count,
                },
            )
        )
    if not loaded:
        raise PermanentIngestionError("Document contains no extractable text.")
    return loaded
