import os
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
        
        # Verify that these are indeed open and close braces
        if open_brace.type != '{' or close_brace.type != '}':
            return None
            
        start_open = open_brace.start_byte
        end_open = open_brace.end_byte
        
        start_close = close_brace.start_byte
        end_close = close_brace.end_byte
        
        # Convert to mutable bytearray
        mutated_bytes = bytearray(code_bytes)
        
        # Replace '{' and '}' with spaces
        mutated_bytes[start_open:end_open] = b' ' * (end_open - start_open)
        mutated_bytes[start_close:end_close] = b' ' * (end_close - start_close)
        
        return bytes(mutated_bytes)

    def generate_rule_15_6_mutants(self, file_path):
        """
        Traverses a compliant C file, finds if/while/for statements with single-statement blocks,
        and generates mutated C code versions where braces are omitted (Rule 15.6 Violation).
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
            
            candidates = []
            
            def traverse(node):
                if node.type == 'compound_statement':
                    parent = node.parent
                    if parent and parent.type in ['if_statement', 'while_statement', 'for_statement']:
                        # Exclude braces and comment nodes from statement counting
                        statements = [c for c in node.children if c.type not in ['{', '}', 'comment']]
                        if len(statements) == 1:
                            candidates.append(node)
                for child in node.children:
                    traverse(child)
            
            traverse(root)
            
            mutants = []
            # Mutate one candidate at a time to create single-fault mutants
            for cand in candidates:
                mutated = self.remove_braces_for_node(code_bytes, cand)
                if mutated:
                    mutants.append(mutated.decode('utf-8', errors='ignore'))
            return mutants
            
        except Exception as e:
            print(f"Error mutating file {file_path}: {e}")
            return []

def main():
    import sys
    if len(sys.argv) < 2:
        print("Usage: python mutator.py <path_to_compliant_c_file>")
        return
        
    c_file = sys.argv[1]
    mutator = CCodeMutator()
    print(f"Generating mutants for {c_file}...")
    mutants = mutator.generate_rule_15_6_mutants(c_file)
    
    if mutants:
        print(f"\nSuccessfully generated {len(mutants)} mutant(s)!")
        for idx, mutant in enumerate(mutants):
            print(f"\n--- Mutant #{idx+1} ---")
            # Print first 20 lines of mutant
            lines = mutant.splitlines()
            for line in lines[:20]:
                print(line)
            if len(lines) > 20:
                print("...")
    else:
        print("No compliant candidates found for Rule 15.6 mutation.")

if __name__ == "__main__":
    main()
