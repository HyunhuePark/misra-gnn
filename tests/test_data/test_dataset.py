import os
import sys
import torch
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.dataset import PyGDatasetGenerator

def test_dataset_generation_violation():
    generator = PyGDatasetGenerator()
    violation_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_violation.c')
    
    graph = generator.parser.parse_file_to_graph(violation_file)
    assert graph is not None
    
    violations = generator.detector.run_all_rules(graph)
    assert len(violations) > 0
    
    pyg_data = generator.networkx_to_pyg(graph, violations)
    assert pyg_data is not None
    assert pyg_data.x is not None
    assert pyg_data.edge_index is not None
    assert pyg_data.y is not None
    
    # Label 1 (Rule 15.6 violation) should be present in node labels
    assert 1 in pyg_data.y.tolist()

def test_dataset_generation_correct():
    generator = PyGDatasetGenerator()
    correct_file = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_correct.c')
    
    graph = generator.parser.parse_file_to_graph(correct_file)
    assert graph is not None
    
    violations = generator.detector.run_all_rules(graph)
    pyg_data = generator.networkx_to_pyg(graph, violations)
    assert pyg_data is not None
    
    # Label 1 (Rule 15.6 violation) should NOT be present in node labels
    assert 1 not in pyg_data.y.tolist()
