from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .analysis.report import build_report, report_to_json
from .parsers import requirements_from_payload, sources_from_payload


class RequestHandler(BaseHTTPRequestHandler):
    server_version = "ReqVerifyHTTP/0.1"

    def do_GET(self) -> None:
        if self.path == "/health":
            self._send_json({"status": "ok"})
            return
        self.send_error(404, "Not found")

    def do_POST(self) -> None:
        if self.path != "/analyze":
            self.send_error(404, "Not found")
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            requirements = requirements_from_payload(payload.get("requirements", []), source="http")
            sources = sources_from_payload(payload.get("sources", []))
            report = build_report(
                requirements,
                sources,
                policy_pack=payload.get("policy_pack", "canada_bank"),
                fail_under=int(payload.get("fail_under", 0)),
                previous_report=payload.get("previous_report"),
            )
            self._send_json(report)
        except Exception as exc:  # pragma: no cover - exercised manually
            self._send_json({"error": str(exc)}, status=400)

    def log_message(self, format: str, *args: object) -> None:
        return

    def _send_json(self, payload: dict[str, object], status: int = 200) -> None:
        body = report_to_json(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def serve(host: str, port: int) -> None:
    httpd = ThreadingHTTPServer((host, port), RequestHandler)
    print(f"reqverify listening on http://{host}:{port}")
    httpd.serve_forever()
