"""
NetEng KB - Semantic Search Module
Lightweight vector search using sentence-transformers + numpy
Avoids ChromaDB ARM64/onnxruntime issues
"""
import json
import logging
import pickle
from pathlib import Path
from typing import Optional

import numpy as np

logger = logging.getLogger(__name__)

# Lazy load sentence-transformers to speed up startup
_model = None
_model_name = "all-MiniLM-L6-v2"


def get_embedding_model():
    """Lazy load the embedding model"""
    global _model
    if _model is None:
        try:
            from sentence_transformers import SentenceTransformer
            logger.info(f"Loading embedding model: {_model_name}")
            _model = SentenceTransformer(_model_name)
            logger.info("Embedding model loaded successfully")
        except ImportError:
            logger.warning("sentence-transformers not installed, semantic search disabled")
            return None
        except Exception as e:
            logger.warning(f"Failed to load embedding model: {e}")
            logger.warning("Semantic search will be disabled, falling back to BM25 only")
            return None
    return _model


class VectorStore:
    """Simple numpy-based vector store for semantic search"""
    
    def __init__(self, persist_path: str = "data/vectors.pkl"):
        self.persist_path = Path(persist_path)
        self.persist_path.parent.mkdir(parents=True, exist_ok=True)
        
        # In-memory storage
        self.embeddings: Optional[np.ndarray] = None
        self.metadata: list[dict] = []
        
        # Load from disk if exists
        self._load()
    
    def _load(self):
        """Load vectors from disk"""
        if self.persist_path.exists():
            try:
                with open(self.persist_path, "rb") as f:
                    data = pickle.load(f)
                    self.embeddings = data.get("embeddings")
                    self.metadata = data.get("metadata", [])
                logger.info(f"Loaded {len(self.metadata)} vectors from disk")
            except Exception as e:
                logger.warning(f"Failed to load vectors: {e}")
    
    def _save(self):
        """Persist vectors to disk"""
        try:
            with open(self.persist_path, "wb") as f:
                pickle.dump({
                    "embeddings": self.embeddings,
                    "metadata": self.metadata
                }, f)
            logger.info(f"Saved {len(self.metadata)} vectors to disk")
        except Exception as e:
            logger.error(f"Failed to save vectors: {e}")
    
    def add(self, texts: list[str], metadatas: list[dict]):
        """Add documents to the vector store"""
        model = get_embedding_model()
        if model is None:
            logger.warning("Embedding model not available, skipping vector indexing")
            return
        
        # Generate embeddings
        new_embeddings = model.encode(texts, show_progress_bar=False)
        
        # Append to existing
        if self.embeddings is None:
            self.embeddings = new_embeddings
        else:
            self.embeddings = np.vstack([self.embeddings, new_embeddings])
        
        self.metadata.extend(metadatas)
        self._save()
        
        logger.info(f"Added {len(texts)} documents to vector store")
    
    def clear(self):
        """Clear all vectors"""
        self.embeddings = None
        self.metadata = []
        if self.persist_path.exists():
            self.persist_path.unlink()
        logger.info("Vector store cleared")
    
    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """
        Semantic search using cosine similarity
        Returns list of {id, file_path, title, score, ...}
        """
        model = get_embedding_model()
        if model is None or self.embeddings is None or len(self.embeddings) == 0:
            return []
        
        # Encode query
        query_embedding = model.encode([query], show_progress_bar=False)[0]
        
        # Cosine similarity
        similarities = self._cosine_similarity(query_embedding, self.embeddings)
        
        # Get top-k indices
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        for idx in top_indices:
            result = self.metadata[idx].copy()
            result["semantic_score"] = float(similarities[idx])
            results.append(result)
        
        return results
    
    def _cosine_similarity(self, query: np.ndarray, documents: np.ndarray) -> np.ndarray:
        """Compute cosine similarity between query and all documents"""
        # Normalize
        query_norm = query / (np.linalg.norm(query) + 1e-9)
        doc_norms = documents / (np.linalg.norm(documents, axis=1, keepdims=True) + 1e-9)
        
        # Dot product
        similarities = np.dot(doc_norms, query_norm)
        return similarities


class HybridSearch:
    """
    Hybrid search combining BM25 (FTS5) with semantic vector search
    Uses Reciprocal Rank Fusion (RRF) for score combination
    """
    
    def __init__(self, db, vector_store: VectorStore, alpha: float = 0.5):
        """
        Args:
            db: Database instance with fuzzy_search method
            vector_store: VectorStore instance
            alpha: Weight for semantic search (0=pure BM25, 1=pure semantic)
        """
        self.db = db
        self.vector_store = vector_store
        self.alpha = alpha
    
    async def search(self, query: str, top_k: int = 10) -> list[dict]:
        """
        Hybrid search using RRF (Reciprocal Rank Fusion)
        
        RRF formula: score = sum(1 / (k + rank)) for each ranking list
        where k is a constant (usually 60)
        """
        k = 60  # RRF constant
        
        # Get BM25 results from FTS5
        bm25_results = await self.db.fuzzy_search(query, limit=top_k * 2)
        
        # Get semantic results
        semantic_results = self.vector_store.search(query, top_k=top_k * 2)
        
        # If semantic search unavailable, just use BM25
        if not semantic_results:
            return bm25_results[:top_k]
        
        # Build file_path -> rank maps
        bm25_ranks = {r["file_path"]: i for i, r in enumerate(bm25_results)}
        semantic_ranks = {r["file_path"]: i for i, r in enumerate(semantic_results)}
        
        # Get all unique file paths
        all_paths = set(bm25_ranks.keys()) | set(semantic_ranks.keys())
        
        # Compute RRF scores
        rrf_scores = {}
        for path in all_paths:
            bm25_rank = bm25_ranks.get(path, len(bm25_results))
            semantic_rank = semantic_ranks.get(path, len(semantic_results))
            
            # RRF with alpha weighting
            bm25_score = (1 - self.alpha) * (1 / (k + bm25_rank))
            semantic_score = self.alpha * (1 / (k + semantic_rank))
            
            rrf_scores[path] = bm25_score + semantic_score
        
        # Sort by RRF score
        sorted_paths = sorted(rrf_scores.keys(), key=lambda p: rrf_scores[p], reverse=True)
        
        # Build result list with metadata from BM25 results (has snippets)
        bm25_dict = {r["file_path"]: r for r in bm25_results}
        semantic_dict = {r["file_path"]: r for r in semantic_results}
        
        results = []
        for path in sorted_paths[:top_k]:
            if path in bm25_dict:
                result = bm25_dict[path].copy()
            elif path in semantic_dict:
                result = semantic_dict[path].copy()
                # Semantic results don't have content/snippet, fetch from DB
                entry = await self.db.get_entry_by_path(path)
                if entry:
                    # Use content as snippet (truncated) if snippet not available
                    result["snippet"] = entry["content"][:500] + "..."
                    result["content"] = entry["content"]
            else:
                continue
            
            result["rrf_score"] = rrf_scores[path]
            result["bm25_rank"] = bm25_ranks.get(path, -1)
            result["semantic_rank"] = semantic_ranks.get(path, -1)
            results.append(result)
        
        return results


# Singleton instances
vector_store = VectorStore()
