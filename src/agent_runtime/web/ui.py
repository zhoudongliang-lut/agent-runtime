"""Static file SPA serving for the Web UI."""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

STATIC_DIR = Path(__file__).parent / "static"


def mount_spa(app: FastAPI) -> None:
    """Mount the SPA static files and fallback to index.html."""
    if not STATIC_DIR.exists():
        STATIC_DIR.mkdir(parents=True, exist_ok=True)

    index_html = STATIC_DIR / "index.html"
    if not index_html.exists():
        # Write a placeholder page
        index_html.write_text(_PLACEHOLDER_HTML)

    assets_dir = STATIC_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=assets_dir), name="static-assets")

    @app.get("/")
    async def serve_index():
        return FileResponse(STATIC_DIR / "index.html")

    @app.get("/{path:path}")
    async def serve_spa(path: str):
        """Fallback: serve index.html for SPA client-side routing."""
        file_path = STATIC_DIR / path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(STATIC_DIR / "index.html")


_PLACEHOLDER_HTML = """\
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Agent Runtime</title>
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
         background: #0f172a; color: #e2e8f0; display: flex;
         align-items: center; justify-content: center; min-height: 100vh; }
  .container { text-align: center; max-width: 600px; padding: 2rem; }
  h1 { font-size: 2rem; margin-bottom: 0.5rem; color: #38bdf8; }
  p { color: #94a3b8; margin-bottom: 1rem; }
  .status { background: #1e293b; border-radius: 8px; padding: 1.5rem;
            margin-top: 1.5rem; }
  .status h3 { color: #22c55e; margin-bottom: 0.5rem; }
  code { background: #334155; padding: 0.2em 0.5em; border-radius: 4px;
         font-size: 0.9em; }
  a { color: #38bdf8; text-decoration: none; }
</style>
</head>
<body>
<div class="container">
  <h1>Agent Runtime</h1>
  <p>Lightweight Agent Platform</p>
  <div class="status">
    <h3>Server Running</h3>
    <p>API is available at <code>/api/health</code></p>
    <p>Full Web UI will be built from <code>web-ui/</code></p>
    <p style="margin-top:1rem;font-size:0.85em">
      <a href="/api/health">/api/health</a> &middot;
      <a href="/api/skills">/api/skills</a>
    </p>
  </div>
</div>
</body>
</html>
"""
