import os
import sys
import json
import torch
from torch_geometric.data import Data

class TypeVocab:
    def __init__(self):
        self.vocab = {}
        self.reverse_vocab = {}
        
    def get_id(self, node_type):
        if node_type not in self.vocab:
            node_id = len(self.vocab)
            self.vocab[node_type] = node_id
            self.reverse_vocab[node_id] = node_type
        return self.vocab[node_type]

class PyGDatasetGenerator:
    def __init__(self):
        # Add parent to path just in case
        sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
        from src.data.parser import CCodeParser
        from src.data.rules_detector import MISRADetector
        
        self.parser = CCodeParser()
        self.detector = MISRADetector()
        self.type_vocab = TypeVocab()
        self.edge_types = {'AST_CHILD': 0}

    def networkx_to_pyg(self, graph, violations):
        """
        Convert a NetworkX graph representation of AST into a PyG Data object.
        Flags violation nodes with label 1 (Rule 15.6) or 2 (Rule 21.3).
        """
        num_nodes = graph.number_of_nodes()
        if num_nodes == 0:
            return None
            
        node_features = []
        node_labels = [0] * num_nodes  # Default: 0 (Compliant)
        
        rule_to_label = {
            'Rule 15.6': 1,
            'Rule 21.3': 2,
            'Rule 5-2-4': 1,
            'Rule 17.7': 1,
            'Rule 21.8': 2,
            'Rule 15.7': 1,
            'Rule 12.1': 1,
            'Rule 2.2': 1,
            'Rule 15.5': 1,
            'Rule 20.7': 1
        }
        
        violation_nodes = {v['node_id']: v['rule'] for v in violations}
        
        for node_id in sorted(graph.nodes()):
            node_data = graph.nodes[node_id]
            node_type = node_data.get('type', '')
            
            # Convert node type text to index ID
            type_id = self.type_vocab.get_id(node_type)
            node_features.append([type_id])
            
            # Map rule label if violated
            if node_id in violation_nodes:
                rule_name = violation_nodes[node_id]
                node_labels[node_id] = rule_to_label.get(rule_name, 0)
                
        # Transform to PyTorch tensors
        x = torch.tensor(node_features, dtype=torch.long)
        y = torch.tensor(node_labels, dtype=torch.long)
        
        # Parse edges
        sources = []
        targets = []
        edge_attrs = []
        
        for u, v, edge_data in graph.edges(data=True):
            sources.append(u)
            targets.append(v)
            edge_type = edge_data.get('type', 'AST_CHILD')
            edge_type_id = self.edge_types.get(edge_type, 0)
            edge_attrs.append(edge_type_id)
            
        edge_index = torch.tensor([sources, targets], dtype=torch.long)
        edge_attr = torch.tensor(edge_attrs, dtype=torch.long)
        
        return Data(x=x, edge_index=edge_index, edge_attr=edge_attr, y=y)

    def process_all_raw_files(self, raw_dir, processed_dir):
        """
        Scan raw C files, extract graphs, detect violations, and save PyG Data files.
        """
        os.makedirs(processed_dir, exist_ok=True)
        raw_files = [f for f in os.listdir(raw_dir) if os.path.splitext(f)[1].lower() in ['.c', '.cpp', '.cc']]
        print(f"Found {len(raw_files)} raw C/C++ files to preprocess.")
        
        success_count = 0
        for filename in raw_files:
            file_path = os.path.join(raw_dir, filename)
            graph = self.parser.parse_file_to_graph(file_path)
            if graph is None:
                continue
                
            violations = self.detector.run_all_rules(graph)
            pyg_data = self.networkx_to_pyg(graph, violations)
            
            if pyg_data:
                ext = os.path.splitext(filename)[1]
                save_name = filename.replace(ext, '.pt')
                save_path = os.path.join(processed_dir, save_name)
                torch.save(pyg_data, save_path)
                success_count += 1
                
        # Save type vocab to allow decoding node types in model deployment
        vocab_path = os.path.join(processed_dir, 'type_vocab.json')
        with open(vocab_path, 'w', encoding='utf-8') as f:
            json.dump(self.type_vocab.vocab, f, indent=4)
            
        print(f"Preprocessing completed successfully!")
        print(f"  Processed files: {success_count} / {len(raw_files)}")
        print(f"  PyG Dataset stored in: {processed_dir}")
        print(f"  Type vocabulary stored in: {vocab_path}")

def main():
    generator = PyGDatasetGenerator()
    # Assume execution from project root
    generator.process_all_raw_files('data/raw', 'data/processed')

if __name__ == "__main__":
    main()
