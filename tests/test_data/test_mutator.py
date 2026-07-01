import os
import sys
import pytest

# Add src to system path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.parser import CCodeParser
from src.data.rules_detector import MISRADetector
from src.data.mutator import CCodeMutator

@pytest.fixture
def compliant_cpp_file():
    # Write a perfectly compliant C++ source file that contains candidates for all 10 rules
    file_path = 'tests/test_data/temp_compliant.cpp'
    os.makedirs(os.path.dirname(file_path), exist_ok=True)
    
    cpp_code = """
#include <iostream>

#define ADD(x, y) ((x) + (y)) // Rule 20.7: Compliant (arguments parenthesized)

int helper(int a) {
    if (a > 0) {
        return a;
    } else {
        return 0; // Rule 15.5: Compliant (single return per branch, one return is standard, but let's test functions)
    }
}

int main() {
    // Rule 15.6: Compliant (braces present)
    if (1) {
        std::cout << "Always true" << std::endl;
    } else if (0) {
        std::cout << "Never" << std::endl;
    } else {
        std::cout << "Terminal else" << std::endl; // Rule 15.7: Compliant (terminal else present)
    }
    
    // Rule 21.3: Compliant (no malloc/free, just standard stack variables)
    int *p = nullptr; 
    
    // Rule 5-2-4: Compliant (explicit cast used)
    double d = 3.14;
    int x = static_cast<int>(d);
    
    // Rule 17.7: Compliant (return value of helper is assigned)
    int res = helper(5);
    
    // Rule 12.1: Compliant (operator precedence explicit)
    int val = (2 + 3) * 4;
    
    // Rule 2.2: Compliant (no dead code/empty statements)
    int y = val + x;
    
    return 0; // Rule 21.8: Compliant (standard return, no exit call)
}
"""
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(cpp_code.strip())
        
    yield file_path
    
    if os.path.exists(file_path):
        os.remove(file_path)

def test_single_fault_rule_15_6_mutator():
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
    tree = parser.parse_code(mutant_code.encode('utf-8'))
    graph, _ = parser.ast_to_networkx(tree.root_node)
    assert graph is not None
    
    violations = detector.detect_rule_15_6(graph)
    assert len(violations) > 0
    assert violations[0]['rule'] == 'Rule 15.6'

def test_combinatorial_mutator_all_rules(compliant_cpp_file):
    mutator = CCodeMutator()
    parser = CCodeParser()
    detector = MISRADetector()
    
    # 1. Generate combinatorial mutants
    # Set a high max_mutants to get diverse combinations
    mutants = mutator.generate_combinatorial_mutants(compliant_cpp_file, max_mutants_per_file=30)
    assert len(mutants) > 0
    
    # 2. Test that mutants violate at least one of the 10 rules
    any_rule_5_2_4 = False
    any_rule_12_1 = False
    any_rule_15_7 = False
    any_rule_21_3 = False
    any_rule_17_7 = False
    any_rule_21_8 = False
    any_rule_2_2 = False
    any_rule_15_5 = False
    any_rule_20_7 = False
    
    for mutant_code in mutants:
        # Parse mutant
        tree = parser.parse_code(mutant_code.encode('utf-8'), is_cpp=True)
        graph, _ = parser.ast_to_networkx(tree.root_node)
        assert graph is not None
        
        violations = detector.run_all_rules(graph)
        assert len(violations) > 0
        
        # Track which rules were violated across the mutants
        for v in violations:
            rule = v['rule']
            if rule == 'Rule 5-2-4':
                any_rule_5_2_4 = True
            elif rule == 'Rule 12.1':
                any_rule_12_1 = True
            elif rule == 'Rule 15.7':
                any_rule_15_7 = True
            elif rule == 'Rule 21.3':
                any_rule_21_3 = True
            elif rule == 'Rule 17.7':
                any_rule_17_7 = True
            elif rule == 'Rule 21.8':
                any_rule_21_8 = True
            elif rule == 'Rule 2.2':
                any_rule_2_2 = True
            elif rule == 'Rule 15.5':
                any_rule_15_5 = True
            elif rule == 'Rule 20.7':
                any_rule_20_7 = True
                
    # Verify that we succeeded in generating violations for our new mutations
    assert any_rule_5_2_4, "Failed to generate Rule 5-2-4 violations"
    assert any_rule_12_1, "Failed to generate Rule 12.1 violations"
    assert any_rule_15_7, "Failed to generate Rule 15.7 violations"
    assert any_rule_21_3, "Failed to generate Rule 21.3 violations"
    assert any_rule_17_7, "Failed to generate Rule 17.7 violations"
    assert any_rule_21_8, "Failed to generate Rule 21.8 violations"
    assert any_rule_2_2, "Failed to generate Rule 2.2 violations"
    assert any_rule_15_5, "Failed to generate Rule 15.5 violations"
    assert any_rule_20_7, "Failed to generate Rule 20.7 violations"

def test_combinatorial_mutant_limit(compliant_cpp_file):
    mutator = CCodeMutator()
    
    # Verify that max_mutants_per_file parameter is strictly respected
    limit = 5
    mutants = mutator.generate_combinatorial_mutants(compliant_cpp_file, max_mutants_per_file=limit)
    assert len(mutants) <= limit
