import os
import sys
import torch
import pytest

# Add src to python path
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.gnn import MISRAGNN

def test_gnn_model_dimensions():
    # 1. Instantiate the GNN model
    # Assume vocabulary size is 100 and output classes are 3 (0: Compliant, 1: 15.6, 2: 21.3)
    model = MISRAGNN(vocab_size=100, num_classes=3)
    assert model is not None
    
    # 2. Load one of the preprocessed C graph files dynamically
    processed_dir = os.path.join(os.path.dirname(__file__), '../../data/processed')
    pt_files = [f for f in os.listdir(processed_dir) if f.endswith('.pt')]
    assert len(pt_files) > 0, "No preprocessed graphs found. Run dataset.py first."
    
    processed_file = os.path.join(processed_dir, pt_files[0])
    data = torch.load(processed_file, weights_only=False)
    assert data is not None
    
    # 3. Perform a forward pass check
    model.eval()
    with torch.no_grad():
        out = model(data)
        
    num_nodes = data.x.shape[0]
    
    # Check that output matrix size matches [num_nodes, num_classes]
    assert out.shape == (num_nodes, 3)
    
    # Check log-softmax validity (values should be <= 0)
    assert torch.all(out <= 0.05).item()
