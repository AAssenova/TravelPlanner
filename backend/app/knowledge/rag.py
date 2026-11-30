import hashlib
import json
from pathlib import Path
from threading import Lock

import httpx
from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from pypdf import PdfReader

from app.core.config import settings


_lock = Lock()
_stores: dict[str, Chroma] = {}


class OllamaHTTPEmbeddings(Embeddings):
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        if self.base_url.endswith("/v1"):
            self.base_url = self.base_url[:-3]
        self.model = model

    def _embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        with httpx.Client(timeout=300.0) as client:
            for text in texts:
                response = client.post(
                    f"{self.base_url}/api/embed",
                    json={"model": self.model, "input": [text]},
                )
                response.raise_for_status()
                batch = response.json().get("embeddings")
                if not batch or len(batch) != 1:
                    raise RuntimeError("Ollama returned an invalid embedding response")
                vectors.extend(batch)
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed(texts)

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text])[0]


def _embeddings() -> Embeddings:
    provider = settings.rag_embedding_provider.strip().lower()
    if provider == "ollama":
        return OllamaHTTPEmbeddings(
            base_url=settings.ollama_base_url,
            model=settings.ollama_embedding_model,
        )
    if provider == "openai":
        if not settings.openai_api_key:
            raise RuntimeError("RAG_EMBEDDING_PROVIDER=openai requires OPENAI_API_KEY")
        return OpenAIEmbeddings(
            model=settings.rag_embedding_model,
            api_key=settings.openai_api_key,
        )
    raise ValueError(f"Unsupported RAG_EMBEDDING_PROVIDER: {settings.rag_embedding_provider}")


def _vector_store() -> Chroma:
    source_path = Path(settings.rag_pdf_path)
    if not source_path.is_file():
        raise FileNotFoundError(
            f"RAG PDF not found at {source_path}. Mount the selected course PDF read-only "
            "using RAG_PDF_DIRECTORY and set RAG_PDF_PATH to its container path."
        )

    digest = hashlib.sha256(source_path.read_bytes()).hexdigest()[:16]
    collection_name = f"travelmind_course_{digest}"
    with _lock:
        if collection_name in _stores:
            return _stores[collection_name]

        embeddings = _embeddings()
        store = Chroma(
            collection_name=collection_name,
            embedding_function=embeddings,
            persist_directory=settings.rag_chroma_path,
        )
        if store._collection.count() == 0:
            pages = PdfReader(str(source_path)).pages
            documents = [
                Document(
                    page_content=page.extract_text() or "",
                    metadata={"source": source_path.name, "page": page_number},
                )
                for page_number, page in enumerate(pages)
            ]
            documents = [document for document in documents if document.page_content.strip()]
            if not documents:
                raise ValueError(f"No extractable text found in RAG PDF: {source_path.name}")
            splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=150)
            chunks = splitter.split_documents(documents)
            store.add_documents(chunks)
        _stores[collection_name] = store
        return store


def search_reference(query: str, limit: int = 3) -> dict:
    documents = _vector_store().similarity_search(query, k=limit)
    sources = []
    context_parts = []
    for document in documents:
        page = int(document.metadata["page"]) + 1
        source = {"file": document.metadata["source"], "page": page}
        if source not in sources:
            sources.append(source)
        context_parts.append(f"[Page {page}]\n{document.page_content}")
    return {"context": "\n\n".join(context_parts), "sources": sources}


def source_status() -> dict:
    path = Path(settings.rag_pdf_path)
    return {
        "available": path.is_file(),
        "file_name": path.name,
        "embedding_provider": settings.rag_embedding_provider,
        "embedding_model": (
            settings.ollama_embedding_model
            if settings.rag_embedding_provider.lower() == "ollama"
            else settings.rag_embedding_model
        ),
    }


def parse_tool_result(value: str) -> dict:
    parsed = json.loads(value)
    if not isinstance(parsed, dict) or "context" not in parsed or "sources" not in parsed:
        raise ValueError("PDF search tool returned an invalid result")
    return parsed
