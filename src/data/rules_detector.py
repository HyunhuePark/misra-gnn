import os
import networkx as nx

class MISRADetector:
    def __init__(self):
        pass

    def detect_rule_15_6(self, graph):
        """
        Rule 15.6: Braces {} required for selection/iteration statements.
        Finds 'if_statement', 'while_statement', 'for_statement', etc.,
        and checks if their body blocks are not 'compound_statement'.
        """
        violations = []
        for node_id, data in graph.nodes(data=True):
            node_type = data.get('type')
            if node_type in ['if_statement', 'while_statement', 'for_statement']:
                # Get children in AST
                children_ids = [target for source, target, edge_data in graph.out_edges(node_id, data=True) 
                                if edge_data.get('type') == "AST_CHILD"]
                
                if node_type == 'if_statement':
                    # In tree-sitter C, an if_statement's children might include:
                    # 'if', '(', parenthesized_expression, ')', consequence_node, (optional 'else', alternative_node)
                    # We check statement children that are not parenthesized_expression or keywords
                    for child_id in children_ids:
                        child_data = graph.nodes[child_id]
                        child_type = child_data.get('type')
                        
                        # Any statement child that is NOT a compound_statement is a violation
                        if child_type.endswith('_statement') and child_type != 'compound_statement':
                            # Check it's not the conditional expression (e.g. parenthesized_expression)
                            violations.append({
                                'node_id': child_id,
                                'rule': 'Rule 15.6',
                                'line': child_data.get('start_point')[0] + 1,
                                'text': child_data.get('text', f"Missing braces in {node_type}")
                            })
                else:
                    # while/for_statement
                    for child_id in children_ids:
                        child_data = graph.nodes[child_id]
                        child_type = child_data.get('type')
                        if child_type.endswith('_statement') and child_type != 'compound_statement':
                            violations.append({
                                'node_id': child_id,
                                'rule': 'Rule 15.6',
                                'line': child_data.get('start_point')[0] + 1,
                                'text': child_data.get('text', f"Missing braces in {node_type}")
                            })
        return violations

    def detect_rule_21_3(self, graph):
        """
        Rule 21.3: Dynamic memory allocation (malloc, calloc, realloc, free) shall not be used.
        """
        violations = []
        for node_id, data in graph.nodes(data=True):
            if data.get('type') == 'call_expression':
                children_ids = [target for source, target, edge_data in graph.out_edges(node_id, data=True) 
                                if edge_data.get('type') == "AST_CHILD"]
                for child_id in children_ids:
                    child_data = graph.nodes[child_id]
                    # The function name is typically an identifier or field_expression
                    if child_data.get('type') == 'identifier':
                        func_name = child_data.get('text')
                        if func_name in ['malloc', 'calloc', 'realloc', 'free']:
                            violations.append({
                                'node_id': node_id,
                                'rule': 'Rule 21.3',
                                'line': data.get('start_point')[0] + 1,
                                'text': f"Call to banned memory function: {func_name}"
                            })
        return violations

    def detect_rule_cpp_5_2_4(self, graph):
        """
        MISRA C++ Rule 5-2-4: C-style casts (other than void casts) shall not be used.
        C-style casts are represented as 'cast_expression' in tree-sitter.
        """
        violations = []
        for node_id, data in graph.nodes(data=True):
            if data.get('type') == 'cast_expression':
                text = data.get('text', '(type)expr')
                # Skip void casts (e.g. (void)var;) if explicitly ignored
                if '(void)' in text.replace(' ', ''):
                    continue
                violations.append({
                    'node_id': node_id,
                    'rule': 'Rule 5-2-4',
                    'line': data.get('start_point')[0] + 1,
                    'text': f"C-style cast used: '{text}'. Use C++ explicit cast instead."
                })
        return violations

    def detect_rule_17_7(self, graph):
        """Rule 17.7: Non-void function return value shall be used."""
        violations = []
        ignore_funcs = ['printf', 'fprintf', 'sprintf', 'scanf', 'memcpy', 'memset', 'exit', 'abort', 'std::cout']
        for node_id, data in graph.nodes(data=True):
            if data.get('type') == 'call_expression':
                # Extract function name identifier
                func_name = ""
                children = [t for s, t, ed in graph.out_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                if children:
                    cdata = graph.nodes[children[0]]
                    if cdata.get('type') == 'identifier':
                        func_name = cdata.get('text')
                
                if func_name in ignore_funcs:
                    continue
                    
                parents = [s for s, t, ed in graph.in_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                if parents and graph.nodes[parents[0]].get('type') == 'expression_statement':
                    violations.append({
                        'node_id': node_id,
                        'rule': 'Rule 17.7',
                        'line': data.get('start_point')[0] + 1,
                        'text': "Return value of non-void function call is ignored."
                    })
        return violations

    def detect_rule_21_8(self, graph):
        """Rule 21.8: Functions abort, exit, system shall not be used."""
        violations = []
        for node_id, data in graph.nodes(data=True):
            if data.get('type') == 'call_expression':
                children = [t for s, t, ed in graph.out_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                for cid in children:
                    cdata = graph.nodes[cid]
                    if cdata.get('type') == 'identifier' and cdata.get('text') in ['abort', 'exit', 'system']:
                        violations.append({
                            'node_id': node_id,
                            'rule': 'Rule 21.8',
                            'line': data.get('start_point')[0] + 1,
                            'text': f"Call to banned control function: {cdata.get('text')}"
                        })
        return violations

    def detect_rule_15_7(self, graph):
        """Rule 15.7: All if-else if chains shall be terminated with an else statement."""
        violations = []
        for node_id, data in graph.nodes(data=True):
            if data.get('type') == 'if_statement':
                children = [t for s, t, ed in graph.out_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                has_else = False
                for cid in children:
                    if graph.nodes[cid].get('type') in ['else', 'else_clause']:
                        has_else = True
                
                # Check if nested under an if_statement's else
                parents = [s for s, t, ed in graph.in_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                is_nested_else = False
                if parents:
                    pdata = graph.nodes[parents[0]]
                    if pdata.get('type') in ['else', 'else_clause', 'if_statement']:
                        is_nested_else = False
                        # Walk up to see if nested under else branch of an if
                        curr = parents[0]
                        while curr is not None:
                            curr_data = graph.nodes[curr]
                            if curr_data.get('type') in ['else', 'else_clause']:
                                is_nested_else = True
                                break
                            up_edges = [s for s, t, ed in graph.in_edges(curr, data=True) if ed.get('type') == "AST_CHILD"]
                            curr = up_edges[0] if up_edges else None
                
                if is_nested_else and not has_else:
                    violations.append({
                        'node_id': node_id,
                        'rule': 'Rule 15.7',
                        'line': data.get('start_point')[0] + 1,
                        'text': "Nested if-else if branch is missing terminal else clause."
                    })
        return violations

    def detect_rule_12_1(self, graph):
        """Rule 12.1: Precedence of operators in expression should be made explicit using parentheses."""
        violations = []
        op_nodes = ['binary_expression', 'logical_expression']
        for node_id, data in graph.nodes(data=True):
            if data.get('type') in op_nodes:
                children = [t for s, t, ed in graph.out_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                for cid in children:
                    cdata = graph.nodes[cid]
                    if cdata.get('type') in op_nodes:
                        violations.append({
                            'node_id': cid,
                            'rule': 'Rule 12.1',
                            'line': cdata.get('start_point')[0] + 1,
                            'text': "Parentheses should be used to specify operator precedence explicitly."
                        })
        return violations

    def detect_rule_2_2(self, graph):
        """Rule 2.2: There shall be no dead code."""
        violations = []
        for node_id, data in graph.nodes(data=True):
            ntype = data.get('type')
            if ntype == 'empty_statement':
                violations.append({
                    'node_id': node_id,
                    'rule': 'Rule 2.2',
                    'line': data.get('start_point')[0] + 1,
                    'text': "Dead code: Empty statement detected."
                })
            elif ntype == 'expression_statement':
                children = [t for s, t, ed in graph.out_edges(node_id, data=True) if ed.get('type') == "AST_CHILD"]
                sub_exprs = [c for c in children if graph.nodes[c].get('type') not in [';', 'comment']]
                if len(sub_exprs) == 1:
                    cdata = graph.nodes[sub_exprs[0]]
                    if cdata.get('type') in ['identifier', 'number_literal', 'string_literal']:
                        violations.append({
                            'node_id': node_id,
                            'rule': 'Rule 2.2',
                            'line': data.get('start_point')[0] + 1,
                            'text': f"Dead code: Expression statement has no side effect: '{cdata.get('text')}'."
                        })
        return violations

    def detect_rule_15_5(self, graph):
        """Rule 15.5: A function shall have a single point of exit at the end."""
        violations = []
        for node_id, data in graph.nodes(data=True):
            if data.get('type') == 'function_definition':
                return_nodes = []
                stack = [node_id]
                visited = set()
                while stack:
                    curr = stack.pop()
                    if curr in visited:
                        continue
                    visited.add(curr)
                    if graph.nodes[curr].get('type') == 'return_statement':
                        return_nodes.append(curr)
                    children = [t for s, t, ed in graph.out_edges(curr, data=True) if ed.get('type') == "AST_CHILD"]
                    for cid in children:
                        if graph.nodes[cid].get('type') != 'function_definition':
                            stack.append(cid)
                if len(return_nodes) > 1:
                    for rn in return_nodes:
                        violations.append({
                            'node_id': rn,
                            'rule': 'Rule 15.5',
                            'line': graph.nodes[rn].get('start_point')[0] + 1,
                            'text': f"Function has multiple exit points ({len(return_nodes)} return statements)."
                        })
        return violations

    def detect_rule_20_7(self, graph):
        """Rule 20.7: Expressions presented as macro arguments shall be enclosed in parentheses."""
        violations = []
        macro_types = ['preproc_define', 'preproc_def', 'preproc_function_def']
        for node_id, data in graph.nodes(data=True):
            if data.get('type') in macro_types:
                text = data.get('text', '')
                if '(' in text and ')' in text:
                    header = text.split(')')[0] + ')'
                    body = text[len(header):].strip()
                    if '(' in header:
                        param_part = header.split('(')[1].split(')')[0]
                        params = [p.strip() for p in param_part.split(',') if p.strip()]
                        for p in params:
                            if p in body:
                                p_idx = body.find(p)
                                is_safe = False
                                if p_idx > 0 and body[p_idx-1] == '(' and p_idx + len(p) < len(body) and body[p_idx + len(p)] == ')':
                                    is_safe = True
                                if not is_safe:
                                    violations.append({
                                        'node_id': node_id,
                                        'rule': 'Rule 20.7',
                                        'line': data.get('start_point')[0] + 1,
                                        'text': f"Macro parameter '{p}' is not enclosed in parentheses."
                                    })
                                    break
        return violations

    def run_all_rules(self, graph):
        """
        Execute all implemented rule detectors and aggregate violations.
        """
        all_violations = []
        all_violations.extend(self.detect_rule_15_6(graph))
        all_violations.extend(self.detect_rule_21_3(graph))
        all_violations.extend(self.detect_rule_cpp_5_2_4(graph))
        all_violations.extend(self.detect_rule_17_7(graph))
        all_violations.extend(self.detect_rule_21_8(graph))
        all_violations.extend(self.detect_rule_15_7(graph))
        all_violations.extend(self.detect_rule_12_1(graph))
        all_violations.extend(self.detect_rule_2_2(graph))
        all_violations.extend(self.detect_rule_15_5(graph))
        all_violations.extend(self.detect_rule_20_7(graph))
        return all_violations

def main():
    import sys
    sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
    from src.data.parser import CCodeParser
    
    if len(sys.argv) < 2:
        print("Usage: python rules_detector.py <path_to_c_file>")
        return
        
    c_file = sys.argv[1]
    parser = CCodeParser()
    graph = parser.parse_file_to_graph(c_file)
    
    if graph:
        detector = MISRADetector()
        violations = detector.run_all_rules(graph)
        
        print(f"\n--- Analysis Results for {os.path.basename(c_file)} ---")
        if violations:
            print(f"Found {len(violations)} MISRA violation(s):")
            for v in violations:
                print(f"  [{v['rule']}] Line {v['line']}: {v['text']}")
        else:
            print("No violations detected (Compliant code).")
    else:
        print("Failed to parse code graph.")

if __name__ == "__main__":
    main()
