"""Example RAG skill — simple keyword-based document search."""

from __future__ import annotations

import json
import os
from pathlib import Path

# Default documents directory (can be overridden via DOCS_DIR env var)
DOCS_DIR = Path(os.environ.get("DOCS_DIR", "./docs"))


def search_documents(query: str, max_results: int = 5) -> str:
    """Search local documents by keyword matching.

    Args:
        query: Search keywords.
        max_results: Maximum results to return.

    Returns:
        JSON array of matching documents with name and preview.
    """
    if not DOCS_DIR.exists():
        return json.dumps({"error": f"Documents directory not found: {DOCS_DIR}"})

    keywords = query.lower().split()
    results = []

    for file_path in DOCS_DIR.rglob("*"):
        if not file_path.is_file():
            continue
        if file_path.suffix not in (".txt", ".md", ".rst", ".json", ".yaml", ".yml"):
            continue

        try:
            content = file_path.read_text(errors="replace").lower()
            score = sum(1 for kw in keywords if kw in content)
            if score > 0:
                results.append((score, file_path))
        except Exception:
            continue

    results.sort(key=lambda x: x[0], reverse=True)

    output = []
    for score, fp in results[:max_results]:
        preview = fp.read_text(errors="replace")[:300]
        output.append({
            "name": fp.name,
            "path": str(fp.relative_to(DOCS_DIR)),
            "relevance_score": score,
            "preview": preview,
        })

    return json.dumps(output, ensure_ascii=False)


def get_document(path: str) -> str:
    """Read a document by its relative path.

    Args:
        path: Relative path within the documents directory.

    Returns:
        The full text content of the document.
    """
    full_path = DOCS_DIR / path
    # Prevent path traversal
    try:
        full_path.resolve().relative_to(DOCS_DIR.resolve())
    except ValueError:
        return json.dumps({"error": "Path traversal not allowed"})

    if not full_path.exists():
        return json.dumps({"error": f"Document not found: {path}"})

    return full_path.read_text(errors="replace")
