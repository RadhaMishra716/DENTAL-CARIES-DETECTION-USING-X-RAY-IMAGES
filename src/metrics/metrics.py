"""Evaluation metrics for Dental Caries Segmentation."""

from typing import Dict, Any, Optional, List
import torch
import numpy as np


class MetricTracker:
    """Tracks metrics per-image and computes epoch-level averages.

    Images are only counted if they have at least one valid pixel (n_valid > 0).
    The tracker accumulates loss, dice, iou, precision, recall, specificity per image,
    weighted by the number of valid pixels.
    """

    def __init__(self):
        self.losses: List[float] = []
        self.dices: List[float] = []
        self.iouss: List[float] = []
        self.precisions: List[float] = []
        self.recalls: List[float] = []
        self.specificities: List[float] = []
        self.n_tracks: int = 0  # total valid-pixel count across tracked images

    def update(self, metrics: Dict[str, float], n: int = 0) -> None:
        """Update tracker with per-image metrics.

        Args:
            metrics: Dict with keys "loss", "dice", "iou", "precision", "recall", "specificity".
            n: Number of valid pixels contributing to these metrics (used for weighting).
                If n > 0, the metrics are weighted by n; otherwise equally.
        """
        self.losses.append(metrics.get("loss", 0.0) * max(n, 1))
        self.dices.append(metrics.get("dice", 0.0) * max(n, 1))
        self.iouss.append(metrics.get("iou", 0.0) * max(n, 1))
        self.precisions.append(metrics.get("precision", 0.0) * max(n, 1))
        self.recalls.append(metrics.get("recall", 0.0) * max(n, 1))
        self.specificities.append(metrics.get("specificity", 0.0) * max(n, 1))
        self.n_tracks += max(n, 1)

    def get_averages(self) -> Dict[str, float]:
        """Return mean metrics across all tracked images."""
        if self.n_tracks == 0:
            return {
                "mean_loss": 0.0,
                "mean_dice": 0.0,
                "mean_iou": 0.0,
                "mean_precision": 0.0,
                "mean_recall": 0.0,
                "mean_specificity": 0.0,
            }
        return {
            "mean_loss": float(sum(self.losses)) / float(self.n_tracks),
            "mean_dice": float(sum(self.dices)) / float(self.n_tracks),
            "mean_iou": float(sum(self.iouss)) / float(self.n_tracks),
            "mean_precision": float(sum(self.precisions)) / float(self.n_tracks),
            "mean_recall": float(sum(self.recalls)) / float(self.n_tracks),
            "mean_specificity": float(sum(self.specificities)) / float(self.n_tracks),
        }


def dice_coefficient(
    logits_or_probs: torch.Tensor,
    targets: torch.Tensor,
    valid: Optional[torch.Tensor] = None,
    threshold: float = 0.5,
    eps: float = 1e-7,
) -> Optional[float]:
    """Compute binary Dice coefficient (F1 Score) only over valid pixels.

    Dice = 2 * |P ∩ G| / (|P| + |G|)

    Args:
        logits_or_probs: Predicted logits or probabilities.
        targets: Ground-truth binary mask.
        valid: Binary mask (same shape) where 1 = pixel may supervise, 0 = excluded.
               If None, computes Dice over all pixels (original behavior).
        threshold: Threshold for binarizing predictions/probs.
        eps: Small epsilon for numerical stability.

    Returns:
        Dice coefficient float, or None if no valid pixels (caller should exclude
        from aggregation). If valid pixels exist but all targets are 0, returns 0.0
        (strong negative supervision).
    """
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs

        preds = (probs > threshold).float()
        targets = (targets > 0.5).float()

        if valid is not None:
            valid = valid.float()
            n_valid = valid.sum().item()

            if n_valid == 0:
                return None  # No valid pixels; caller should exclude from aggregation

            pred_v = preds * valid
            target_v = targets * valid

            intersection = (pred_v * target_v).sum().item()
            total = pred_v.sum().item() + target_v.sum().item()

            if total == 0:
                # Valid pixels exist but all targets are 0 → strong negative supervision
                return 0.0

            return float((2.0 * intersection + eps) / (total + eps))
        else:
            # Original behavior: compute over all pixels
            intersection = (preds * targets).sum().item()
            total = preds.sum().item() + targets.sum().item()

            if total == 0:
                return 1.0  # Empty ground truth and empty prediction
            return float((2.0 * intersection + eps) / (total + eps))


def iou_score(
    logits_or_probs: torch.Tensor,
    targets: torch.Tensor,
    valid: Optional[torch.Tensor] = None,
    threshold: float = 0.5,
    eps: float = 1e-7,
) -> Optional[float]:
    """Compute Intersection over Union (Jaccard Index) only over valid pixels.

    IoU = |P ∩ G| / |P ∪ G|

    Args:
        logits_or_probs: Predicted logits or probabilities.
        targets: Ground-truth binary mask.
        valid: Binary mask (same shape) where 1 = pixel may supervise, 0 = excluded.
               If None, computes IoU over all pixels (original behavior).
        threshold: Threshold for binarizing predictions/probs.
        eps: Small epsilon for numerical stability.

    Returns:
        IoU float, or None if no valid pixels (caller should exclude from aggregation).
        If valid pixels exist but union is 0, returns 0.0.
    """
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs

        preds = (probs > threshold).float()

        if valid is not None:
            valid = valid.float()
            n_valid = valid.sum().item()

            if n_valid == 0:
                return None  # No valid pixels; caller should exclude from aggregation

            pred_v = preds * valid
            target_v = targets * valid

            intersection = (pred_v * target_v).sum().item()
            union = pred_v.sum().item() + target_v.sum().item() - intersection

            if union == 0:
                return 0.0  # Valid pixels exist but union is 0
            return float((intersection + eps) / (union + eps))
        else:
            # Original behavior: compute over all pixels
            intersection = (preds * targets).sum().item()
            union = preds.sum().item() + targets.sum().item() - intersection

            if union == 0:
                return 1.0
            return float((intersection + eps) / (union + eps))


def precision_recall_specificity(
    logits_or_probs: torch.Tensor,
    targets: torch.Tensor,
    valid: Optional[torch.Tensor] = None,
    threshold: float = 0.5,
    eps: float = 1e-7,
) -> Optional[Dict[str, float]]:
    """Compute Precision, Recall (Sensitivity), and Specificity only over valid pixels.

    Args:
        logits_or_probs: Predicted logits or probabilities.
        targets: Ground-truth binary mask.
        valid: Binary mask (same shape) where 1 = pixel may supervise, 0 = excluded.
               If None, computes metrics over all pixels (original behavior).
        threshold: Threshold for binarizing predictions/probs.
        eps: Small epsilon for numerical stability.

    Returns:
        Dict with 'precision', 'recall', 'specificity' keys, or None if no valid
        pixels (caller should exclude from aggregation). Accuracy is not included
        in the returned dict when valid is provided, as it is not meaningful with
        the valid-mask filtering.
    """
    with torch.no_grad():
        if (logits_or_probs < 0).any() or (logits_or_probs > 1).any():
            probs = torch.sigmoid(logits_or_probs)
        else:
            probs = logits_or_probs

        preds = (probs > threshold).float()

        if valid is not None:
            valid = valid.float()
            n_valid = valid.sum().item()

            if n_valid == 0:
                return None  # No valid pixels; caller should exclude from aggregation

            pred_v = preds * valid
            target_v = targets * valid

            tp = (pred_v * target_v).sum().item()
            fp = (pred_v * (1.0 - target_v)).sum().item()
            fn = ((1.0 - pred_v) * target_v).sum().item()
            tn = ((1.0 - pred_v) * (1.0 - target_v)).sum().item()

            precision = float((tp + eps) / (tp + fp + eps))
            recall = float((tp + eps) / (tp + fn + eps))
            specificity = float((tn + eps) / (tn + fp + eps))

            return {
                "precision": precision,
                "recall": recall,
                "specificity": specificity,
            }
        else:
            # Original behavior: compute over all pixels
            tp = (preds * targets).sum().item()
            fp = (preds * (1.0 - targets)).sum().item()
            fn = ((1.0 - preds) * targets).sum().item()
            tn = ((1.0 - preds) * (1.0 - targets)).sum().item()

            precision = float((tp + eps) / (tp + fp + eps))
            recall = float((tp + eps) / (tp + fn + eps))
            specificity = float((tn + eps) / (tn + fp + eps))
            accuracy = float((tp + tn) / (tp + tn + fp + fn + eps))

            return {
                "precision": precision,
                "recall": recall,
                "specificity": specificity,
                "accuracy": accuracy,
            }