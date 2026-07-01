import os
import sys
import pytest

# Add src to python path to import parser module
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.parser import CCodeParser

def test_parser_initialization():
    parser = CCodeParser()
    assert parser is not None
    assert parser.parser is not None

def test_parse_violation_file():
    parser = CCodeParser()
    sample_path = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_violation.c')
    
    # Check that file exists
    assert os.path.exists(sample_path)
    
    # Parse file to networkx graph
    graph = parser.parse_file_to_graph(sample_path)
    assert graph is not None
    assert graph.number_of_nodes() > 0
    assert graph.number_of_edges() > 0
    
    # Verify presence of 'if_statement' node type in AST
    node_types = [data['type'] for _, data in graph.nodes(data=True)]
    assert 'if_statement' in node_types

def test_parse_correct_file():
    parser = CCodeParser()
    sample_path = os.path.join(os.path.dirname(__file__), '../sample_codes/rule_15_6_correct.c')
    
    assert os.path.exists(sample_path)
    graph = parser.parse_file_to_graph(sample_path)
    assert graph is not None
    
    # Verify presence of 'compound_statement' which contains braces `{}`
    node_types = [data['type'] for _, data in graph.nodes(data=True)]
    assert 'compound_statement' in node_types
