import os
import random
from src.data.parser import CCodeParser

class CCodeMutator:
    def __init__(self):
        self.parser = CCodeParser()

    def remove_braces_for_node(self, code_bytes, node):
        """
        Removes the '{' and '}' braces of a compound_statement node in C code.
        Replaces them with spaces to preserve byte offsets of all other nodes.
        """
        if len(node.children) < 3:
            return None
            
        open_brace = node.children[0]
        close_brace = node.children[-1]
        
        if open_brace.type != '{' or close_brace.type != '}':
            return None
            
        start_open = open_brace.start_byte
        end_open = open_brace.end_byte
        start_close = close_brace.start_byte
        end_close = close_brace.end_byte
        
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start_open:end_open] = b' ' * (end_open - start_open)
        mutated_bytes[start_close:end_close] = b' ' * (end_close - start_close)
        
        return bytes(mutated_bytes)

    # 1. Rule 15.6 Candidates and Mutation
    def get_rule_15_6_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'compound_statement':
                parent = node.parent
                if parent and parent.type in ['if_statement', 'while_statement', 'for_statement']:
                    statements = [c for c in node.children if c.type not in ['{', '}', 'comment']]
                    if len(statements) == 1:
                        candidates.append(node)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_15_6(self, code_bytes, node, is_cpp=False):
        return self.remove_braces_for_node(code_bytes, node)

    # 2. Rule 21.3 Candidates and Mutation (Dynamic memory allocation)
    def get_rule_21_3_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'declaration':
                # Check if it contains a pointer declaration
                init_dec = None
                type_node = None
                for child in node.children:
                    if child.type in ['primitive_type', 'type_identifier']:
                        type_node = child
                    elif child.type == 'init_declarator':
                        for c in child.children:
                            if c.type == 'pointer_declarator':
                                init_dec = child
                                break
                if type_node and init_dec:
                    candidates.append((type_node, init_dec))
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_21_3(self, code_bytes, candidate, is_cpp=False):
        type_node, init_dec = candidate
        type_str = type_node.text.decode('utf-8', errors='ignore')
        # Extract pointer name/declarator part
        pointer_decl = init_dec.children[0]
        decl_str = pointer_decl.text.decode('utf-8', errors='ignore')
        
        # Build replacement (always use malloc because rules_detector.py looks for malloc/calloc/realloc/free)
        replacement = f"{decl_str} = ({type_str}*)malloc(sizeof({type_str}))"
            
        start, end = init_dec.start_byte, init_dec.end_byte
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:end] = replacement.encode('utf-8')
        return bytes(mutated_bytes)

    # 3. Rule 5-2-4 Candidates and Mutation (C-style cast in C++)
    def get_rule_5_2_4_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'call_expression':
                # Check for explicit C++ cast
                temp_fn = node.child_by_field_name('function')
                if temp_fn and temp_fn.type == 'template_function':
                    cast_id = temp_fn.child_by_field_name('name')
                    if cast_id and cast_id.text.decode('utf-8', errors='ignore') in ['static_cast', 'const_cast', 'reinterpret_cast', 'dynamic_cast']:
                        candidates.append(node)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_5_2_4(self, code_bytes, node, is_cpp=False):
        # static_cast<type>(expression) -> (type)(expression)
        temp_fn = node.child_by_field_name('function')
        arg_list = node.child_by_field_name('arguments')
        if not temp_fn or not arg_list or len(arg_list.children) < 3:
            return None
            
        type_args = temp_fn.child_by_field_name('arguments')
        if not type_args or len(type_args.children) < 3:
            return None
            
        type_desc = type_args.children[1] # middle element is the type descriptor
        type_str = type_desc.text.decode('utf-8', errors='ignore')
        
        # arguments are wrapped in parentheses
        expr_node = arg_list.children[1]
        expr_str = expr_node.text.decode('utf-8', errors='ignore')
        
        replacement = f"({type_str})({expr_str})"
        start, end = node.start_byte, node.end_byte
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:end] = replacement.encode('utf-8')
        return bytes(mutated_bytes)

    # 4. Rule 17.7 Candidates and Mutation (Non-void return ignored)
    def get_rule_17_7_candidates(self, root):
        candidates = []
        def traverse(node):
            # Find declaration statement or assignment statement where RHS is a function call
            if node.type == 'declaration':
                for child in node.children:
                    if child.type == 'init_declarator':
                        rhs = child.child_by_field_name('value')
                        if rhs and rhs.type == 'call_expression':
                            candidates.append((node, child, rhs))
            elif node.type == 'expression_statement':
                for child in node.children:
                    if child.type == 'assignment_expression':
                        rhs = child.child_by_field_name('right')
                        if rhs and rhs.type == 'call_expression':
                            candidates.append((node, child, rhs))
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_17_7(self, code_bytes, candidate, is_cpp=False):
        parent_stmt, assign_node, call_node = candidate
        call_str = call_node.text.decode('utf-8', errors='ignore')
        
        if parent_stmt.type == 'declaration':
            # e.g., int val = func(); -> int val; func();
            # We want to declare the variable without initializing it with func()
            type_node = None
            for child in parent_stmt.children:
                if child.type in ['primitive_type', 'type_identifier']:
                    type_node = child
                    break
            if not type_node:
                return None
            type_str = type_node.text.decode('utf-8', errors='ignore')
            var_name = assign_node.child_by_field_name('declarator').text.decode('utf-8', errors='ignore')
            replacement = f"{type_str} {var_name}; {call_str}"
        else:
            # e.g., val = func(); -> func();
            replacement = f"{call_str}"
            
        start, end = assign_node.start_byte, assign_node.end_byte
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:end] = replacement.encode('utf-8')
        return bytes(mutated_bytes)

    # 5. Rule 21.8 Candidates and Mutation (Banned exit control)
    def get_rule_21_8_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'return_statement':
                candidates.append(node)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_21_8(self, code_bytes, node, is_cpp=False):
        # return X; -> exit(0);
        replacement = "exit(0)"
        # If the return has expression, preserve it inside exit if numeric, or just use exit(0)
        start, end = node.start_byte, node.end_byte
        # Check if it has a semicolon at the end
        has_semi = code_bytes[end-1:end] == b';'
        if has_semi:
            replacement += ";"
            end -= 1
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:end] = replacement.encode('utf-8')
        return bytes(mutated_bytes)

    # 6. Rule 15.7 Candidates and Mutation (Terminal else missing)
    def get_rule_15_7_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'else_clause':
                parent = node.parent
                if parent and parent.type == 'if_statement':
                    # Check if this else clause is a nested else if, and if that nested if has an else
                    child_if = node.children[1] if len(node.children) > 1 else None
                    if child_if and child_if.type == 'if_statement':
                        # Find its else_clause
                        terminal_else = None
                        for c in child_if.children:
                            if c.type == 'else_clause':
                                # Check if it is a terminal else (not another if)
                                inner_child = c.children[1] if len(c.children) > 1 else None
                                if inner_child and inner_child.type != 'if_statement':
                                    terminal_else = c
                                    break
                        if terminal_else:
                            candidates.append(terminal_else)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_15_7(self, code_bytes, node, is_cpp=False):
        # Remove terminal else clause entirely
        start, end = node.start_byte, node.end_byte
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:end] = b' ' * (end - start)
        return bytes(mutated_bytes)

    # 7. Rule 12.1 Candidates and Mutation (Operator precedence parentheses)
    def get_rule_12_1_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'parenthesized_expression':
                parent = node.parent
                if parent and parent.type in ['binary_expression', 'logical_expression']:
                    inner = node.children[1] if len(node.children) > 2 else None
                    if inner and inner.type in ['binary_expression', 'logical_expression']:
                        candidates.append(node)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_12_1(self, code_bytes, node, is_cpp=False):
        # Remove '(' and ')'
        open_p = node.children[0]
        close_p = node.children[-1]
        if open_p.type != '(' or close_p.type != ')':
            return None
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[open_p.start_byte:open_p.end_byte] = b' '
        mutated_bytes[close_p.start_byte:close_p.end_byte] = b' '
        return bytes(mutated_bytes)

    # 8. Rule 2.2 Candidates and Mutation (Dead code injection)
    def get_rule_2_2_candidates(self, root):
        # We can inject dead code inside any compound_statement (block)
        candidates = []
        def traverse(node):
            if node.type == 'compound_statement':
                if len(node.children) >= 2: # has { and }
                    candidates.append(node)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_2_2(self, code_bytes, node, is_cpp=False):
        # Insert unused expression statement '0;' at the beginning of the block to trigger dead code violation
        open_brace = node.children[0]
        if open_brace.type != '{':
            return None
        start = open_brace.end_byte
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:start] = b" 0;"
        return bytes(mutated_bytes)

    # 9. Rule 15.5 Candidates and Mutation (Multiple returns)
    def get_rule_15_5_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'function_definition':
                body = node.child_by_field_name('body')
                if body and body.type == 'compound_statement' and len(body.children) >= 2:
                    candidates.append(node)
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_15_5(self, code_bytes, node, is_cpp=False):
        # Insert early return at the beginning of the function body
        body = node.child_by_field_name('body')
        if not body or len(body.children) < 2:
            return None
        open_brace = body.children[0]
        if open_brace.type != '{':
            return None
            
        # Determine return type
        type_node = node.child_by_field_name('type')
        type_str = type_node.text.decode('utf-8', errors='ignore') if type_node else "void"
        
        if "void" in type_str:
            ret_str = " return;"
        else:
            ret_str = " return 0;"
            
        start = open_brace.end_byte
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[start:start] = ret_str.encode('utf-8')
        return bytes(mutated_bytes)

    # 10. Rule 20.7 Candidates and Mutation (Macro argument parentheses)
    def get_rule_20_7_candidates(self, root):
        candidates = []
        def traverse(node):
            if node.type == 'preproc_function_def':
                params_node = None
                arg_node = None
                for child in node.children:
                    if child.type == 'preproc_params':
                        params_node = child
                    elif child.type == 'preproc_arg':
                        arg_node = child
                if params_node and arg_node:
                    params = [c.text.decode('utf-8', errors='ignore') for c in params_node.children if c.type == 'identifier']
                    arg_text = arg_node.text.decode('utf-8', errors='ignore')
                    for p in params:
                        target = f"({p})"
                        if target in arg_text:
                            candidates.append((node, params_node, arg_node, p))
            for child in node.children:
                traverse(child)
        traverse(root)
        return candidates

    def mutate_rule_20_7(self, code_bytes, candidate, is_cpp=False):
        node, params_node, arg_node, p = candidate
        arg_bytes = arg_node.text
        target = f"({p})".encode('utf-8')
        
        idx = arg_bytes.find(target)
        if idx == -1:
            return None
            
        open_p_byte = arg_node.start_byte + idx
        close_p_byte = arg_node.start_byte + idx + len(target) - 1
        
        mutated_bytes = bytearray(code_bytes)
        mutated_bytes[open_p_byte:open_p_byte+1] = b' '
        mutated_bytes[close_p_byte:close_p_byte+1] = b' '
        return bytes(mutated_bytes)

    # Helper to gather all candidate sites
    def gather_all_candidates(self, root):
        # Candidates structure: list of tuples (rule_name, candidate_data, mutate_fn)
        candidates = []
        
        # 15.6
        for c in self.get_rule_15_6_candidates(root):
            candidates.append(('Rule 15.6', c, self.mutate_rule_15_6))
        # 21.3
        for c in self.get_rule_21_3_candidates(root):
            candidates.append(('Rule 21.3', c, self.mutate_rule_21_3))
        # 5-2-4
        for c in self.get_rule_5_2_4_candidates(root):
            candidates.append(('Rule 5-2-4', c, self.mutate_rule_5_2_4))
        # 17.7
        for c in self.get_rule_17_7_candidates(root):
            candidates.append(('Rule 17.7', c, self.mutate_rule_17_7))
        # 21.8
        for c in self.get_rule_21_8_candidates(root):
            candidates.append(('Rule 21.8', c, self.mutate_rule_21_8))
        # 15.7
        for c in self.get_rule_15_7_candidates(root):
            candidates.append(('Rule 15.7', c, self.mutate_rule_15_7))
        # 12.1
        for c in self.get_rule_12_1_candidates(root):
            candidates.append(('Rule 12.1', c, self.mutate_rule_12_1))
        # 2.2
        for c in self.get_rule_2_2_candidates(root):
            candidates.append(('Rule 2.2', c, self.mutate_rule_2_2))
        # 15.5
        for c in self.get_rule_15_5_candidates(root):
            candidates.append(('Rule 15.5', c, self.mutate_rule_15_5))
        # 20.7
        for c in self.get_rule_20_7_candidates(root):
            candidates.append(('Rule 20.7', c, self.mutate_rule_20_7))
            
        return candidates

    def generate_combinatorial_mutants(self, file_path, max_mutants_per_file=20):
        """
        Parses a compliant C/C++ file, finds all candidate sites,
        and generates a set of mutated file strings based on mathematical combinations.
        """
        if not os.path.exists(file_path):
            print(f"File not found for mutation: {file_path}")
            return []
            
        try:
            with open(file_path, 'rb') as f:
                code_bytes = f.read()
                
            ext = os.path.splitext(file_path)[1].lower()
            is_cpp = ext in ['.cpp', '.cc', '.hpp', '.h']
            tree = self.parser.parse_code(code_bytes, is_cpp=is_cpp)
            root = tree.root_node
            
            candidates = self.gather_all_candidates(root)
            K = len(candidates)
            if K == 0:
                return []
                
            # Define subsets/combinations to mutate
            subsets = []
            if K <= 5:
                # Generate all non-empty subsets (2^K - 1)
                import itertools
                for r in range(1, K + 1):
                    for comb in itertools.combinations(range(K), r):
                        subsets.append(list(comb))
            else:
                # K > 5, combinatorial explosion prevention
                # 1. All 1-fault combinations (K)
                for i in range(K):
                    subsets.append([i])
                # 2. All 2-fault combinations (K*(K-1)/2)
                import itertools
                two_faults = list(itertools.combinations(range(K), 2))
                random.shuffle(two_faults)
                for comb in two_faults:
                    if len(subsets) < max_mutants_per_file:
                        subsets.append(list(comb))
                # 3. Sample 3-fault and higher if room remains
                if len(subsets) < max_mutants_per_file:
                    for r in range(3, min(K + 1, 6)):
                        multi_faults = list(itertools.combinations(range(K), r))
                        random.shuffle(multi_faults)
                        for comb in multi_faults:
                            if len(subsets) < max_mutants_per_file:
                                subsets.append(list(comb))
                            else:
                                break
                                
            # Apply subsets of mutations to generate mutated files
            mutants = []
            for subset in subsets[:max_mutants_per_file]:
                # Sort candidates in reverse order of start_byte to apply mutations safely
                # Candidate structure: (rule_name, candidate_data, mutate_fn)
                # To sort, we need to extract start_byte.
                # candidate_data can be a single node, or a tuple (node, node) or (node, node, node).
                # We define a helper to get start_byte.
                def get_start_byte(cand):
                    data = cand[1]
                    if isinstance(data, tuple):
                        return data[0].start_byte
                    return data.start_byte
                    
                sorted_indices = sorted(subset, key=lambda idx: get_start_byte(candidates[idx]), reverse=True)
                
                curr_bytes = code_bytes
                success = True
                for idx in sorted_indices:
                    rule_name, cand_data, mutate_fn = candidates[idx]
                    mutated = mutate_fn(curr_bytes, cand_data, is_cpp=is_cpp)
                    if mutated is not None:
                        curr_bytes = mutated
                    else:
                        success = False
                        break
                if success and curr_bytes != code_bytes:
                    mutants.append(curr_bytes.decode('utf-8', errors='ignore'))
                    
            return mutants
            
        except Exception as e:
            print(f"Error mutating file {file_path}: {e}")
            import traceback
            traceback.print_exc()
            return []

    # Keep old method signature for backward compatibility/tests
    def generate_rule_15_6_mutants(self, file_path):
        if not os.path.exists(file_path):
            return []
        try:
            with open(file_path, 'rb') as f:
                code_bytes = f.read()
            ext = os.path.splitext(file_path)[1].lower()
            is_cpp = ext in ['.cpp', '.cc', '.hpp', '.h']
            tree = self.parser.parse_code(code_bytes, is_cpp=is_cpp)
            candidates = self.get_rule_15_6_candidates(tree.root_node)
            mutants = []
            for cand in candidates:
                mutated = self.mutate_rule_15_6(code_bytes, cand, is_cpp)
                if mutated:
                    mutants.append(mutated.decode('utf-8', errors='ignore'))
            return mutants
        except Exception as e:
            print(f"Error: {e}")
            return []

def main():
    import sys
    if len(sys.argv) < 2:
        print("Usage: python mutator.py <path_to_compliant_c_file>")
        return
        
    c_file = sys.argv[1]
    mutator = CCodeMutator()
    print(f"Generating combinatorial mutants for {c_file}...")
    mutants = mutator.generate_combinatorial_mutants(c_file)
    
    if mutants:
        print(f"\nSuccessfully generated {len(mutants)} mutant(s)!")
        for idx, mutant in enumerate(mutants[:3]):
            print(f"\n--- Mutant #{idx+1} ---")
            lines = mutant.splitlines()
            for line in lines[:20]:
                print(line)
            if len(lines) > 20:
                print("...")
    else:
        print("No compliant candidates found for mutation.")

if __name__ == "__main__":
    main()
