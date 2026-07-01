import os
import sys
import json
import torch
from torch_geometric.data import Data

# Add root project path for imports
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.data.parser import CCodeParser
from src.models.gnn import MISRAGNN
from src.data.context_extractor import ContextExtractor
from src.data.rules_detector import MISRADetector

class E2EInferencePipeline:
    def __init__(self, model_path='data/processed/misra_gnn.pth', vocab_path='data/processed/type_vocab.json', window_size=3):
        """
        End-to-End Inference Pipeline:
        1. C Source Code -> AST parsing -> Graph Modeling
        2. GNN (The Inspector) scans nodes -> identifies line numbers with rules violated
        3. Context Extractor pulls surrounding code -> formats prompt
        4. Transformer (The Consultant) -> outputs remediation suggestion (Mocked baseline in Phase 3)
        """
        # Load vocabulary mapper
        if not os.path.exists(vocab_path):
            raise FileNotFoundError(f"Vocabulary file not found at {vocab_path}. Please run dataset.py first.")
            
        with open(vocab_path, 'r', encoding='utf-8') as f:
            self.vocab = json.load(f)
            
        self.reverse_vocab = {v: k for k, v in self.vocab.items()}
        
        # Initialize GNN Model
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.gnn = MISRAGNN(vocab_size=len(self.vocab), num_classes=3).to(self.device)
        
        if os.path.exists(model_path):
            self.gnn.load_state_dict(torch.load(model_path, map_location=self.device, weights_only=False))
            print(f"Loaded GNN model weights successfully from: {model_path}")
        else:
            print(f"Warning: Model weight file '{model_path}' not found. Inference will run with initialized weights.")
            
        self.gnn.eval()
        
        self.parser = CCodeParser()
        self.extractor = ContextExtractor(window_size=window_size)
        self.detector = MISRADetector()
        
    def run_pipeline(self, c_file_path):
        """
        Run the complete pipeline on a single C file.
        Returns a list of diagnosed violations with location, context prompt, and suggested repair diff.
        """
        if not os.path.exists(c_file_path):
            print(f"Source file not found: {c_file_path}")
            return []
            
        # 1. Parse C source code to NetworkX graph
        nx_graph = self.parser.parse_file_to_graph(c_file_path)
        if not nx_graph or len(nx_graph.nodes) == 0:
            print(f"Failed to parse or empty graph generated for: {c_file_path}")
            return []
            
        # 2. Convert NetworkX graph to PyG Data Object dynamically
        x_list = []
        node_to_line = {}  # Map node string ID to C code line number
        
        for node_id, node_data in nx_graph.nodes(data=True):
            node_type = node_data.get('type', 'ERROR')
            node_idx = self.vocab.get(node_type, self.vocab.get('ERROR', 0))
            x_list.append([node_idx])
            
            # Extract line number (0-indexed start_point tuple -> 1-indexed line number)
            start_point = node_data.get('start_point', (0, 0))
            node_to_line[node_id] = start_point[0] + 1
            
        x = torch.tensor(x_list, dtype=torch.long)
        
        node_to_int = {node_id: idx for idx, node_id in enumerate(nx_graph.nodes())}
        edge_index_list = []
        for u, v in nx_graph.edges():
            edge_index_list.append([node_to_int[u], node_to_int[v]])
            
        if edge_index_list:
            edge_index = torch.tensor(edge_index_list, dtype=torch.long).t().contiguous()
        else:
            edge_index = torch.empty((2, 0), dtype=torch.long)
            
        pyg_data = Data(x=x, edge_index=edge_index)
        
        # 3. Predict nodes using GNN
        with torch.no_grad():
            pyg_data = pyg_data.to(self.device)
            out = self.gnn(pyg_data)
            predictions = out.argmax(dim=-1).cpu().tolist()
            
        # 4. Integrate Static Detector violations for Double-Verification / Hybrid Fusion
        static_violations = self.detector.run_all_rules(nx_graph)
        
        # 5. Formulate contextual remediation templates for detected violations
        diagnoses = []
        nx_nodes_list = list(nx_graph.nodes(data=True))
        
        # Collect unique violation points: set of (line_num, rule_name, node_type_string)
        unique_violations = set()
        
        # A. Collect from GNN predictions
        for idx, pred_class in enumerate(predictions):
            if pred_class > 0:  # Class 1: Rule 15.6/Rule 5-2-4, Class 2: Rule 21.3
                node_id, node_data = nx_nodes_list[idx]
                line_num = node_to_line[node_id]
                node_type = node_data.get('type')
                
                if node_type == 'cast_expression':
                    rule_name = "Rule 5-2-4"
                else:
                    rule_name = "Rule 15.6" if pred_class == 1 else "Rule 21.3"
                unique_violations.add((line_num, rule_name, node_type))
                
        # B. Collect from Static Detector (Double-Check)
        for v in static_violations:
            line_num = v['line']
            rule_name = v['rule']
            node_id = v.get('node_id')
            node_type = nx_graph.nodes[node_id].get('type') if node_id is not None else 'unknown'
            unique_violations.add((line_num, rule_name, node_type))
            
        # C. Generate remediation proposals for all unified violations
        for line_num, rule_name, node_type in sorted(unique_violations):
            context_info = self.extractor.extract_context(c_file_path, line_num, rule_name)
            if not context_info:
                continue
                
            remediation_suggestion = ""
            if rule_name == "Rule 15.6":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Enclose conditional branch inside braces {{ }}\n"
                    f"if (/* condition */) {{\n"
                    f"    {context_info['target_line_code']}\n"
                    f"}}"
                )
            elif rule_name == "Rule 21.3":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Banned dynamic memory allocation: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Replace with statically allocated global buffers to avoid heap exhaustion."
                )
            elif rule_name == "Rule 5-2-4":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Banned C-style cast: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Use C++ explicit cast (e.g., static_cast<type>(val))."
                )
            elif rule_name == "Rule 17.7":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Ignored return value: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Assign to a status variable or check return value of the function call."
                )
            elif rule_name == "Rule 21.8":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Banned control function: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Replace with return states or controlled error handler logic."
                )
            elif rule_name == "Rule 15.7":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Missing terminal else block: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Add a final else block to ensure all logical paths are handled."
                )
            elif rule_name == "Rule 12.1":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Ambiguous precedence: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Wrap expressions inside parentheses to make precedence explicit."
                )
            elif rule_name == "Rule 2.2":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Dead code detected: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Remove unused empty statement or expression statement without side effects."
                )
            elif rule_name == "Rule 15.5":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Multiple return points: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Refactor this function to have only a single exit return statement at the end."
                )
            elif rule_name == "Rule 20.7":
                remediation_suggestion = (
                    f"// [AI Remediation Proposal for {rule_name}]\n"
                    f"// Macro argument not enclosed: '{context_info['target_line_code']}'\n"
                    f"// Suggestion: Enclose macro arguments in parentheses: e.g., #define ADD(x) ((x) + 1)"
                )
                
            diagnoses.append({
                'line': line_num,
                'rule': rule_name,
                'node_type': node_type,
                'target_code': context_info['target_line_code'],
                'prompt': context_info['prompt'],
                'remediation': remediation_suggestion
            })
                
        return diagnoses

def main():
    # Execute a test run on sample violation
    c_sample = 'tests/sample_codes/rule_15_6_violation.c'
    if not os.path.exists(c_sample):
        print(f"Sample file {c_sample} not found. Run from root directory.")
        return
        
    try:
        pipeline = E2EInferencePipeline()
        violations = pipeline.run_pipeline(c_sample)
        
        print(f"\n⚡ E2E Pipeline Results for: {c_sample}")
        print(f"Detected violations count: {len(violations)}\n")
        
        for idx, item in enumerate(violations):
            print(f"--- [Violation {idx+1}] Line {item['line']} ({item['rule']}) ---")
            print("Target Code:", item['target_code'])
            print("\nGenerated Prompt:\n", item['prompt'])
            print("\nSuggested Patch:\n", item['remediation'])
            print("-" * 50)
            
    except Exception as e:
        print("Error running E2E pipeline:", e)

if __name__ == "__main__":
    main()
