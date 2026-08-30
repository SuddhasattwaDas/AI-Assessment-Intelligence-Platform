"""
Embedding Service for Semantic Question-Answer Matching.

Provides text embedding generation and similarity computation.
Supports multiple embedding providers with a unified interface.
"""
import os
import hashlib
import logging
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass
from abc import ABC, abstractmethod

import numpy as np

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingConfig:
    """Configuration for embedding service."""
    provider: str = "local"  # "local", "openai", "huggingface", "sentence_transformers"
    model: str = "all-MiniLM-L6-v2"
    dimension: int = 384
    batch_size: int = 32
    cache_dir: str = "./embedding_cache"


class EmbeddingProvider(ABC):
    """Abstract base class for embedding providers."""
    
    @abstractmethod
    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding for a single text."""
        pass
    
    @abstractmethod
    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        """Generate embeddings for multiple texts."""
        pass
    
    @abstractmethod
    def similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors."""
        pass
    
    @property
    @abstractmethod
    def dimension(self) -> int:
        """Return embedding dimension."""
        pass
    
    @property
    @abstractmethod
    def model_name(self) -> str:
        """Return model name."""
        pass


class LocalEmbeddingProvider(EmbeddingProvider):
    """Local embedding provider using sentence-transformers."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2", cache_dir: str = "./embedding_cache"):
        self._model_name = model_name
        self._cache_dir = cache_dir
        self._model = None
        self._embedding_cache: Dict[str, np.ndarray] = {}
        os.makedirs(cache_dir, exist_ok=True)
    
    @property
    def dimension(self) -> int:
        return 384  # all-MiniLM-L6-v2 dimension
    
    @property
    def model_name(self) -> str:
        return self._model_name
    
    def _get_model(self):
        """Lazy load the model."""
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer
                self._model = SentenceTransformer(self._model_name, cache_folder=self._cache_dir)
            except ImportError:
                logger.warning("sentence-transformers not installed, using fallback")
                self._model = None
        return self._model
    
    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding for a single text."""
        return self.embed_batch([text])[0]
    
    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        """Generate embeddings for multiple texts with caching."""
        # Check cache first
        uncached_texts = []
        uncached_indices = []
        results = [None] * len(texts)
        
        for i, text in enumerate(texts):
            cache_key = self._get_cache_key(text)
            if cache_key in self._embedding_cache:
                results[i] = self._embedding_cache[cache_key]
            else:
                uncached_texts.append(text)
                uncached_indices.append(i)
        
        # Generate embeddings for uncached texts
        if uncached_texts:
            model = self._get_model()
            if model is not None:
                embeddings = model.encode(uncached_texts, convert_to_numpy=True, normalize_embeddings=True)
            else:
                # Fallback: random embeddings for testing
                logger.warning("Using random embeddings - sentence-transformers not available")
                embeddings = [np.random.randn(self.dimension).astype(np.float32) for _ in uncached_texts]
            
            # Store in cache and results
            for idx, embedding in zip(uncached_indices, embeddings):
                cache_key = self._get_cache_key(texts[idx])
                self._embedding_cache[cache_key] = embedding
                results[idx] = embedding
        
        return results
    
    def _get_cache_key(self, text: str) -> str:
        """Generate cache key from text and model."""
        content = f"{self._model_name}:{text}"
        return hashlib.sha256(content.encode()).hexdigest()
    
    def similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors."""
        # Vectors are already normalized from sentence-transformers
        return float(np.dot(vec_a, vec_b))


class OpenAIEmbeddingProvider(EmbeddingProvider):
    """OpenAI embedding provider."""
    
    def __init__(self, model: str = "text-embedding-3-small", api_key: Optional[str] = None):
        self._model_name = model
        self._api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._dimension = 1536 if "3-small" in model else 3072
        self._client = None
    
    @property
    def dimension(self) -> int:
        return self._dimension
    
    @property
    def model_name(self) -> str:
        return self._model_name
    
    def _get_client(self):
        if self._client is None:
            from openai import OpenAI
            self._client = OpenAI(api_key=self._api_key)
        return self._client
    
    def embed_text(self, text: str) -> np.ndarray:
        return self.embed_batch([text])[0]
    
    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        if not self._api_key:
            logger.warning("No OpenAI API key, using random embeddings")
            return [np.random.randn(self.dimension).astype(np.float32) for _ in texts]
        
        try:
            client = self._get_client()
            response = client.embeddings.create(
                model=self._model_name,
                input=texts
            )
            return [np.array(e.embedding, dtype=np.float32) for e in response.data]
        except Exception as e:
            logger.error(f"OpenAI embedding failed: {e}")
            return [np.random.randn(self.dimension).astype(np.float32) for _ in texts]
    
    def similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        # Normalize vectors
        norm_a = np.linalg.norm(vec_a)
        norm_b = np.linalg.norm(vec_b)
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return float(np.dot(vec_a / norm_a, vec_b / norm_b))


class EmbeddingService:
    """Main embedding service with provider abstraction."""
    
    def __init__(self, config: Optional[EmbeddingConfig] = None):
        self.config = config or EmbeddingConfig()
        self.provider = self._create_provider()
        self._embedding_cache: Dict[str, np.ndarray] = {}
    
    def _create_provider(self) -> EmbeddingProvider:
        """Create embedding provider based on config."""
        if self.config.provider == "openai":
            return OpenAIEmbeddingProvider(
                model=self.config.model,
            )
        elif self.config.provider == "local" or self.config.provider == "sentence_transformers":
            return LocalEmbeddingProvider(
                model_name=self.config.model,
                cache_dir=self.config.cache_dir,
            )
        else:
            logger.warning(f"Unknown provider {self.config.provider}, falling back to local")
            return LocalEmbeddingProvider(
                model_name=self.config.model,
                cache_dir=self.config.cache_dir,
            )
    
    def embed_text(self, text: str) -> np.ndarray:
        """Generate embedding for a single text."""
        return self.provider.embed_text(text)
    
    def embed_batch(self, texts: List[str]) -> List[np.ndarray]:
        """Generate embeddings for multiple texts."""
        return self.provider.embed_batch(texts)
    
    def similarity(self, vec_a: np.ndarray, vec_b: np.ndarray) -> float:
        """Compute cosine similarity between two vectors."""
        return self.provider.similarity(vec_a, vec_b)
    
    def get_embedding_with_metadata(self, text: str) -> Dict[str, Any]:
        """Generate embedding with metadata."""
        embedding = self.embed_text(text)
        text_hash = hashlib.sha256(text.encode()).hexdigest()[:16]
        
        return {
            "embedding": embedding.tolist(),
            "embedding_model": self.provider.model_name,
            "embedding_version": "v1",
            "embedding_dimension": self.provider.dimension,
            "source_text_hash": text_hash,
        }
    
    def compute_similarity_matrix(self, questions: List[Dict], answers: List[Dict]) -> np.ndarray:
        """Compute similarity matrix between questions and answers."""
        question_texts = [q.get("normalized_text", q.get("question_text", "")) for q in questions]
        answer_texts = [a.get("normalized_text", a.get("text", "")) for a in answers]
        
        q_embeddings = self.embed_batch(question_texts)
        a_embeddings = self.embed_batch(answer_texts)
        
        # Compute cosine similarity matrix
        q_matrix = np.vstack(q_embeddings)
        a_matrix = np.vstack(a_embeddings)
        
        # Normalize
        q_norm = np.linalg.norm(q_matrix, axis=1, keepdims=True)
        a_norm = np.linalg.norm(a_matrix, axis=1, keepdims=True)
        
        q_matrix = q_matrix / (q_norm + 1e-8)
        a_matrix = a_matrix / (a_norm + 1e-8)
        
        return q_matrix @ a_matrix.T


# Configuration-driven factory
def create_embedding_service(config: Optional[Dict[str, Any]] = None) -> EmbeddingService:
    """Create embedding service from configuration."""
    if config is None:
        config = {}
    
    embedding_config = EmbeddingConfig(
        provider=config.get("provider", "local"),
        model=config.get("model", "all-MiniLM-L6-v2"),
        dimension=config.get("dimension", 384),
        batch_size=config.get("batch_size", 32),
        cache_dir=config.get("cache_dir", "./embedding_cache"),
    )
    
    return EmbeddingService(embedding_config)


# Global instance (lazy initialization)
_embedding_service: Optional[EmbeddingService] = None


def get_embedding_service() -> EmbeddingService:
    """Get or create global embedding service instance."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = create_embedding_service()
    return _embedding_service


def embed_text(text: str) -> np.ndarray:
    """Convenience function to embed single text."""
    return get_embedding_service().embed_text(text)


def embed_batch(texts: List[str]) -> List[np.ndarray]:
    """Convenience function to embed batch of texts."""
    return get_embedding_service().embed_batch(texts)


def similarity(vec_a: np.ndarray, vec_b: np.ndarray) -> float:
    """Convenience function to compute similarity."""
    return get_embedding_service().similarity(vec_a, vec_b)