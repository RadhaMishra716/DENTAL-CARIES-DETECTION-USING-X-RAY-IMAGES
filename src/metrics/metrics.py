"""Segmentation metrics for Dental Caries Segmentation.

All metrics are computed **per image** from confusion counts over *valid*
pixels only (pixels outside the valid mask are ignored entirely: they are not
counted as true negatives).

Conventions (stated so reports can quote them):
* Dice / IoU when an image has no lesion and no prediction: 1.0 (correct
  negative). When either side is non-empty the usual formula applies.
* Precision when nothing is predicted: undefined (NaN), excluded from the mean.
* Recall when the image has no lesion: undefined (NaN), excluded from the mean.
* Reported means are per-image means (``nanmean``). Pooled ("micro") Dice over
  all pixels of the split is reported separately.
"""

from __future__ import annotations

from typing import Dict, List, Optional

import cv2
import numpy as np
import torch

NAN = float("nan")


def _to_probs(x: torch.Tensor, from_logits: Optional[bool]) -> torch.Tensor:
    if from_logits is None:  # backwards-compatible guess; prefer passing it explicitly
        from_logits = bool((x < 0).any() or (x > 1).any())
    return torch.sigmoid(x.float()) if from_logits else x.float()


@torch.no_grad()
def confusion_counts(
    probs: torch.Tensor,
    targets: torch.Tensor,
    valid: Optional[torch.Tensor] = None,
    threshold: float = 0.5,
) -> torch.Tensor:
    """Per-image [tp, fp, fn, tn, n_valid] over valid pixels. Shape (B, 5)."""
    if probs.ndim == 3:
        probs, targets = probs[None], targets[None]
        valid = valid[None] if valid is not None else None
    pred = (probs > threshold).float()
    tgt = (targets > 0.5).float()
    v = torch.ones_like(tgt) if valid is None else (valid > 0.5).float()
    dims = tuple(range(1, pred.ndim))
    tp = (pred * tgt * v).sum(dims)
    fp = (pred * (1 - tgt) * v).sum(dims)
    fn = ((1 - pred) * tgt * v).sum(dims)
    tn = ((1 - pred) * (1 - tgt) * v).sum(dims)
    return torch.stack([tp, fp, fn, tn, v.sum(dims)], dim=1).double().cpu()


def metrics_from_counts(tp: float, fp: float, fn: float, tn: float) -> Dict[str, float]:
    dice_den = 2 * tp + fp + fn
    iou_den = tp + fp + fn
    return {
        "dice": 1.0 if dice_den == 0 else 2 * tp / dice_den,
        "iou": 1.0 if iou_den == 0 else tp / iou_den,
        "precision": NAN if tp + fp == 0 else tp / (tp + fp),
        "recall": NAN if tp + fn == 0 else tp / (tp + fn),
        "specificity": NAN if tn + fp == 0 else tn / (tn + fp),
    }


def lesion_level_counts(pred: np.ndarray, gt: np.ndarray, valid: Optional[np.ndarray] = None,
                        min_area: int = 1) -> Dict[str, int]:
    """Connected-component detection counts for one image.

    A ground-truth lesion counts as detected if any predicted pixel overlaps it.
    A predicted region with no overlap with any lesion is a false-positive region.
    """
    pred = (pred > 0).astype(np.uint8)
    gt = (gt > 0).astype(np.uint8)
    if valid is not None:
        pred = pred * (valid > 0)
        gt = gt * (valid > 0)
    n_gt, gt_lab, gt_stats, _ = cv2.connectedComponentsWithStats(gt.astype(np.uint8))
    n_pr, pr_lab, pr_stats, _ = cv2.connectedComponentsWithStats(pred.astype(np.uint8))
    gt_ids = [i for i in range(1, n_gt) if gt_stats[i, cv2.CC_STAT_AREA] >= min_area]
    pr_ids = [i for i in range(1, n_pr) if pr_stats[i, cv2.CC_STAT_AREA] >= min_area]
    detected = sum(1 for i in gt_ids if pred[gt_lab == i].any())
    fp_regions = sum(1 for j in pr_ids if not gt[pr_lab == j].any())
    return {"n_lesions": len(gt_ids), "n_detected": detected, "n_pred_regions": len(pr_ids),
            "n_fp_regions": fp_regions}


# ---------------------------------------------------------------------------
# Backwards-compatible single-number helpers (batch pooled)
# ---------------------------------------------------------------------------


def _pooled(logits_or_probs, targets, valid, threshold, from_logits):
    c = confusion_counts(_to_probs(logits_or_probs, from_logits), targets, valid, threshold).sum(0)
    if valid is not None and c[4] == 0:
        return None
    return metrics_from_counts(*[float(x) for x in c[:4]])


def dice_coefficient(logits_or_probs, targets, valid=None, threshold=0.5, eps=1e-7, from_logits=None):
    m = _pooled(logits_or_probs, targets, valid, threshold, from_logits)
    return None if m is None else m["dice"]


def iou_score(logits_or_probs, targets, valid=None, threshold=0.5, eps=1e-7, from_logits=None):
    m = _pooled(logits_or_probs, targets, valid, threshold, from_logits)
    return None if m is None else m["iou"]


def precision_recall_specificity(logits_or_probs, targets, valid=None, threshold=0.5, eps=1e-7,
                                 from_logits=None):
    m = _pooled(logits_or_probs, targets, valid, threshold, from_logits)
    if m is None:
        return None
    return {k: m[k] for k in ("precision", "recall", "specificity")}


# ---------------------------------------------------------------------------
# Epoch accumulator
# ---------------------------------------------------------------------------


class MetricTracker:
    """Accumulates per-image confusion counts and batch losses.

    ``update_batch(loss, logits, targets, valid)`` once per batch; then
    ``get_averages()`` returns per-image means plus pooled Dice.
    Images with zero valid pixels are skipped and counted in ``n_skipped``.
    """

    def __init__(self, threshold: float = 0.5):
        self.threshold = threshold
        self.loss_sum = 0.0
        self.loss_n = 0
        self.per_image: List[Dict[str, float]] = []
        self.pooled = np.zeros(4)
        self.n_skipped = 0

    def update_batch(self, loss: Optional[float], logits: torch.Tensor, targets: torch.Tensor,
                     valid: Optional[torch.Tensor] = None) -> None:
        if loss is not None:
            self.loss_sum += float(loss) * logits.shape[0]
            self.loss_n += logits.shape[0]
        counts = confusion_counts(torch.sigmoid(logits.float()), targets, valid, self.threshold)
        for row in counts.numpy():
            if row[4] == 0:
                self.n_skipped += 1
                continue
            m = metrics_from_counts(*row[:4])
            m["has_lesion"] = float(row[0] + row[2] > 0)
            self.per_image.append(m)
            self.pooled += row[:4]

    # Old API kept so external notebooks do not break.
    def update(self, metrics: Dict[str, float], n: int = 1) -> None:
        self.per_image.append({k: metrics.get(k, NAN) for k in ("dice", "iou", "precision", "recall",
                                                                  "specificity")})
        if "loss" in metrics:
            self.loss_sum += metrics["loss"] * max(n, 1)
            self.loss_n += max(n, 1)

    def get_averages(self) -> Dict[str, float]:
        out: Dict[str, float] = {"loss": self.loss_sum / self.loss_n if self.loss_n else NAN}
        for k in ("dice", "iou", "precision", "recall", "specificity"):
            vals = np.array([m[k] for m in self.per_image], dtype=float)
            out[k] = float(np.nanmean(vals)) if vals.size and not np.all(np.isnan(vals)) else NAN
        tp, fp, fn, tn = self.pooled
        out["pooled_dice"] = metrics_from_counts(tp, fp, fn, tn)["dice"] if self.per_image else NAN
        les = [m["dice"] for m in self.per_image if m.get("has_lesion", 1.0) > 0]
        out["dice_lesion_images"] = float(np.mean(les)) if les else NAN
        out["n_images"] = len(self.per_image)
        out["n_skipped"] = self.n_skipped
        # legacy aliases
        for k in ("loss", "dice", "iou", "precision", "recall", "specificity"):
            out[f"mean_{k}"] = out[k]
        return out
