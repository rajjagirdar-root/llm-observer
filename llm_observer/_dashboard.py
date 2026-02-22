"""HTTP server for the LLM Observer dashboard."""

from __future__ import annotations

import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from typing import Any
from urllib.parse import urlparse

from ._dashboard_data import DataSource, get_data_source
from ._dashboard_html import DASHBOARD_HTML


class DashboardHandler(BaseHTTPRequestHandler):
    """Routes requests to the SPA or JSON API."""

    data_source: DataSource

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/":
            self._html(DASHBOARD_HTML)
        elif path == "/api/runs":
            self._json(self.data_source.load_all_runs())
        elif path.startswith("/api/runs/"):
            run_id = path.split("/api/runs/", 1)[1]
            data = self.data_source.load_run(run_id)
            if data:
                self._json(data)
            else:
                self._error(404, "Run not found")
        elif path == "/api/overview":
            self._json(self.data_source.aggregate_across_runs())
        else:
            self._error(404, "Not found")

    def _json(self, data: Any) -> None:
        body = json.dumps(data, default=str).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _html(self, content: str) -> None:
        body = content.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, code: int, message: str) -> None:
        body = json.dumps({"error": message}).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        # Quieter logging
        pass


def serve(
    host: str = "127.0.0.1",
    port: int = 8787,
    telemetry_dir: str = "data/telemetry",
    open_browser: bool = True,
    source: str = "auto",
    supabase_url: str = "",
    supabase_key: str = "",
) -> None:
    """Start the dashboard server."""
    ds = get_data_source(
        source,
        directory=telemetry_dir,
        url=supabase_url,
        key=supabase_key,
    )
    DashboardHandler.data_source = ds

    server = HTTPServer((host, port), DashboardHandler)
    url = f"http://{host}:{port}"
    print(f"LLM Observer Dashboard: {url}")
    print(f"Data source: {type(ds).__name__}")
    print("Press Ctrl+C to stop\n")

    if open_browser:
        import webbrowser
        webbrowser.open(url)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
        server.server_close()
