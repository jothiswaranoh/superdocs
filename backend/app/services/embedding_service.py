"""
EmbeddingService — Phase 3

Isolated service for generating text embeddings.
All embedding-provider logic lives here. To swap providers, only this
file needs changing; no endpoint or document-processor code changes.

Current provider: OpenAI (text-embedding-3-small by default).
Configurable via:
    EMBEDDING_MODEL     (default: text-embedding-3-small)
    EMBEDDING_DIMENSION (default: 1536)
"""
from typing import List, Optional
from loguru import logger
from openai import OpenAI, APIError, RateLimitError, APIConnectionError

from app.core.config import settings


class EmbeddingService:
    """Generates vector embeddings from text using the configured provider."""

    def __init__(self) -> None:
        self.model = settings.EMBEDDING_MODEL
        self.dimension = settings.EMBEDDING_DIMENSION
        self._client: Optional[OpenAI] = None
        logger.info(
            f"EmbeddingService initialized — model={self.model}, dim={self.dimension}"
        )

    def _get_client(self) -> OpenAI:
        """Lazy-initialise the OpenAI client so tests can patch it easily."""
        if self._client is None:
            if not settings.OPENAI_API_KEY:
                raise RuntimeError(
                    "OPENAI_API_KEY is not set. "
                    "Configure it in .env or as an environment variable."
                )
            self._client = OpenAI(api_key=settings.OPENAI_API_KEY)
        return self._client

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate a single embedding vector for the given text.

        Args:
            text: The input string to embed.

        Returns:
            A list of floats (length == EMBEDDING_DIMENSION).

        Raises:
            RuntimeError: If the API call fails after retries.
        """
        if not text or not text.strip():
            raise ValueError("Cannot generate an embedding for empty text.")

        try:
            client = self._get_client()
            # Truncate text to avoid token limits (OpenAI max ~8191 tokens for small model)
            truncated = text[:8000]
            response = client.embeddings.create(
                model=self.model,
                input=truncated,
                dimensions=self.dimension,
            )
            return response.data[0].embedding

        except RateLimitError as e:
            logger.error(f"OpenAI rate limit hit while generating embedding: {e}")
            raise RuntimeError(f"Embedding rate limit: {e}") from e
        except APIConnectionError as e:
            logger.error(f"OpenAI connection error while generating embedding: {e}")
            raise RuntimeError(f"Embedding connection error: {e}") from e
        except APIError as e:
            logger.error(f"OpenAI API error while generating embedding: {e}")
            raise RuntimeError(f"Embedding API error: {e}") from e

    def generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for a batch of texts.

        Sends all texts in a single API call (OpenAI supports batching).
        Falls back to one-by-one on failure.

        Args:
            texts: List of input strings to embed.

        Returns:
            List of embedding vectors in the same order as input.
        """
        if not texts:
            return []

        # Filter empty strings and record their positions
        indexed = [(i, t.strip()) for i, t in enumerate(texts) if t and t.strip()]
        if not indexed:
            return [[] for _ in texts]

        indices, clean_texts = zip(*indexed)
        # Truncate each text
        truncated = [t[:8000] for t in clean_texts]

        try:
            client = self._get_client()
            response = client.embeddings.create(
                model=self.model,
                input=list(truncated),
                dimensions=self.dimension,
            )
            # Re-map back to original positions
            result: List[List[float]] = [[] for _ in texts]
            for api_idx, original_idx in enumerate(indices):
                result[original_idx] = response.data[api_idx].embedding
            return result

        except Exception as e:
            logger.warning(
                f"Batch embedding failed ({e}), falling back to one-by-one."
            )
            results = []
            for text in texts:
                if text and text.strip():
                    results.append(self.generate_embedding(text))
                else:
                    results.append([])
            return results


# Singleton instance
embedding_service = EmbeddingService()
