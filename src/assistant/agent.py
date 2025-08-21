from __future__ import annotations
from typing import Any, Dict, List, Optional
import os

from . import ingest as ingest_mod
from . import rag as rag_mod
from . import extract as extract_mod
from . import calendar as calendar_mod
from .mcp import DriveMCPClient, CalendarMCPClient


class Node:
    """Minimal node abstraction (LangGraph-like) for sequencing steps.

    Each node implements a run(inputs) -> outputs method.
    """

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        raise NotImplementedError()


class DriveIngestNode(Node):
    def __init__(self, limit: int = 50):
        self.limit = limit
        # type: Optional[DriveMCPClient]
        self.client = None

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        # use MCP client to list and download files for a more structured contract
        if not self.client:
            self.client = DriveMCPClient()
        files = self.client.list_files(limit=self.limit)
        docs = []
        for item in files:
            try:
                text = self.client.download_text(item["id"], item.get("mimeType"))
            except Exception:
                text = ""
            docs.append({"id": item["id"], "name": item.get("name"), "text": text})
        return {"documents": docs}


class RAGIndexNode(Node):
    def __init__(self):
        self.store = rag_mod.SimpleVectorStore()

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        docs = inputs.get("documents", [])
        for d in docs:
            if d.get("text"):
                self.store.add(d.get("id"), d.get("text"))
        return {"rag_store": self.store}


class RAGQueryNode(Node):
    def __init__(self, k: int = 3):
        self.k = k

    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        store: rag_mod.SimpleVectorStore = inputs.get("rag_store")
        query = inputs.get("query", "")
        if not store or not query:
            return {"answer": ""}
        results = store.query(query, k=self.k)
        contexts = [r[2] for r in results]
        answer = rag_mod.answer_query_with_context(query, contexts)
        return {"answer": answer, "contexts": contexts}


class ExtractAppointmentsNode(Node):
    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        docs: List[Dict] = inputs.get("documents", [])
        limit_text = inputs.get("query")
        all_text = "\n\n".join(d.get("text", "") for d in docs)
        if limit_text:
            # allow runtime query to filter text (very simple contains filter)
            filtered = []
            for line in all_text.splitlines():
                if limit_text.lower() in line.lower():
                    filtered.append(line)
            all_text = "\n\n".join(filtered) if filtered else all_text
        candidates = extract_mod.extract_appointments_from_text(all_text)
        return {"candidates": candidates}


class CalendarCreateNode(Node):
    def run(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        candidate = inputs.get("candidate")
        if not candidate:
            return {"created": None}
        client = CalendarMCPClient()
        event = {
            "summary": candidate.get("title"),
            "description": candidate.get("description"),
            "start": {"dateTime": candidate.get("start_iso"), "timeZone": os.environ.get("TZ", "UTC")},
            "end": {"dateTime": candidate.get("end_iso") or candidate.get("start_iso"), "timeZone": os.environ.get("TZ", "UTC")},
        }
        created = client.create_event(event)
        return {"created": created}


class Agent:
    """Simple agent that wires nodes into flows and executes them sequentially.

    This is intentionally lightweight and models the idea of LangGraph-style
    nodes and a flow orchestrator for the MVP.
    """

    def __init__(self):
        self.nodes: Dict[str, Node] = {}

    def register(self, name: str, node: Node) -> None:
        self.nodes[name] = node

    def run_flow(self, flow: List[str], inputs: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        inputs = inputs or {}
        state: Dict[str, Any] = dict(inputs)
        for name in flow:
            node = self.nodes.get(name)
            if not node:
                raise RuntimeError(f"Unknown node: {name}")
            out = node.run(state)
            # merge outputs into state (simple contract)
            state.update(out)
        return state


def build_default_agent(ingest_limit: int = 50) -> Agent:
    ag = Agent()
    ag.register("ingest", DriveIngestNode(limit=ingest_limit))
    ag.register("rag_index", RAGIndexNode())
    ag.register("rag_query", RAGQueryNode())
    ag.register("extract", ExtractAppointmentsNode())
    ag.register("create_event", CalendarCreateNode())
    return ag
