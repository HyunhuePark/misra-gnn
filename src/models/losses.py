import torch
import torch.nn as nn
import torch.nn.functional as F

class FocalLoss(nn.Module):
    def __init__(self, alpha=None, gamma=2.0, reduction='mean'):
        """
        Focal Loss for addressing class imbalance.
        FL(p_t) = -alpha * (1 - p_t)^gamma * log(p_t)
        
        Args:
            alpha (Tensor): A weights tensor of shape [num_classes] to balance positive/negative classes.
            gamma (float): Focusing parameter to scale down easy samples and focus on hard samples.
            reduction (str): 'none' | 'mean' | 'sum'
        """
        super(FocalLoss, self).__init__()
        self.alpha = alpha
        self.gamma = gamma
        self.reduction = reduction

    def forward(self, inputs, targets):
        """
        inputs: Log probabilities [N, num_classes] (from log_softmax)
        targets: Target class indices [N]
        """
        # Convert log probabilities back to probabilities
        probs = torch.exp(inputs)  # [N, num_classes]
        
        # Gather probabilities of target classes
        # probs.gather(1, targets.view(-1, 1)) extracts target-prob shape [N, 1]
        pt = probs.gather(1, targets.view(-1, 1)).squeeze(-1)
        logpt = inputs.gather(1, targets.view(-1, 1)).squeeze(-1)
        
        # Calculate focal weight: (1 - p_t)^gamma
        focal_weight = (1 - pt) ** self.gamma
        
        # Compute base loss
        loss = -logpt
        
        # Apply class balance factor alpha if provided
        if self.alpha is not None:
            # Map alpha to target device and select corresponding weights
            self.alpha = self.alpha.to(inputs.device)
            at = self.alpha.gather(0, targets)
            loss = at * loss
            
        # Combine focal weight and loss
        loss = focal_weight * loss
        
        # Reduce loss
        if self.reduction == 'mean':
            return loss.mean()
        elif self.reduction == 'sum':
            return loss.sum()
        else:
            return loss
