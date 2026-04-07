import json
import logging
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

from src.config.settings import PROJECT_ROOT


logger = logging.getLogger(__name__)

KNOWLEDGE_BASE_PATH = PROJECT_ROOT / "data" / "knowledge_base" / "incidents.json"
INDEX_DIR = PROJECT_ROOT / "data" / "faiss_index"
INDEX_PATH = INDEX_DIR / "index.faiss"
METADATA_PATH = INDEX_DIR / "metadata.json"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


class RAGService:
    def __init__(self) -> None:
        self._encoder: SentenceTransformer | None = None
        self._index: faiss.IndexFlatL2 | None = None
        self._incidents: list[dict[str, Any]] = []

    @property
    def encoder(self) -> SentenceTransformer:
        if self._encoder is None:
            logger.info("Loading embedding model: %s", EMBEDDING_MODEL)
            self._encoder = SentenceTransformer(EMBEDDING_MODEL)
        return self._encoder

    @property
    def is_ready(self) -> bool:
        return self._index is not None and len(self._incidents) > 0

    def build_index(self) -> None:
        raw = json.loads(KNOWLEDGE_BASE_PATH.read_text())
        self._incidents = raw

        texts = [incident["log"] for incident in self._incidents]
        logger.info("Encoding %d incidents...", len(texts))
        embeddings = self.encoder.encode(texts, show_progress_bar=False)
        embeddings_np = np.array(embeddings, dtype=np.float32)

        dimension = embeddings_np.shape[1]
        self._index = faiss.IndexFlatL2(dimension)
        self._index.add(embeddings_np)

        INDEX_DIR.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self._index, str(INDEX_PATH))
        METADATA_PATH.write_text(json.dumps(self._incidents, indent=2))

        logger.info(
            "FAISS index built | vectors=%d | dimension=%d | saved to %s",
            self._index.ntotal,
            dimension,
            INDEX_PATH,
        )

    def load_index(self) -> None:
        if INDEX_PATH.exists() and METADATA_PATH.exists():
            self._index = faiss.read_index(str(INDEX_PATH))
            self._incidents = json.loads(METADATA_PATH.read_text())
            logger.info("FAISS index loaded | vectors=%d", self._index.ntotal)
        else:
            logger.info("No existing index found, building from scratch...")
            self.build_index()

    def retrieve(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        if not self.is_ready:
            self.load_index()

        query_embedding = self.encoder.encode([query])
        query_np = np.array(query_embedding, dtype=np.float32)

        distances, indices = self._index.search(query_np, top_k)

        results = []
        for i, idx in enumerate(indices[0]):
            if idx == -1:
                continue
            incident = self._incidents[idx].copy()
            incident["similarity_score"] = round(1 / (1 + float(distances[0][i])), 4)
            results.append(incident)

        logger.info("Retrieved %d similar incidents for query", len(results))
        return results


rag_service = RAGService()
