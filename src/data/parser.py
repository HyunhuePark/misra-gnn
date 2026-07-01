import os
import networkx as nx
from tree_sitter import Language, Parser
import tree_sitter_c
import tree_sitter_cpp

class CCodeParser:
    def __init__(self):
        """
        Initialize the Tree-sitter Parser with C and C++ language bindings.
        """
        self.c_language = Language(tree_sitter_c.language())
        self.cpp_language = Language(tree_sitter_cpp.language())
        self.parser = Parser(self.c_language)
        
    def parse_code(self, code_bytes, is_cpp=False):
        """
        Parse C/C++ code in bytes and return a tree-sitter Tree.
        """
        if is_cpp:
            self.parser.language = self.cpp_language
        else:
            self.parser.language = self.c_language
        return self.parser.parse(code_bytes)
        
    def ast_to_networkx(self, node, graph=None, parent_id=None, node_counter=0):
        """
        Recursively traverse the AST and convert it to a NetworkX MultiDiGraph.
        Returns the updated graph and the current node counter.
        """
        if graph is None:
            graph = nx.MultiDiGraph()
            
        current_id = node_counter
        node_type = node.type
        
        text = ""
        preproc_types = ['preproc_def', 'preproc_function_def', 'preproc_define', 'preproc_call']
        if node.child_count == 0 or node.type in preproc_types:
            text = node.text.decode('utf-8', errors='ignore')
            
        # Add node attributes
        graph.add_node(
            current_id,
            type=node_type,
            text=text,
            start_point=node.start_point,
            end_point=node.end_point
        )
        
        # Add AST child edge
        if parent_id is not None:
            graph.add_edge(parent_id, current_id, type="AST_CHILD")
            
        node_counter += 1
        
        # Process children
        for child in node.children:
            graph, node_counter = self.ast_to_networkx(child, graph, current_id, node_counter)
            
        return graph, node_counter

    def parse_file_to_graph(self, file_path):
        """
        Read a C file, parse it, and return a NetworkX graph.
        """
        if not os.path.exists(file_path):
            print(f"File not found: {file_path}")
            return None
            
        try:
            with open(file_path, 'rb') as f:
                code_bytes = f.read()
                
            ext = os.path.splitext(file_path)[1].lower()
            is_cpp = ext in ['.cpp', '.cc', '.hpp', '.h']
            tree = self.parse_code(code_bytes, is_cpp=is_cpp)
            graph, _ = self.ast_to_networkx(tree.root_node)
            return graph
        except Exception as e:
            print(f"Error parsing file {file_path}: {e}")
            return None

def main():
    import sys
    if len(sys.argv) < 2:
        print("Usage: python parser.py <path_to_c_file>")
        return
        
    c_file = sys.argv[1]
    if not os.path.exists(c_file):
        print(f"Target file {c_file} does not exist.")
        return
        
    parser = CCodeParser()
    print(f"Parsing {c_file}...")
    graph = parser.parse_file_to_graph(c_file)
    
    if graph:
        print("\n--- Parse Success ---")
        print(f"Total Nodes in Graph: {graph.number_of_nodes()}")
        print(f"Total Edges in Graph: {graph.number_of_edges()}")
        print("\nFirst 10 Nodes Info:")
        for node_id in list(graph.nodes)[:10]:
            print(f"  Node {node_id:03d} | Type: {graph.nodes[node_id]['type']:<20} | Text: '{graph.nodes[node_id]['text']}'")
    else:
        print("Failed to build graph.")

if __name__ == "__main__":
    main()
