import os
import sys
import torch
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.losses import FocalLoss
from src.models.evaluate_gnn import compute_metrics
from src.models.train_transformer import generate_synthetic_remediation_pairs

def test_focal_loss_computation():
    # Verify focal loss handles forward calculation without throwing errors
    loss_fn = FocalLoss(gamma=2.0)
    
    # Mock inputs: batch size 2, 3 classes (Log Softmax representation)
    inputs = torch.log(torch.tensor([
        [0.1, 0.8, 0.1],
        [0.2, 0.2, 0.6]
    ], dtype=torch.float))
    
    targets = torch.tensor([1, 2], dtype=torch.long)
    loss = loss_fn(inputs, targets)
    
    assert loss is not None
    assert loss.item() >= 0.0

def test_evaluation_metrics_computation():
    # Row: True classes (0, 1, 2)
    # Col: Predicted classes (0, 1, 2)
    confusion = torch.tensor([
        [8, 1, 0],  # Normal class: 8 correct, 1 predicted as class 1 (FP for class 1)
        [1, 2, 0],  # Rule 15.6 class: 1 predicted as class 0 (FN for class 1), 2 correct (TP)
        [0, 0, 0]
    ], dtype=torch.long)
    
    metrics = compute_metrics(confusion)
    
    # Class 1: Rule 15.6 Violation
    c1 = metrics[1]
    assert c1['TP'] == 2
    assert c1['FP'] == 1
    assert c1['FN'] == 1
    assert pytest.approx(c1['Precision'], 0.01) == 2.0 / 3.0
    assert pytest.approx(c1['Recall'], 0.01) == 2.0 / 3.0
    assert pytest.approx(c1['F1-Score'], 0.01) == 2.0 / 3.0

def test_transformer_data_generator():
    # Verify dataset generator formats source/target text pairs
    pairs = generate_synthetic_remediation_pairs()
    assert isinstance(pairs, list)
    assert len(pairs) > 0
    assert len(pairs[0]) == 2
    assert "[CLS]" in pairs[0][0]
    assert "[SEP]" in pairs[0][0]
