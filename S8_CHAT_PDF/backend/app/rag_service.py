from __future__ import annotations

from dataclasses import dataclass
from typing import Any, List, Tuple

from langchain_community.document_loaders import PyPDFLoader
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from langchain_text_splitters import RecursiveCharacterTextSplitter

from app.config import GROQ_API_KEY, GROQ_MODEL, VECTORSTORE_DIR


@dataclass
class RetrievalResult:
    content: str
    score: float


class RAGService:
    def __init__(self) -> None:
        self._embeddings: HuggingFaceEmbeddings | None = None
        self.vectorstore: FAISS | None = None

    @property
    def embeddings(self) -> HuggingFaceEmbeddings:
        if self._embeddings is None:
            self._embeddings = HuggingFaceEmbeddings(
                model_name="sentence-transformers/all-MiniLM-L6-v2"
            )
        return self._embeddings

    def process_pdf(self, pdf_path: str) -> tuple[int, list[dict[str, Any]]]:
        loader = PyPDFLoader(pdf_path)
        docs = loader.load()
        pages: list[dict[str, Any]] = []
        for i, doc in enumerate(docs):
            raw = (doc.page_content or "").strip()
            pages.append({"page": i + 1, "content": raw})

        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=150,
            separators=["\n\n", "\n", ". ", " ", ""],
        )
        chunks = text_splitter.split_documents(docs)
        if not chunks:
            raise ValueError("No se pudo extraer texto útil del PDF.")

        self.vectorstore = FAISS.from_documents(chunks, self.embeddings)
        VECTORSTORE_DIR.mkdir(parents=True, exist_ok=True)
        self.vectorstore.save_local(str(VECTORSTORE_DIR))
        return len(chunks), pages

    def _load_store(self) -> None:
        if self.vectorstore is None and VECTORSTORE_DIR.exists():
            self.vectorstore = FAISS.load_local(
                str(VECTORSTORE_DIR),
                self.embeddings,
                allow_dangerous_deserialization=True,
            )

    def retrieve(self, question: str, top_k: int = 4) -> List[RetrievalResult]:
        self._load_store()
        if self.vectorstore is None:
            raise ValueError("No hay un PDF procesado todavía.")

        results: List[Tuple[Document, float]] = (
            self.vectorstore.similarity_search_with_score(question, k=top_k)
        )
        mapped = [
            RetrievalResult(content=doc.page_content.strip(), score=float(score))
            for doc, score in results
            if doc.page_content.strip()
        ]
        return mapped

    def answer(self, question: str, top_k: int = 4) -> tuple[str, List[RetrievalResult]]:
        retrieved = self.retrieve(question, top_k=top_k)
        if not retrieved:
            return (
                "No encontré contexto suficiente en el PDF para responder con confianza.",
                [],
            )

        # In FAISS score, lower distance means more relevant.
        best_score = min(item.score for item in retrieved)
        if best_score > 1.5:
            return (
                "No encontré contexto suficiente en el PDF para responder con confianza.",
                retrieved,
            )

        if not GROQ_API_KEY:
            raise ValueError("Falta GROQ_API_KEY en backend/.env.")

        context = "\n\n---\n\n".join(item.content for item in retrieved)
        prompt = ChatPromptTemplate.from_template(
            """
Eres un asistente experto en análisis de documentos.
Responde solamente con base en el contexto.
Si la respuesta no está en el contexto, indícalo claramente.

Pregunta:
{question}

Contexto:
{context}
"""
        )
        llm = ChatGroq(api_key=GROQ_API_KEY, model_name=GROQ_MODEL, temperature=0.1)
        chain = prompt | llm
        response = chain.invoke({"question": question, "context": context})
        return response.content, retrieved
