import os
from typing import List
from langchain_core.embeddings import Embeddings
from google import genai
from google.genai import types

GEMINI_API_KEY = ""


class GeminiEmbeddings(Embeddings):
    """LangChain-compatible embeddings powered by google.genai."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "gemini-embedding-2",
    ):
        self.api_key = api_key or GEMINI_API_KEY
        if not self.api_key:
            raise ValueError("Missing Gemini API key")
        self.model = model
        self.client = genai.Client(api_key=self.api_key)

    @staticmethod
    def _extract_vector(embedding_item) -> List[float]:
        if embedding_item is None:
            return []

        if isinstance(embedding_item, dict):
            if "values" in embedding_item:
                return embedding_item["values"]
            if "vector" in embedding_item:
                return embedding_item["vector"]
            if "embedding" in embedding_item:
                return embedding_item["embedding"]

        for attr in ("values", "vector", "embedding"):
            value = getattr(embedding_item, attr, None)
            if value is not None:
                return value

        raise ValueError("Unexpected embedding response format from google.genai")

    @staticmethod
    def _is_numeric_list(value) -> bool:
        return isinstance(value, list) and (not value or isinstance(value[0], (int, float)))

    def _normalize_embeddings(self, embeddings, expected_count: int) -> List[List[float]]:
        vectors = [self._extract_vector(item) for item in embeddings]

        if len(vectors) == expected_count:
            return vectors

        if len(vectors) == 1 and isinstance(vectors[0], list) and vectors[0]:
            first_item = vectors[0][0]
            if isinstance(first_item, list):
                nested_vectors = vectors[0]
                if len(nested_vectors) == expected_count and self._is_numeric_list(nested_vectors[0]):
                    return nested_vectors

        raise ValueError(
            f"documents and embeddings expected to be equal length but len(documents)={expected_count} and len(embeddings)={len(vectors)}"
        )

    def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            return []

        contents = [
            types.Content(parts=[types.Part.from_text(text=text)])
            for text in texts
        ]

        response = self.client.models.embed_content(
            model=self.model,
            contents=contents,
        )

        embeddings = getattr(response, "embeddings", None)
        if embeddings is None:
            raise ValueError("No embeddings returned by google.genai")

        return self._normalize_embeddings(embeddings, expected_count=len(texts))

    def embed_query(self, text: str) -> List[float]:
        vectors = self.embed_documents([text])
        return vectors[0] if vectors else []
