from typing import Protocol

from fastembed import TextEmbedding


class Embedder(Protocol):
    def embed_passage(self, text: str) -> list[float]: ...

    def embed_query(self, text: str) -> list[float]: ...


class FastEmbedEmbedder:
    def __init__(self, model_name: str) -> None:
        self._model = TextEmbedding(model_name)

    def embed_passage(self, text: str) -> list[float]:
        vector: list[float] = next(iter(self._model.passage_embed([text]))).tolist()
        return vector

    def embed_query(self, text: str) -> list[float]:
        vector: list[float] = next(iter(self._model.query_embed(text))).tolist()
        return vector
