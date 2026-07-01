import os
import sys
import pytest

# Add src to system path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.parser import CCodeParser
from src.data.rules_detector import MISRADetector
from src.models.inference_pipeline import E2EInferencePipeline

@pytest.fixture
def cpp_sample_file():
    # Temporary C++ source file path
    cpp_path = 'tests/sample_codes/test_cpp_rules.cpp'
    os.makedirs(os.path.dirname(cpp_path), exist_ok=True)
    
    # Write a C++ source code containing Rule 15.6 and Rule 5-2-4 violations
    cpp_code = """
#include <iostream>

#define MULTIPLY(x, y) x * y // Rule 20.7 violation

int compute(int a) {
    if (a > 0) {
        return a;
    }
    return 0; // Rule 15.5 violation: multiple exit returns
}

void process(double value) {
    // 1. Rule 5-2-4 violation: C-style cast
    int integer_val = (int)value;
    
    // 2. Rule 15.6 violation: Missing braces
    if (integer_val > 10)
        std::cout << "Value is large" << std::endl;
        
    // 3. Rule 2.2 violation: dead code (unused expression statement)
    int x;
    x;
    
    // 4. Rule 17.7 violation: ignored return value
    compute(5);
    
    // 5. Rule 21.8 violation: banned exit function call
    exit(1);
    
    // 6. Rule 12.1 violation: precedence parentheses omitted
    int result = 2 + 3 * 4;
}
"""
    with open(cpp_path, 'w', encoding='utf-8') as f:
        f.write(cpp_code.strip())
        
    yield cpp_path
    
    # Cleanup after test
    if os.path.exists(cpp_path):
        os.remove(cpp_path)

def test_cpp_parser_and_detector(cpp_sample_file):
    # 1. Parse C++ file to Graph
    parser = CCodeParser()
    graph = parser.parse_file_to_graph(cpp_sample_file)
    
    assert graph is not None
    assert graph.number_of_nodes() > 0
    
    # Verify G++ specific node types exist
    node_types = [data.get('type') for _, data in graph.nodes(data=True)]
    assert 'cast_expression' in node_types
    
    # 2. Run MISRA C++ detector passes
    detector = MISRADetector()
    violations = detector.run_all_rules(graph)
    
    # Verify Rule 5-2-4 (C-style cast) is caught
    cast_violations = [v for v in violations if v['rule'] == 'Rule 5-2-4']
    assert len(cast_violations) > 0
    assert "C-style cast used" in cast_violations[0]['text']
    
    # Verify Rule 15.6 (Missing braces) is caught
    brace_violations = [v for v in violations if v['rule'] == 'Rule 15.6']
    assert len(brace_violations) > 0
    
    # Verify New Rules are caught
    rules_caught = {v['rule'] for v in violations}
    assert 'Rule 20.7' in rules_caught
    assert 'Rule 15.5' in rules_caught
    assert 'Rule 2.2' in rules_caught
    assert 'Rule 17.7' in rules_caught
    assert 'Rule 21.8' in rules_caught
    assert 'Rule 12.1' in rules_caught

def test_cpp_inference_pipeline(cpp_sample_file):
    # Setup E2E Inference Pipeline
    pipeline = E2EInferencePipeline()
    violations = pipeline.run_pipeline(cpp_sample_file)
    
    assert len(violations) >= 8
    
    # Assert C++ explicit cast suggestions are populated
    cast_remediation = [v for v in violations if v['rule'] == 'Rule 5-2-4']
    assert len(cast_remediation) > 0
    assert "static_cast" in cast_remediation[0]['remediation']
