import os
import sys
import json
import io
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.export_onnx import export_gnn_to_onnx
from src.models.lsp_server import MISRALanguageServer

def test_onnx_model_export():
    # 1. Define temporary output ONNX path
    onnx_path = os.path.join(os.path.dirname(__file__), '../../data/processed/test_misra_gnn.onnx')
    if os.path.exists(onnx_path):
        os.remove(onnx_path)
        
    # 2. Run GNN ONNX export tracing
    export_gnn_to_onnx(onnx_output_path=onnx_path)
    
    # 3. Assert file generation and cleanup
    assert os.path.exists(onnx_path)
    assert os.path.getsize(onnx_path) > 0
    os.remove(onnx_path)

def test_lsp_server_rpc_initialize():
    # 1. Instantiate the LSP Server
    server = MISRALanguageServer()
    assert server is not None
    
    # 2. Setup mock JSON-RPC initialization request
    req = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {}
    }
    
    req_body = json.dumps(req)
    req_stream = f"Content-Length: {len(req_body.encode('utf-8'))}\r\n\r\n{req_body}"
    
    # Redirect streams
    mock_stdin = io.StringIO(req_stream)
    mock_stdout = io.StringIO()
    
    old_stdin = sys.stdin
    old_stdout = sys.stdout
    try:
        sys.stdin = mock_stdin
        sys.stdout = mock_stdout
        
        # 3. Test stdio read payload logic
        payload = server.read_payload()
        assert payload == req
        
        # 4. Test initialize response capabilities
        server.handle_initialize(payload['id'])
        
        mock_stdout.seek(0)
        output_raw = mock_stdout.read()
        
        assert "Content-Length:" in output_raw
        assert "capabilities" in output_raw
        assert "codeActionProvider" in output_raw
        
    finally:
        sys.stdin = old_stdin
        sys.stdout = old_stdout
