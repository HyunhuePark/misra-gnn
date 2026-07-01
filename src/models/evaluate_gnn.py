import os
import sys
import json
import torch
from torch_geometric.loader import DataLoader
import random

# Add root path to import custom packages
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.gnn import MISRAGNN
from src.models.train_gnn import load_dataset

def calculate_confusion_matrix(model, loader, device, num_classes=3):
    """
    Calculate class-wise True Positives, False Positives, False Negatives, True Negatives.
    """
    model.eval()
    
    # Initialize matrix
    # rows: true classes, cols: predicted classes
    confusion = torch.zeros((num_classes, num_classes), dtype=torch.long)
    
    with torch.no_grad():
        for batch in loader:
            batch = batch.to(device)
            out = model(batch)
            pred = out.argmax(dim=-1)
            
            for t, p in zip(batch.y.tolist(), pred.tolist()):
                if t < num_classes and p < num_classes:
                    confusion[t, p] += 1
                    
    return confusion

def compute_metrics(confusion):
    """
    Compute Precision, Recall, F1-score, and False Positive Rate for violation classes.
    Class 0: Compliant (Normal)
    Class 1: Rule 15.6 Violation (Braces)
    Class 2: Rule 21.3 Violation (Malloc)
    """
    num_classes = confusion.shape[0]
    metrics = {}
    
    # Calculate for each class
    for c in range(num_classes):
        tp = confusion[c, c].item()
        
        # Sum of col c minus tp
        fp = (confusion[:, c].sum() - tp).item()
        
        # Sum of row c minus tp
        fn = (confusion[c, :].sum() - tp).item()
        
        # Sum of everything minus tp, fp, fn
        tn = (confusion.sum() - tp - fp - fn).item()
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        fpr = fp / (fp + tn) if (fp + tn) > 0 else 0.0 # False Positive Rate (오탐률)
        
        metrics[c] = {
            'TP': tp, 'FP': fp, 'FN': fn, 'TN': tn,
            'Precision': precision,
            'Recall': recall,
            'F1-Score': f1,
            'FPR': fpr
        }
    return metrics

def print_performance_table(model_name, metrics):
    print(f"\n[Evaluation] Performance Summary: {model_name}")
    print("=" * 75)
    print(f"{'Class (Rule)':<25} | {'Precision':<10} | {'Recall (미탐방지)':<16} | {'F1-Score':<10} | {'FPR (오탐률)':<10}")
    print("-" * 75)
    
    class_labels = {
        0: "Normal (Compliant)",
        1: "Rule 15.6 (Missing Braces)",
        2: "Rule 21.3 (Malloc/Free)"
    }
    
    for c, label in class_labels.items():
        m = metrics[c]
        print(f"{label:<25} | {m['Precision']*100:8.2f}% | {m['Recall']*100:14.2f}% | {m['F1-Score']*100:8.2f}% | {m['FPR']*100:8.4f}%")
    print("=" * 75)

def main():
    processed_dir = 'data/processed'
    if not os.path.exists(processed_dir):
        print(f"Data directory {processed_dir} does not exist.")
        return
        
    dataset = load_dataset(processed_dir)
    if not dataset:
        return
        
    vocab_path = os.path.join(processed_dir, 'type_vocab.json')
    with open(vocab_path, 'r', encoding='utf-8') as f:
        vocab = json.load(f)
    vocab_size = len(vocab)
    
    # Shuffle and split using the same seed for validation fairness
    random.seed(42)
    random.shuffle(dataset)
    split_idx = int(len(dataset) * 0.8)
    val_set = dataset[split_idx:]
    val_loader = DataLoader(val_set, batch_size=4, shuffle=False)
    
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    
    # 1. Evaluate baseline Weighted CE Model
    baseline_path = os.path.join(processed_dir, 'misra_gnn.pth')
    baseline_metrics = None
    if os.path.exists(baseline_path):
        model = MISRAGNN(vocab_size=vocab_size, num_classes=3).to(device)
        model.load_state_dict(torch.load(baseline_path, map_location=device, weights_only=False))
        confusion = calculate_confusion_matrix(model, val_loader, device)
        baseline_metrics = compute_metrics(confusion)
        print_performance_table("Baseline GNN (Weighted CE)", baseline_metrics)
        
    # 2. Evaluate Focal Loss Model
    focal_path = os.path.join(processed_dir, 'misra_gnn_focal.pth')
    focal_metrics = None
    if os.path.exists(focal_path):
        model = MISRAGNN(vocab_size=vocab_size, num_classes=3).to(device)
        model.load_state_dict(torch.load(focal_path, map_location=device, weights_only=False))
        confusion = calculate_confusion_matrix(model, val_loader, device)
        focal_metrics = compute_metrics(confusion)
        print_performance_table("Optimized GNN (Focal Loss)", focal_metrics)
        
    # 3. Export benchmark results
    report_data = {
        'baseline_weighted_ce': baseline_metrics,
        'optimized_focal_loss': focal_metrics
    }
    
    report_path = os.path.join(processed_dir, 'gnn_evaluation_report.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=4)
    print(f"\nSuccessfully generated benchmark comparison report at: {report_path}")

if __name__ == "__main__":
    main()
