from __future__ import annotations
import os
from typing import List, Dict

from dotenv import load_dotenv
load_dotenv()

from .drive_connector import authenticate_drive, list_drive_files, download_file_text


STORAGE_PATH = os.path.join(os.path.dirname(__file__), "..", "data")


def ingest_drive_documents(limit: int = 50) -> List[Dict]:
    """Authenticate, list Drive files, download text content and return a list of documents.

    Each document is {"id", "name", "text"}.
    """
    creds = authenticate_drive()
    items = list_drive_files(creds, page_size=limit)
    docs = []
    for item in items:
        try:
            text = download_file_text(creds, item["id"], item.get("mimeType"))
        except Exception:
            text = ""
        docs.append({"id": item["id"], "name": item.get("name"), "text": text})
    return docs


if __name__ == "__main__":
    docs = ingest_drive_documents(limit=10)
    print(f"Downloaded {len(docs)} documents")
