import os
import sys
import json
import urllib.parse

# Add root path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.inference_pipeline import E2EInferencePipeline

class MISRALanguageServer:
    def __init__(self):
        """
        Lightweight standard I/O (Stdio) based Language Server Protocol (LSP) Server.
        Listens to JSON-RPC requests from VSCode and responds with real-time GNN diagnostics.
        """
        self.pipeline = None
        # Initialize pipeline lazily to prevent start-up timeouts in IDEs
        try:
            self.pipeline = E2EInferencePipeline()
        except Exception as e:
            self.log(f"Error initializing Inference Pipeline: {e}")

    def log(self, message):
        """Send debug logs to VSCode client console."""
        log_msg = {
            "jsonrpc": "2.0",
            "method": "window/logMessage",
            "params": {
                "type": 3,  # Info level
                "message": f"[MISRA-LSP] {message}"
            }
        }
        self.send_payload(log_msg)

    def read_payload(self):
        """Reads and parses Content-Length based JSON-RPC headers from stdin."""
        content_length = 0
        while True:
            line = sys.stdin.readline()
            if not line:
                return None
            line = line.strip()
            if line.startswith("Content-Length:"):
                content_length = int(line.split(":")[1].strip())
            elif line == "":
                # End of header block, body follows
                break
        
        if content_length > 0:
            body = sys.stdin.read(content_length)
            return json.loads(body)
        return None

    def send_payload(self, payload):
        """Writes JSON-RPC response with headers to stdout."""
        body = json.dumps(payload)
        sys.stdout.write(f"Content-Length: {len(body.encode('utf-8'))}\r\n\r\n{body}")
        sys.stdout.flush()

    def handle_initialize(self, request_id):
        """Responds to initialization capabilities request."""
        response = {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "capabilities": {
                    "textDocumentSync": 1,  # Full sync on save/open
                    "codeActionProvider": True  # Quick Fix bulb support
                }
            }
        }
        self.send_payload(response)
        self.log("Language Server initialized successfully!")

    def handle_did_save(self, params):
        """Triggers E2E GNN diagnostics pipeline when a C/C++ file is saved."""
        uri = params['textDocument']['uri']
        # Convert file URI to local filesystem absolute path
        parsed_url = urllib.parse.urlparse(uri)
        file_path = os.path.abspath(urllib.parse.unquote(parsed_url.path))
        
        # Windows URI path parsing fallback (strip leading slash)
        if os.name == 'nt' and file_path.startswith('\\'):
            file_path = file_path[1:]

        self.log(f"Triggering diagnostic scan for: {file_path}")
        
        if not self.pipeline:
            self.log("Pipeline not loaded yet.")
            return

        violations = self.pipeline.run_pipeline(file_path)
        self.log(f"Scan complete. Violations found: {len(violations)}")
        
        # Format diagnostics for VSCode 에디터 물결선
        diagnostics_list = []
        for item in violations:
            line_idx = item['line'] - 1  # LSP is 0-indexed for lines
            diagnostics_list.append({
                "range": {
                    "start": {"line": line_idx, "character": 0},
                    "end": {"line": line_idx, "character": 100}
                },
                "severity": 2,  # Warning level
                "code": item['rule'],
                "source": "MISRA-AI",
                "message": f"[{item['rule']}] 위반이 감지되었습니다. ({item['node_type']})\nAI 제안 코드:\n{item['remediation']}"
            })
            
        notification = {
            "jsonrpc": "2.0",
            "method": "textDocument/publishDiagnostics",
            "params": {
                "uri": uri,
                "diagnostics": diagnostics_list
            }
        }
        self.send_payload(notification)

    def start(self):
        """Main event loop listening to stdin JSON-RPC streams."""
        while True:
            payload = self.read_payload()
            if payload is None:
                break
                
            method = payload.get("method")
            request_id = payload.get("id")
            
            if method == "initialize":
                self.handle_initialize(request_id)
            elif method == "textDocument/didSave" or method == "textDocument/didOpen":
                self.handle_did_save(payload.get("params"))
            elif request_id is not None:
                # Fallback response for unhandled requests to prevent client hangs
                self.send_payload({
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "result": None
                })

if __name__ == "__main__":
    server = MISRALanguageServer()
    server.start()
