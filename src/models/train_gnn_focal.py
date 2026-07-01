import os
import sys
import json
import torch
import torch.nn.functional as F
from torch_geometric.loader import DataLoader
import random

# Add root path to import custom packages
sys.path.append(os.path.join(os.path.dirname(__file__), '../../'))
from src.models.gnn import MISRAGNN
from src.models.losses import FocalLoss
from src.models.train_gnn import load_dataset, calculate_class_weights, evaluate

def train_focal(model, loader, optimizer, device, focal_loss_fn):
    model.train()
    total_loss = 0
    total_nodes = 0
    correct = 0
    
    for batch in loader:
        batch = batch.to(device)
        optimizer.zero_grad()
        
        # Forward pass (outputs log probabilities from log_softmax)
        out = model(batch)
        
        # Calculate focal loss
        loss = focal_loss_fn(out, batch.y)
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item() * batch.num_nodes
        total_nodes += batch.num_nodes
        
        pred = out.argmax(dim=-1)
        correct += pred.eq(batch.y).sum().item()
        
    return total_loss / total_nodes, correct / total_nodes

def main():
    processed_dir = 'data/processed'
    if not os.path.exists(processed_dir):
        print(f"Data directory {processed_dir} does not exist. Run dataset.py first.")
        return
        
    # 1. Load data
    dataset = load_dataset(processed_dir)
    print(f"Loaded {len(dataset)} graphs for Focal Loss training.")
    
    if not dataset:
        return
        
    # Load vocabulary size
    vocab_path = os.path.join(processed_dir, 'type_vocab.json')
    with open(vocab_path, 'r', encoding='utf-8') as f:
        vocab = json.load(f)
    vocab_size = len(vocab)
    
    # 2. Shuffle and Split dataset (80% Train, 20% Val)
    random.seed(42)
    random.shuffle(dataset)
    split_idx = int(len(dataset) * 0.8)
    train_set = dataset[:split_idx]
    val_set = dataset[split_idx:]
    
    train_loader = DataLoader(train_set, batch_size=4, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=4, shuffle=False)
    
    # 3. Calculate class weights for alpha
    class_weights = calculate_class_weights(train_set, num_classes=3)
    print(f"Focal Loss Alpha Weights: {class_weights.tolist()}")
    
    # 4. Initialize model, optimizer, and Focal Loss
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Training GNN with Focal Loss on: {device}")
    
    model = MISRAGNN(vocab_size=vocab_size, num_classes=3).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
    
    # Focal loss with alpha weighting and gamma=2.0
    focal_loss_fn = FocalLoss(alpha=class_weights, gamma=2.0)
    
    # 5. Training Loop
    epochs = 10
    print("\n--- Training GNN Model with Focal Loss ---")
    for epoch in range(1, epochs + 1):
        loss, train_acc = train_focal(model, train_loader, optimizer, device, focal_loss_fn)
        val_acc = evaluate(model, val_loader, device)
        print(f"Epoch {epoch:02d} | Focal Loss: {loss:.4f} | Train Acc: {train_acc*100:.2f}% | Val Acc: {val_acc*100:.2f}%")
        
    # 6. Save model weights
    save_path = os.path.join(processed_dir, 'misra_gnn_focal.pth')
    torch.save(model.state_dict(), save_path)
    print(f"\nFocal Loss training finished successfully!")
    print(f"Saved optimized GNN weights to: {save_path}")

if __name__ == "__main__":
    main()
