import os
import sys
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.context_extractor import ContextExtractor

def test_context_extractor_violation():
    extractor = ContextExtractor(window_size=2)
    sample_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_violation.c')
    
    assert os.path.exists(sample_file)
    
    # Extract context around line 5 (printf statement)
    result = extractor.extract_context(sample_file, line_num=5, rule_name="Rule 15.6")
    
    assert result is not None
    assert "prompt" in result
    assert "target_line_code" in result
    
    # Verify target line content
    assert "printf" in result['target_line_code']
    
    # Verify prompt structure
    assert "[CLS] Rule: Rule 15.6" in result['prompt']
    assert "[SEP]" in result['prompt']
    
    # Verify boundaries (line 5 with window 2 should capture from line 3 to 6)
    assert result['start_line'] == 3
    assert result['end_line'] == 6
