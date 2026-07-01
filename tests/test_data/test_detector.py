import os
import sys
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.parser import CCodeParser
from src.data.rules_detector import MISRADetector

def test_rule_15_6_violation():
    parser = CCodeParser()
    detector = MISRADetector()
    
    violation_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_violation.c')
    graph = parser.parse_file_to_graph(violation_file)
    assert graph is not None
    
    violations = detector.detect_rule_15_6(graph)
    assert len(violations) > 0
    assert violations[0]['rule'] == 'Rule 15.6'
    # The printf statement is on line 5
    assert violations[0]['line'] == 5

def test_rule_15_6_correct():
    parser = CCodeParser()
    detector = MISRADetector()
    
    correct_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_correct.c')
    graph = parser.parse_file_to_graph(correct_file)
    assert graph is not None
    
    violations = detector.detect_rule_15_6(graph)
    assert len(violations) == 0
