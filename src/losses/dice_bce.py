"""Loss functions for Dental Caries Segmentation."""

import torch
import torch.nn as nn


class DiceLoss(nn.Module):
    """Soft Dice Loss for binary segmentation.

    Args:
        smooth: Smoothing constant to avoid division by zero.
        eps: Small epsilon for numerical stability.
    """

    def __init__(self, smooth: float = 1.0, eps: float = 1e-7):
        super().__init__()
        self.smooth = smooth
        self.eps = eps

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        """Calculate Dice Loss.

        Args:
            logits: Predicted logits of shape (B, 1, H, W).
            targets: Ground-truth binary mask of shape (B, 1, H, W) with values {0, 1}.

        Returns:
            Scalar Dice Loss in range [0, 1].
        """
        probs = torch.sigmoid(logits)

        # Flatten spatial dimensions per sample
        probs_flat = probs.view(probs.size(0), -1)
        targets_flat = targets.view(targets.size(0), -1)

        intersection = (probs_flat * targets_flat).sum(dim=1)
        denominator = probs_flat.sum(dim=1) + targets_flat.sum(dim=1)

        dice = (2.0 * intersection + self.smooth) / (denominator + self.smooth + self.eps)
        loss = 1.0 - dice
        return loss.mean()


class DiceBCELoss(nn.Module):
    """Combined Dice and Binary Cross-Entropy Loss with Logits.

    Loss = weight_dice * DiceLoss + weight_bce * BCEWithLogitsLoss

    Args:
        weight_dice: Multiplier for Dice loss component (default 0.5).
        weight_bce: Multiplier for BCE loss component (default 0.5).
        smooth: Smoothing constant for Dice loss.
        pos_weight: Optional positive class weighting for BCE.
    """

    def __init__(
        self,
        weight_dice: float = 0.5,
        weight_bce: float = 0.5,
        smooth: float = 1.0,
        pos_weight: float = 1.0,
    ):
        super().__init__()
        self.weight_dice = weight_dice
        self.weight_bce = weight_bce
        self.dice_loss = DiceLoss(smooth=smooth)

        pw_tensor = torch.tensor([pos_weight]) if pos_weight != 1.0 else None
        self.bce_loss = nn.BCEWithLogitsLoss(pos_weight=pw_tensor)

    def forward(self, logits: torch.Tensor, targets: torch.Tensor) -> torch.Tensor:
        bce = self.bce_loss(logits, targets)
        dice = self.dice_loss(logits, targets)
        return self.weight_dice * dice + self.weight_bce * bce
