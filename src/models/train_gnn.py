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

def load_dataset(processed_dir):
    """
    Load all processed .pt graph files into a dataset list.
    """
    dataset = []
    pt_files = [f for f in os.listdir(processed_dir) if f.endswith('.pt')]
    for f in pt_files:
        file_path = os.path.join(processed_dir, f)
        data = torch.load(file_path, weights_only=False)
        dataset.append(data)
    return dataset

def calculate_class_weights(dataset, num_classes=3):
    """
    Compute inverse frequency class weights to combat severe class imbalance.
    """
    counts = [0] * num_classes
    for data in dataset:
        for label in data.y.tolist():
            if label < num_classes:
                counts[label] += 1
                
    total = sum(counts)
    weights = []
    for c in counts:
        if c > 0:
            # Inverse frequency weight
            weights.append(total / (num_classes * c))
        else:
            weights.append(1.0)
            
    return torch.tensor(weights, dtype=torch.float)

def train(model, loader, optimizer, device, class_weights):
    model.train()
    total_loss = 0
    total_nodes = 0
    correct = 0
    
    for batch in loader:
        batch = batch.to(device)
        optimizer.zero_grad()
        
        # Forward pass
        out = model(batch)
        
        # Calculate loss with class weights
        loss = F.nll_loss(out, batch.y, weight=class_weights.to(device))
        loss.backward()
        optimizer.step()
        
        total_loss += loss.item() * batch.num_nodes
        total_nodes += batch.num_nodes
        
        # Accuracy metric
        pred = out.argmax(dim=-1)
        correct += pred.eq(batch.y).sum().item()
        
    return total_loss / total_nodes, correct / total_nodes

@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    correct = 0
    total_nodes = 0
    
    for batch in loader:
        batch = batch.to(device)
        out = model(batch)
        pred = out.argmax(dim=-1)
        correct += pred.eq(batch.y).sum().item()
        total_nodes += batch.num_nodes
        
    return correct / total_nodes

def main():
    processed_dir = 'data/processed'
    if not os.path.exists(processed_dir):
        print(f"Data directory {processed_dir} does not exist. Run dataset.py first.")
        return
        
    # 1. Load data
    dataset = load_dataset(processed_dir)
    print(f"Loaded {len(dataset)} graphs for training.")
    
    if not dataset:
        print("Dataset is empty. Cannot train.")
        return
        
    # Load vocabulary to get vocabulary size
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
    
    # Create PyG DataLoaders
    train_loader = DataLoader(train_set, batch_size=4, shuffle=True)
    val_loader = DataLoader(val_set, batch_size=4, shuffle=False)
    
    # 3. Calculate class weights for loss balancing
    class_weights = calculate_class_weights(train_set, num_classes=3)
    print(f"Balanced Class Weights: {class_weights.tolist()}")
    
    # 4. Initialize model, optimizer
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"Training on device: {device}")
    
    model = MISRAGNN(vocab_size=vocab_size, num_classes=3).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
    
    # 5. Training Loop
    epochs = 10  # Training for 10 epochs as a fast baseline demonstration
    print("\n--- Training GNN Model ---")
    for epoch in range(1, epochs + 1):
        loss, train_acc = train(model, train_loader, optimizer, device, class_weights)
        val_acc = evaluate(model, val_loader, device)
        print(f"Epoch {epoch:02d} | Loss: {loss:.4f} | Train Acc: {train_acc*100:.2f}% | Val Acc: {val_acc*100:.2f}%")
        
    # 6. Save model weights
    save_path = os.path.join(processed_dir, 'misra_gnn.pth')
    torch.save(model.state_dict(), save_path)
    print(f"\nModel training finished successfully!")
    print(f"Saved GNN weights to: {save_path}")

if __name__ == "__main__":
    main()
