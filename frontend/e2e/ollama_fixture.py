"""Deterministic Ollama chat responses for the disposable FastAPI test stack."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class ChatHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/api/chat":
            self.send_error(404)
            return

        length = int(self.headers["Content-Length"])
        request = json.loads(self.rfile.read(length))
        system_prompt = request["messages"][0]["content"]
        if "classification agent" in system_prompt:
            content = json.dumps({
                "category": "Software Failure",
                "confidence": 0.91,
                "reasoning": "Printer fault reported.",
            })
        elif "priority assessment agent" in system_prompt:
            content = json.dumps({
                "priority": "Medium",
                "confidence": 0.88,
                "reasoning": "A single device is affected.",
            })
        else:
            content = "Review the printer issue with the hospital service desk."

        body = json.dumps({"message": {"role": "assistant", "content": content}, "done_reason": "stop"}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", 11434), ChatHandler).serve_forever()
