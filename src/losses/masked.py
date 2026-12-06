"""Valid-pixel-aware losses. Signature: ``loss(logits, target, valid)``.

``valid`` is a {0,1} tensor shaped like ``target``; pixels with 0 contribute
nothing. When every pixel is valid these reduce to the usual losses.
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def masked_bce_with_logits(logits, target, valid, pos_weight: float = 1.0) -> torch.Tensor:
    """Mean BCE over valid pixels (Approach A)."""
    valid = valid.float()
    pw = torch.tensor([pos_weight], device=logits.device) if pos_weight != 1.0 else None
    bce = F.binary_cross_entropy_with_logits(logits.float(), target.float(), reduction="none", pos_weight=pw)
    return (bce * valid).sum() / valid.sum().clamp_min(1.0)


def masked_soft_dice_loss(logits, target, valid, smooth: float = 1.0) -> torch.Tensor:
    """1 - soft Dice, computed per image over valid pixels, averaged over the batch."""
    probs = torch.sigmoid(logits.float()) * valid
    target = target.float() * valid
    dims = tuple(range(1, probs.ndim))
    inter = (probs * target).sum(dims)
    denom = probs.sum(dims) + target.sum(dims)
    return (1.0 - (2.0 * inter + smooth) / (denom + smooth)).mean()


def masked_focal_tversky_loss(logits, target, valid, alpha=0.3, beta=0.7, gamma=0.75, smooth=1.0):
    """Focal Tversky: beta > alpha penalises missed lesions more than false alarms."""
    probs = torch.sigmoid(logits.float()) * valid
    target = target.float() * valid
    dims = tuple(range(1, probs.ndim))
    tp = (probs * target).sum(dims)
    fp = (probs * (1 - target) * valid).sum(dims)
    fn = ((1 - probs) * target).sum(dims)
    tversky = (tp + smooth) / (tp + alpha * fp + beta * fn + smooth)
    return ((1 - tversky) ** gamma).mean()


class MaskedSegLoss(nn.Module):
    """Configurable combination used by ``src/train.py``.

    name: "bce" | "dice_bce" | "focal_tversky" | "focal_tversky_bce"
    """

    def __init__(self, name: str = "dice_bce", dice_weight: float = 0.5, bce_weight: float = 0.5,
                 pos_weight: float = 1.0):
        super().__init__()
        if name not in {"bce", "dice_bce", "focal_tversky", "focal_tversky_bce"}:
            raise ValueError(f"Unknown loss '{name}'")
        self.name = name
        self.dice_weight = dice_weight
        self.bce_weight = bce_weight
        self.pos_weight = pos_weight

    def forward(self, logits, target, valid=None):
        if valid is None:
            valid = torch.ones_like(target)
        bce = masked_bce_with_logits(logits, target, valid, self.pos_weight)
        if self.name == "bce":
            return bce
        if self.name == "dice_bce":
            return self.dice_weight * masked_soft_dice_loss(logits, target, valid) + self.bce_weight * bce
        ft = masked_focal_tversky_loss(logits, target, valid)
        if self.name == "focal_tversky":
            return ft
        return self.dice_weight * ft + self.bce_weight * bce
