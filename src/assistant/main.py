from __future__ import annotations
import argparse
import os
from pprint import pprint

from dotenv import load_dotenv
load_dotenv()

from . import ingest as ingest_mod
from . import rag as rag_mod
from . import extract as extract_mod
from .drive_connector import authenticate_drive
from .calendar import authenticate_calendar, create_calendar_event
from .agent import build_default_agent


def cmd_ingest(args):
    agent = build_default_agent(ingest_limit=args.limit)
    state = agent.run_flow(["ingest"])
    docs = state.get("documents", [])
    print(f"Ingested {len(docs)} documents (agent flow)")


def cmd_query(args):
    # Agent-driven RAG query flow: ingest -> index -> query
    agent = build_default_agent(ingest_limit=20)
    inputs = {"query": args.query}
    state = agent.run_flow(["ingest", "rag_index", "rag_query"], inputs=inputs)
    answer = state.get("answer", "")
    print("Answer:\n")
    print(answer)


def cmd_extract_and_schedule(args):
    # Agent flow: ingest -> extract -> (interactive create)
    agent = build_default_agent(ingest_limit=30)
    inputs = {"query": args.query} if args.query else {}
    state = agent.run_flow(["ingest", "extract"], inputs=inputs)
    candidates = state.get("candidates", [])
    if not candidates:
        print("No candidate appointments found.")
        return
    print("Found candidates:")
    for i, c in enumerate(candidates, 1):
        print(f"[{i}] {c['title']} -> {c['start_iso']} to {c.get('end_iso')}")
    choice = input("Enter number to create event (or 0 to cancel): ")
    try:
        idx = int(choice)
    except ValueError:
        print("Canceled")
        return
    if idx <= 0 or idx > len(candidates):
        print("Canceled")
        return
    ev = candidates[idx - 1]
    # run calendar create node via agent to keep flow consistent
    state = agent.run_flow(["create_event"], inputs={"candidate": ev})
    created = state.get("created")
    print("Created event:")
    pprint(created)


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd")
    pi = sub.add_parser("ingest")
    pi.add_argument("--limit", type=int, default=50)
    pq = sub.add_parser("query")
    pq.add_argument("query", type=str)
    pe = sub.add_parser("extract_and_schedule")
    pe.add_argument("query", type=str, nargs="?", help="Optional query to limit extraction")
    args = p.parse_args()
    if args.cmd == "ingest":
        cmd_ingest(args)
    elif args.cmd == "query":
        cmd_query(args)
    elif args.cmd == "extract_and_schedule":
        cmd_extract_and_schedule(args)
    else:
        p.print_help()


if __name__ == "__main__":
    main()
