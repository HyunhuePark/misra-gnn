import os
import sys
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.inference_pipeline import E2EInferencePipeline

def test_inference_pipeline_e2e():
    # 1. Initialize the E2E Pipeline
    pipeline = E2EInferencePipeline()
    assert pipeline is not None
    
    # 2. Run inference on sample violation file
    sample_c_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_violation.c')
    assert os.path.exists(sample_c_file)
    
    violations = pipeline.run_pipeline(sample_c_file)
    
    # 3. Assert correct output format
    assert isinstance(violations, list)
    
    # If GNN flags nodes, verify keys
    if len(violations) > 0:
        diag = violations[0]
        assert 'line' in diag
        assert 'rule' in diag
        assert 'prompt' in diag
        assert 'remediation' in diag
        assert diag['line'] > 0
        assert len(diag['prompt']) > 0
