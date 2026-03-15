# Document RAG Skill

You have access to local document search tools:

- `search_documents(query, max_results=5)` — Search documents by keyword. Returns matching documents with previews.
- `get_document(path)` — Read the full content of a document by its relative path.

Use these when the user asks questions that might be answered by local documentation.
