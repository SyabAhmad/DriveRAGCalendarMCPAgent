from __future__ import annotations
from typing import List, Optional
import os
import openai

from dotenv import load_dotenv
load_dotenv()

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
if OPENAI_API_KEY:
    openai.api_key = OPENAI_API_KEY


def embed_text(text: str) -> List[float]:
    """Return embedding vector using OpenAI text-embedding-3-small (or fallback).
    Requires OPENAI_API_KEY.
    """
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not set")
    resp = openai.Embedding.create(model="text-embedding-3-small", input=text)
    return resp["data"][0]["embedding"]


class SimpleVectorStore:
    """A tiny in-memory vector store (brute-force). Not for production."""

    def __init__(self):
        self.docs = []  # list of (id, text, embedding)

    def add(self, doc_id: str, text: str):
        emb = embed_text(text)
        self.docs.append((doc_id, text, emb))

    def query(self, query_text: str, k: int = 3):
        qemb = embed_text(query_text)
        # cosine similarity
        def cos(a, b):
            import math
            dot = sum(x * y for x, y in zip(a, b))
            na = math.sqrt(sum(x * x for x in a))
            nb = math.sqrt(sum(y * y for y in b))
            return dot / (na * nb + 1e-9)
        scored = [(cos(qemb, emb), doc_id, text) for (doc_id, text, emb) in self.docs]
        scored.sort(reverse=True)
        return scored[:k]


def answer_query_with_context(query: str, contexts: List[str], max_tokens: int = 300) -> str:
    """Call OpenAI chat completion with provided contexts (simple prompt composition)."""
    if not OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY is not set")
    prompt = "You are an assistant. Use the following context sections to answer the question. If the answer cannot be found, say you don't know.\n\n"
    for i, c in enumerate(contexts, 1):
        prompt += f"Context {i}:\n{c}\n\n"
    prompt += f"Question: {query}\nAnswer:"
    resp = openai.ChatCompletion.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}], max_tokens=max_tokens)
    return resp["choices"][0]["message"]["content"].strip()
