import torch
import torch.nn.functional as F
from torch_geometric.nn import GATConv

class MISRAGNN(torch.nn.Module):
    def __init__(self, vocab_size, embedding_dim=64, hidden_dim=64, num_classes=3):
        """
        GNN-based MISRA rule violation detector (The Inspector).
        Uses Graph Attention Networks (GAT) to propagate AST node context.
        """
        super(MISRAGNN, self).__init__()
        
        # 1. Node type embedding layer (converts integer node type to dense vector)
        self.embedding = torch.nn.Embedding(vocab_size, embedding_dim)
        
        # 2. Graph Attention Network layers
        # GATConv(in_channels, out_channels, heads)
        # Using 4 heads for the first layer to learn multi-aspect representations
        self.conv1 = GATConv(embedding_dim, hidden_dim, heads=4, concat=True)
        self.conv2 = GATConv(hidden_dim * 4, hidden_dim, heads=1, concat=False)
        
        # 3. Node classification output layer
        self.classifier = torch.nn.Linear(hidden_dim, num_classes)
        
    def forward(self, data):
        """
        Forward pass for node-level classification.
        Input: PyG Data object containing x (nodes) and edge_index (adjacency)
        Output: log-probabilities for each node [num_nodes, num_classes]
        """
        x, edge_index = data.x, data.edge_index
        
        # Ensure node features are 1D for the embedding layer
        if x.dim() > 1 and x.size(1) == 1:
            x = x.squeeze(-1)
            
        # 1. Vector Embedding
        h = self.embedding(x)  # Shape: [num_nodes, embedding_dim]
        
        # 2. Graph Message Passing Layer 1
        h = self.conv1(h, edge_index)
        h = F.relu(h)
        h = F.dropout(h, p=0.2, training=self.training)
        
        # 3. Graph Message Passing Layer 2
        h = self.conv2(h, edge_index)
        h = F.relu(h)
        
        # 4. Dense Classification
        out = self.classifier(h)  # Shape: [num_nodes, num_classes]
        
        return F.log_softmax(out, dim=-1)

def main():
    # Quick shape check
    # Generate mock PyG graph data
    from torch_geometric.data import Data
    
    mock_x = torch.randint(0, 50, (10, 1))  # 10 nodes, vocabulary size 50
    mock_edge_index = torch.tensor([
        [0, 1, 2, 3, 4, 5, 6, 7, 8],
        [1, 2, 3, 4, 5, 6, 7, 8, 9]
    ], dtype=torch.long)
    
    data = Data(x=mock_x, edge_index=mock_edge_index)
    
    model = MISRAGNN(vocab_size=50, num_classes=3)
    model.eval()
    
    with torch.no_grad():
        out = model(data)
    print("Mock Input Nodes Shape:", mock_x.shape)
    print("GNN Prediction Output Shape:", out.shape)
    print("Log Softmax values (first node):", out[0])

if __name__ == "__main__":
    main()
