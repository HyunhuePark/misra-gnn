import os
import sys
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.parser import CCodeParser
from src.data.rules_detector import MISRADetector
from src.data.mutator import CCodeMutator

def test_mutator_generation_and_detection():
    mutator = CCodeMutator()
    parser = CCodeParser()
    detector = MISRADetector()
    
    correct_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_correct.c')
    assert os.path.exists(correct_file)
    
    # 1. Generate mutants from compliant code
    mutants = mutator.generate_rule_15_6_mutants(correct_file)
    assert len(mutants) > 0
    
    # 2. Verify that the generated mutant is indeed flagged as a violation
    mutant_code = mutants[0]
    
    # Parse the mutated code string
    tree = parser.parse_code(mutant_code.encode('utf-8'))
    graph, _ = parser.ast_to_networkx(tree.root_node)
    assert graph is not None
    
    # Run detector
    violations = detector.detect_rule_15_6(graph)
    assert len(violations) > 0
    assert violations[0]['rule'] == 'Rule 15.6'
