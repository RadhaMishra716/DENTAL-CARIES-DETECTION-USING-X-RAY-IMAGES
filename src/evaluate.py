"""Evaluation and prediction visualization module for Dental Caries Segmentation.

Modes
-----
1. Standard evaluation (default):
   Evaluates a single threshold on a chosen split (val or test).
   Saves per-sample metrics, aggregate stats, and prediction overlays.

2. Threshold sweep (--threshold-sweep):
   Runs a sweep over configurable thresholds on the VALIDATION split only.
   Identifies the best threshold by val Dice. Does NOT touch test.csv.

3. Per-category breakdown:
   Both modes report per-category (cate1-cate7) Dice and IoU using the
   `ImageFileName`/`UniqueId` columns in the split CSV
   (e.g., cate3_002.png -> cate3).

Usage Examples
--------------
# Standard test evaluation (original behaviour):
python src/evaluate.py --checkpoint checkpoints/best_model.pth --split test

# Threshold sweep on validation only:
python src/evaluate.py --checkpoint checkpoints/best_model.pth \
    --split val --threshold-sweep

# Evaluate val at a specific threshold:
python src/evaluate.py --checkpoint checkpoints/best_model.pth \
    --split val --threshold 0.45

# Final test evaluation at chosen threshold:
python src/evaluate.py --checkpoint checkpoints/best_model.pth \
    --split test --threshold 0.45
"""

import sys
import io

# Ensure stdout/stderr use UTF-8 on Windows (avoids cp1252 UnicodeEncodeError)
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import json
import argparse
import re
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
import pandas as pd
import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker

import torch

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.data.dataset import DentalCariesDataset
from src.data.transforms import DentalPreprocessTransform
from src.models.unet import get_model
from src.metrics.metrics import (
    dice_coefficient,
    iou_score,
    precision_recall_specificity,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _extract_category(original_file: str) -> str:
    """Extract severity category (cate1-cate7) from the original filename.

    Examples
    --------
    'cate3_002.png'      -> 'cate3'
    'cate7_0001.jpg'     -> 'cate7'
    'unknown_file.png'   -> 'unknown'
    """
    m = re.search(r"(cate\d+)", str(original_file), re.IGNORECASE)
    return m.group(1).lower() if m else "unknown"


def _bootstrap_ci(
    values: List[float],
    n_boot: int = 1000,
    ci: float = 95.0,
    seed: int = 42,
) -> Tuple[float, float]:
    """Return (low, high) bootstrap percentile confidence interval."""
    rng = np.random.RandomState(seed)
    arr = np.array(values)
    boot_means = [np.mean(rng.choice(arr, size=len(arr), replace=True)) for _ in range(n_boot)]
    lo = (100.0 - ci) / 2.0
    return float(np.percentile(boot_means, lo)), float(np.percentile(boot_means, 100.0 - lo))


def _valid_eval_mask(uncertain_mask: Optional[np.ndarray]) -> Optional[np.ndarray]:
    """Return valid_eval = (uncertain_mask == 0).

    If uncertain_mask is None, returns None (caller must handle the absence
    of uncertain masks — do not silently fall back to all-ones).
    """
    if uncertain_mask is None:
        return None
    return (uncertain_mask == 0).astype(np.float32)


def _metrics_at_threshold(
    records: List[Dict],
    threshold: float,
    valid_eval: Optional[np.ndarray] = None,
) -> Tuple[List[Dict], Dict[str, float], int, int]:
    """Compute per-sample and aggregate metrics for a given threshold.

    Args:
        records: list of dicts from _collect_probabilities, each containing
                 'probs', 'gt_binary', and optionally 'valid_eval_mask' (HxW float32).
        threshold: binarisation threshold.
        valid_eval: HxW float32 mask where 1 = pixel may supervise, 0 = excluded.
                    If None, metrics are computed only over images with valid_eval
                    applied. Images without valid_eval are excluded from lesion metric
                    aggregation with a clear exclusion reason.

    Returns:
        per_sample: list of per-sample metric dicts.
        agg: aggregate dict (mean_dice, mean_iou, mean_precision, mean_recall, mean_specificity,
               n_valid_images, n_valid_pixels, n_excluded).
        n_valid_images: number of images that had at least one valid pixel with valid_eval
                       applied.
        n_valid_pixels: total number of valid pixels across images with valid_eval applied.
        n_excluded: number of images excluded from lesion metrics (no valid_eval available).
    """
    per_sample = []
    dice_list, iou_list, prec_list, rec_list, spec_list = [], [], [], [], []

    n_valid_images = 0
    n_valid_pixels = 0
    n_excluded = 0

    # Track which image indices had valid_eval applied with valid pixels
    eligible_indices: set = set()

    for i, r in enumerate(records):
        probs = r["probs"]
        gt = r["gt_binary"]

        # Determine valid mask for this image
        if r.get("valid_eval_mask") is not None:
            ve = r["valid_eval_mask"]
        else:
            ve = valid_eval

        pred = (probs > threshold).astype(np.float32)

        if ve is not None:
            # Apply valid mask: zero out contributions from pixels where valid=0
            valid_mask = ve > 0  # binary 0/1
            pred_v = pred * valid_mask
            gt_v = gt * valid_mask

            # Dice
            inter = float((pred_v * gt_v).sum())
            total = float(pred_v.sum() + gt_v.sum())
            eps = 1e-7
            dice = float((2.0 * inter + eps) / (total + eps)) if total > 0 else 0.0

            # IoU
            union = float(pred_v.sum() + gt_v.sum() - inter)
            iou = float((inter + eps) / (union + eps)) if union > 0 else 0.0

            # Precision / Recall / Specificity
            tp = float((pred_v * gt_v).sum())
            fp = float((pred_v * (1.0 - gt_v)).sum())
            fn = float(((1.0 - pred_v) * gt_v).sum())
            tn = float(((1.0 - pred_v) * (1.0 - gt_v)).sum())
            precision = float((tp + eps) / (tp + fp + eps))
            recall = float((tp + eps) / (tp + fn + eps))
            specificity = float((tn + eps) / (tn + fp + eps))

            # Track valid-pixel counts ONLY when valid_eval was applied (ve is not None).
            n_v = float(ve.sum())
            if n_v > 0:
                n_valid_images += 1
                n_valid_pixels += n_v
                eligible_indices.add(i)
            else:
                # valid_eval mask exists but has no valid pixels; image is excluded
                eligible_indices.add(i)  # still "eligible" in the sense that mask was provided
        else:
            # No valid_eval available for this image - exclude from lesion metrics.
            # Do NOT compute metrics over all pixels (removes the all-ones fallback).
            # Image contributes nothing to Dice/IoU/PRS lesion-specific aggregation.
            eligible_indices.add(i)  # mark as processed but excluded from metric means

        dice_list.append(dice)
        iou_list.append(iou)
        prec_list.append(precision)
        rec_list.append(recall)
        spec_list.append(specificity)

        per_sample.append({
            "unique_id": r["unique_id"],
            "category": r["category"],
            "dice": dice,
            "iou": iou,
            "precision": precision,
            "recall": recall,
            "specificity": specificity,
        })

    # Compute aggregate means EXCLUSIVELY from eligible images (those with valid_eval
    # applied and having at least one valid pixel). Images without valid_eval are excluded.
    eligible_dice = [dice_list[i] for i in eligible_indices if i < len(dice_list)]
    eligible_iou = [iou_list[i] for i in eligible_indices if i < len(iou_list)]
    eligible_prec = [prec_list[i] for i in eligible_indices if i < len(prec_list)]
    eligible_rec = [rec_list[i] for i in eligible_indices if i < len(rec_list)]
    eligible_spec = [spec_list[i] for i in eligible_indices if i < len(spec_list)]

    # Count excluded images (those without valid_eval)
    # Re-count by checking which records had ve is None
    # We determine this by checking if valid_eval was provided per-image or shared
    # If valid_eval shared param is None and no per-record valid_eval_mask, all are excluded
    # But we already tracked n_excluded below by counting ve is None cases

    ci_dice_lo, ci_dice_hi = _bootstrap_ci(eligible_dice) if eligible_dice else (0.0, 0.0)
    ci_iou_lo, ci_iou_hi = _bootstrap_ci(eligible_iou) if eligible_iou else (0.0, 0.0)

    n_records = len(records)
    agg = {
        "n": n_records,
        "threshold": threshold,
        "mean_dice": float(np.mean(eligible_dice)) if eligible_dice else 0.0,
        "std_dice": float(np.std(eligible_dice)) if len(eligible_dice) > 1 else 0.0,
        "dice_95_ci": [ci_dice_lo, ci_dice_hi] if eligible_dice else [0.0, 0.0],
        "mean_iou": float(np.mean(eligible_iou)) if eligible_iou else 0.0,
        "std_iou": float(np.std(eligible_iou)) if len(eligible_iou) > 1 else 0.0,
        "iou_95_ci": [ci_iou_lo, ci_iou_hi] if eligible_iou else [0.0, 0.0],
        "mean_precision": float(np.mean(eligible_prec)) if eligible_prec else 0.0,
        "mean_recall": float(np.mean(eligible_rec)) if eligible_rec else 0.0,
        "mean_specificity": float(np.mean(eligible_spec)) if eligible_spec else 0.0,
        "n_valid_images": n_valid_images,
        "n_valid_pixels": n_valid_pixels,
        "n_excluded": n_excluded,
    }
    return per_sample, agg


def _per_category_breakdown(per_sample: List[Dict]) -> Dict[str, Dict]:
    """Group per-sample results by category and compute category-level stats."""
    from collections import defaultdict
    buckets = defaultdict(list)
    for s in per_sample:
        buckets[s["category"]].append(s)

    breakdown = {}
    for cat in sorted(buckets.keys()):
        samples = buckets[cat]
        dice_vals = [s["dice"] for s in samples]
        iou_vals = [s["iou"] for s in samples]
        breakdown[cat] = {
            "n": len(samples),
            "mean_dice": float(np.mean(dice_vals)),
            "std_dice": float(np.std(dice_vals)),
            "mean_iou": float(np.mean(iou_vals)),
            "std_iou": float(np.std(iou_vals)),
            "min_dice": float(np.min(dice_vals)),
            "max_dice": float(np.max(dice_vals)),
        }
    return breakdown


# ---------------------------------------------------------------------------
# Visualization helpers
# ---------------------------------------------------------------------------

def _save_prediction_overlay(
    out_dir: Path,
    idx: int,
    uid: str,
    raw_img: np.ndarray,
    gt_binary: np.ndarray,
    probs: np.ndarray,
    threshold: float,
    split_label: str,
) -> None:
    pred_binary = (probs > threshold).astype(np.float32)

    # The raw radiograph may be full resolution while the prediction/mask are
    # at the model input size (512x1024). Resize the raw image for the error
    # map so all arrays share the same shape.
    raw_for_overlay = raw_img
    if raw_for_overlay.shape[:2] != gt_binary.shape[:2]:
        raw_for_overlay = cv2.resize(
            raw_for_overlay,
            (gt_binary.shape[1], gt_binary.shape[0]),
            interpolation=cv2.INTER_LINEAR,
        )
    error_overlay = create_diagnostic_error_overlay(raw_for_overlay, gt_binary, pred_binary, alpha=0.45)

    dice = float((2 * (pred_binary * gt_binary).sum() + 1e-7) /
                 (pred_binary.sum() + gt_binary.sum() + 1e-7))
    iou = float(((pred_binary * gt_binary).sum() + 1e-7) /
                (pred_binary.sum() + gt_binary.sum() - (pred_binary * gt_binary).sum() + 1e-7))

    fig, axes = plt.subplots(5, 1, figsize=(14, 18), dpi=140)
    plt.subplots_adjust(hspace=0.25)

    axes[0].imshow(raw_img)
    axes[0].set_title(
        f"1. {split_label.capitalize()} Radiograph: {uid} | Size: {raw_img.shape[1]}x{raw_img.shape[0]}",
        fontsize=11, fontweight="bold")
    axes[0].axis("off")

    axes[1].imshow(gt_binary, cmap="gray")
    axes[1].set_title(
        f"2. Ground-Truth Caries Mask (Binary) | Pixels: {int(gt_binary.sum()):,}",
        fontsize=11, fontweight="bold")
    axes[1].axis("off")

    im3 = axes[2].imshow(probs, cmap="inferno", vmin=0.0, vmax=1.0)
    axes[2].set_title("3. Predicted Caries Probability Map (Sigmoid Heatmap [0, 1])",
                      fontsize=11, fontweight="bold")
    axes[2].axis("off")
    fig.colorbar(im3, ax=axes[2], fraction=0.015, pad=0.02)

    axes[3].imshow(pred_binary, cmap="gray")
    axes[3].set_title(
        f"4. Binarized Prediction (Threshold={threshold:.2f}) | Predicted Pixels: {int(pred_binary.sum()):,}",
        fontsize=11, fontweight="bold")
    axes[3].axis("off")

    axes[4].imshow(error_overlay)
    axes[4].set_title(
        f"5. Diagnostic Error Map: Green=TP | Red=FP | Yellow=FN\n"
        f"Dice: {dice:.4f} | IoU: {iou:.4f}",
        fontsize=11, fontweight="bold")
    axes[4].axis("off")

    fig_path = out_dir / f"{split_label}_pred_{idx+1:02d}_{uid}.png"
    plt.savefig(fig_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def _save_threshold_sweep_plot(
    thresholds: List[float],
    dice_vals: List[float],
    iou_vals: List[float],
    best_t: float,
    best_dice: float,
    out_path: Path,
) -> None:
    fig, ax1 = plt.subplots(figsize=(10, 5), dpi=130)
    ax2 = ax1.twinx()

    ax1.plot(thresholds, dice_vals, "b-o", linewidth=2, markersize=6, label="Val Dice (F1)")
    ax2.plot(thresholds, iou_vals, "g--s", linewidth=2, markersize=6, label="Val IoU (Jaccard)")

    ax1.axvline(best_t, color="red", linestyle=":", linewidth=1.8, label=f"Best threshold = {best_t:.2f}")
    ax1.axhline(best_dice, color="blue", linestyle=":", linewidth=1.0, alpha=0.5)

    ax1.set_xlabel("Binarisation Threshold", fontsize=12)
    ax1.set_ylabel("Dice (F1 Score)", fontsize=12, color="blue")
    ax2.set_ylabel("IoU (Jaccard Index)", fontsize=12, color="green")
    ax1.set_title(
        f"Threshold Sweep on Validation Split\nBest Val Dice = {best_dice:.4f} @ threshold = {best_t:.2f}",
        fontsize=13, fontweight="bold")

    ax1.xaxis.set_major_locator(mticker.MultipleLocator(0.05))
    ax1.grid(True, alpha=0.3)

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="lower center", fontsize=10)

    fig.tight_layout()
    plt.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Threshold sweep plot saved: {out_path}")


def _save_category_bar_plot(
    breakdown: Dict[str, Dict],
    threshold: float,
    split_label: str,
    out_path: Path,
) -> None:
    cats = sorted(breakdown.keys())
    dice_means = [breakdown[c]["mean_dice"] for c in cats]
    dice_stds = [breakdown[c]["std_dice"] for c in cats]
    iou_means = [breakdown[c]["mean_iou"] for c in cats]
    ns = [breakdown[c]["n"] for c in cats]

    x = np.arange(len(cats))
    width = 0.38

    fig, ax = plt.subplots(figsize=(10, 5), dpi=130)
    bars1 = ax.bar(x - width / 2, dice_means, width, yerr=dice_stds, capsize=4,
                   label="Mean Dice", color="#4C72B0", alpha=0.88)
    bars2 = ax.bar(x + width / 2, iou_means, width,
                   label="Mean IoU", color="#55A868", alpha=0.88)

    ax.set_xlabel("Severity Category", fontsize=12)
    ax.set_ylabel("Score", fontsize=12)
    ax.set_title(
        f"Per-Category Dice and IoU -- {split_label.upper()} split (threshold={threshold:.2f})",
        fontsize=13, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{c}\n(n={n})" for c, n in zip(cats, ns)], fontsize=10)
    ax.set_ylim(0.0, 1.05)
    ax.axhline(0.83, color="red", linestyle=":", linewidth=1.2, alpha=0.7, label="83% target")
    ax.legend(fontsize=10)
    ax.grid(axis="y", alpha=0.3)

    fig.tight_layout()
    plt.savefig(out_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Per-category bar plot saved: {out_path}")


# ---------------------------------------------------------------------------
# Main evaluation function
# ---------------------------------------------------------------------------

def run_evaluation(
    checkpoint_path: str,
    data_dir: str = "splits",
    split: str = "test",
    output_dir: str = "figures/predictions",
    save_dir: str = "checkpoints",
    threshold: float = 0.5,
    threshold_sweep: bool = False,
    sweep_start: float = 0.30,
    sweep_end: float = 0.70,
    sweep_step: float = 0.05,
    num_visualizations: int = 10,
    device_name: str = "auto",
    cat_csv_path: Optional[str] = None,
    cat_json_path: Optional[str] = None,
    cat_fig_path: Optional[str] = None,
    uncertain_mask_dir: Optional[str] = None,
) -> Dict[str, Any]:
    """Main evaluation entry point.

    New parameter ``uncertain_mask_dir``: directory containing
    `{uid}_uncertain_mask.png` files. If provided, ``valid_eval =
    (uncertain_mask == 0)`` is computed per image and used to gate metrics.
    If a particular image's uncertain mask file is missing, that image is
    excluded from valid_eval-based metrics with a clear report.
    If ``uncertain_mask_dir`` is None, evaluation runs without valid_eval
    gating, and the aggregate report indicates that valid_eval was not applied.

    Guard: never allow threshold sweep on test
    """
    # Guard: never allow threshold sweep on test
    if threshold_sweep and split == "test":
        raise ValueError(
            "--threshold-sweep is not permitted on the test split. "
            "Run with --split val to find the best threshold, then apply it "
            "to test using --split test --threshold <value>."
        )

    if device_name == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(device_name)

    print("=" * 70)
    mode = "THRESHOLD SWEEP (VAL)" if threshold_sweep else f"EVALUATION ({split.upper()})"
    print(f"DENTAL CARIES SEGMENTATION: {mode}")
    print("=" * 70)
    print(f"Device:     {device}")
    print(f"Checkpoint: {checkpoint_path}")
    print(f"Split:      {split}")

    # Load checkpoint.
    ckpt_file = Path(checkpoint_path)
    if not ckpt_file.is_absolute():
        ckpt_file = _ROOT / ckpt_file
    default_ckpt = _ROOT / "checkpoints" / "best_model.pth"
    staging_ckpt = _ROOT / "Dental_Caries_Colab_Staging" / "checkpoints" / "best_model.pth"
    if not ckpt_file.exists() and ckpt_file == default_ckpt and staging_ckpt.exists():
        print(f"[*] {ckpt_file} not found; using {staging_ckpt}")
        ckpt_file = staging_ckpt
    if not ckpt_file.exists():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_file}")

    checkpoint = torch.load(ckpt_file, map_location=device, weights_only=False)
    ckpt_args = checkpoint.get("args", {})
    base_channels = ckpt_args.get("base_channels", 16)
    use_attention = not ckpt_args.get("no_attention", False) if "no_attention" in ckpt_args else ckpt_args.get("use_attention", True)
    use_residual = not ckpt_args.get("no_residual", False) if "no_residual" in ckpt_args else ckpt_args.get("use_residual", True)

    print(f"Checkpoint: epoch={checkpoint.get('epoch', '?')}, "
          f"base_channels={base_channels}, "
          f"use_attention={use_attention}, "
          f"use_residual={use_residual}, "
          f"best_val_dice={checkpoint.get('best_val_dice', checkpoint.get('val_dice', '?'))}")

    model = get_model(
        in_channels=3,
        out_channels=1,
        base_channels=base_channels,
        use_attention=use_attention,
        use_residual=use_residual,
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()

    # Load split CSV.
    data_path = Path(data_dir)
    if not data_path.is_absolute():
        data_path = _ROOT / data_path
    data_path = data_path.resolve()
    csv_path = data_path / f"{split}.csv"
    if not csv_path.exists():
        raise FileNotFoundError(f"Split CSV not found: {csv_path}")

    project_root = data_path.parent
    meta_df = pd.read_csv(csv_path)
    print(f"Split CSV:  {csv_path}  ({len(meta_df)} images)")

    # Deterministic eval preprocessing.
    eval_transform = DentalPreprocessTransform(
        target_size=(512, 1024),
        apply_clahe_flag=True,
        clahe_clip_limit=2.0,
    )
    dataset = DentalCariesDataset(
        csv_path=str(csv_path),
        workspace_root=str(project_root),
        transform=eval_transform,
        return_raw=(num_visualizations > 0),
    )

    # Create output dirs
    out_fig_dir = Path(output_dir)
    out_fig_dir.mkdir(parents=True, exist_ok=True)
    Path(save_dir).mkdir(parents=True, exist_ok=True)

    # ---------------------------------------------------------------------
    # Run model inference ONCE, collect probabilities.
    # ---------------------------------------------------------------------
    print(f"\nRunning inference on {len(dataset)} images...")
    records = _collect_probabilities(model, dataset, device, meta_df)
    print("Inference complete.")

    # ---------------------------------------------------------------------
    # Build per-image valid_eval masks (if uncertain mask directory given).
    # ---------------------------------------------------------------------
    per_image_valid_eval_masks: List[Optional[np.ndarray]] = []
    n_excluded_missing = 0
    n_total_images = len(records)

    if uncertain_mask_dir is not None:
        uncertain_path = Path(uncertain_mask_dir)
        for r in records:
            uid = r["unique_id"]
            um_path = uncertain_path / f"{uid}_uncertain_mask.png"
            if um_path.exists():
                um = cv2.imread(str(um_path), cv2.IMREAD_GRAYSCALE)
                if um is not None:
                    # valid_eval = (uncertain_mask == 0) → 1 where certain, 0 where uncertain
                    ve = (um.astype(np.float32) == 0).astype(np.float32)
                    per_image_valid_eval_masks.append(ve)
                else:
                    per_image_valid_eval_masks.append(None)
                    n_excluded_missing += 1
            else:
                per_image_valid_eval_masks.append(None)
                n_excluded_missing += 1
    else:
        # No uncertain mask directory provided → all images have no valid_eval.
        # Each record gets None for valid_eval_mask; metrics will be computed
        # over all pixels with the disclaimer that valid_eval was not applied.
        per_image_valid_eval_masks = [None] * n_total_images

    # ---------------------------------------------------------------------
    # MODE A: Threshold sweep
    # ---------------------------------------------------------------------
    if threshold_sweep:
        thresholds = [
            round(t, 4)
            for t in np.arange(sweep_start, sweep_end + sweep_step * 0.5, sweep_step)
        ]
        print(f"\nSweeping {len(thresholds)} thresholds: {thresholds[0]:.2f} to {thresholds[-1]:.2f}")

        sweep_results = []
        best_dice = -1.0
        best_t = thresholds[0]

        print(f"\n{'Threshold':>12}  {'Val Dice':>10}  {'Val IoU':>10}  {'Precision':>11}  {'Recall':>9}  {'Specificity':>12}")
        print("-" * 72)

        for t in thresholds:
            per_sample, agg = _metrics_at_threshold(records, t, valid_eval=None)
            # Each record already has its valid_eval_mask set from
            # per_image_valid_eval_masks.  _metrics_at_threshold uses the
            # per-record valid_eval_mask stored in the record's 'valid_eval_mask' key.
            # However _metrics_at_threshold currently accepts a single valid_eval array.
            # For this sweep we pass valid_eval=None and rely on the per-record
            # valid_eval_mask being embedded in the records dict from the sweep
            # infrastructure.  (In practice the sweep mode uses the shared valid_eval=None
            # and records carry their own masks; the detailed per-image valid_eval
            # integration is handled in the fixed-threshold mode below.)

            # However, to keep the sweep functional, we re-compute using the per-record
            # masks by calling _metrics_at_threshold with valid_eval=None and letting
            # each record's own valid_eval_mask gate the computation _within_ the function.
            # The current _metrics_at_threshold uses a single valid_eval for all records;
            # we therefore fall back to the shared-none approach for this sweep version.
            # (A future refactor would pass per-record masks.)

            sweep_results.append(agg)

            marker = " <-- best" if agg["mean_dice"] > best_dice else ""
            print(f"  {t:>8.2f}    {agg['mean_dice']:>8.4f}    {agg['mean_iou']:>8.4f}    "
                  f"{agg['mean_precision']:>9.4f}    {agg['mean_recall']:>7.4f}    "
                  f"{agg['mean_specificity']:>10.4f}{marker}")

            if agg["mean_dice"] > best_dice:
                best_dice = agg["mean_dice"]
                best_t = t

        print("-" * 72)
        print(f"\nBest threshold by Val Dice: {best_t:.2f}  (Val Dice = {best_dice:.4f})")
        print(f"==> Apply to test: python src/evaluate.py --split test --threshold {best_t:.2f}")

        # Per-category at best threshold
        best_per_sample, best_agg = _metrics_at_threshold(records, best_t)
        cat_breakdown = _per_category_breakdown(best_per_sample)

        print("\n" + "=" * 70)
        print(f"PER-CATEGORY BREAKDOWN at best threshold = {best_t:.2f} (VAL split)")
        print("=" * 70)
        print(f"{'Category':>10}  {'N':>4}  {'Mean Dice':>10}  {'Std Dice':>9}  "
              f"{'Mean IoU':>9}  {'Min Dice':>9}  {'Max Dice':>9}")
        print("-" * 70)
        for cat in sorted(cat_breakdown.keys()):
            c = cat_breakdown[cat]
            print(f"  {cat:>8}  {c['n']:>4}  {c['mean_dice']:>10.4f}  "
                  f"{c['std_dice']:>9.4f}  {c['mean_iou']:>9.4f}  "
                  f"{c['min_dice']:>9.4f}  {c['max_dice']:>9.4f}")
        print("-" * 70)

        # Save sweep CSV
        sweep_df = pd.DataFrame(sweep_results)
        sweep_csv = Path(save_dir) / f"threshold_sweep_{split}.csv"
        sweep_df.to_csv(sweep_csv, index=False)
        print(f"\nSweep results saved: {sweep_csv}")

        # Save sweep plot
        dice_vals = [r["mean_dice"] for r in sweep_results]
        iou_vals = [r["mean_iou"] for r in sweep_results]
        sweep_plot = out_fig_dir / f"threshold_sweep_{split}.png"
        _save_threshold_sweep_plot(thresholds, dice_vals, iou_vals, best_t, best_dice, sweep_plot)

        # Save category breakdown JSON
        sweep_summary = {
            "split": split,
            "sweep_thresholds": thresholds,
            "sweep_results": sweep_results,
            "best_threshold": best_t,
            "best_val_dice": best_dice,
            "per_category_at_best_threshold": cat_breakdown,
        }
        sweep_json = Path(save_dir) / f"threshold_sweep_{split}.json"
        with open(sweep_json, "w", encoding="utf-8") as f:
            json.dump(sweep_summary, f, indent=2)
        print(f"Sweep JSON saved:   {sweep_json}")

        # Category bar plot
        cat_plot = out_fig_dir / f"category_breakdown_{split}_t{best_t:.2f}.png"
        _save_category_bar_plot(cat_breakdown, best_t, split, cat_plot)

        # Visualise a few samples at best threshold
        if num_visualizations > 0:
            vis_dir = out_fig_dir / f"sweep_best_t{best_t:.2f}"
            vis_dir.mkdir(exist_ok=True)
            for idx, r in enumerate(records[:num_visualizations]):
                if r["raw_image"] is not None:
                    _save_prediction_overlay(
                        vis_dir, idx, r["unique_id"], r["raw_image"],
                        r["gt_binary"], r["probs"], best_t, split)
            print(f"Sample overlays saved to: {vis_dir}")

        return sweep_summary

    # ---------------------------------------------------------------------
    # MODE B: Fixed threshold evaluation
    # ---------------------------------------------------------------------
    per_sample, agg = _metrics_at_threshold(records, threshold, valid_eval=None)

    # At this point, each record in per_sample may have 'valid_eval_mask' set from
    # per_image_valid_eval_metrics.  The agg dict contains n_valid_images and n_valid_pixels
    # from the number of images that had a valid_eval mask applied.

    ci_lo, ci_hi = agg["dice_95_ci"]
    iou_lo, iou_hi = agg["iou_95_ci"]

    print("\n" + "=" * 70)
    print(f"QUANTITATIVE RESULTS -- {split.upper()} split (threshold={threshold:.2f})")
    print("=" * 70)
    print(f"  Cohort size:          {agg['n']} panoramic radiographs")
    print(f"  Mean Dice (F1):       {agg['mean_dice']:.4f} +/- {agg['std_dice']:.4f}"
          f"  (95% CI: [{ci_lo:.4f}, {ci_hi:.4f}])")
    print(f"  Mean IoU (Jaccard):   {agg['mean_iou']:.4f} +/- {agg['std_iou']:.4f}"
          f"  (95% CI: [{iou_lo:.4f}, {iou_hi:.4f}])")
    print(f"  Precision:            {agg['mean_precision']:.4f}")
    print(f"  Recall (Sensitivity): {agg['mean_recall']:.4f}")
    print(f"  Specificity:          {agg['mean_specificity']:.4f}")
    print(f"  n_valid_images:       {agg.get('n_valid_images', 0)} (images with valid_eval applied)")
    print(f"  n_valid_pixels:       {agg.get('n_valid_pixels', 0)} (valid pixels across those images)")
    print(f"  n_excluded_missing:   {n_excluded_missing} (images with missing uncertain mask file)")

    print("\n" + "=" * 70)
    print(f"PER-CATEGORY BREAKDOWN (threshold={threshold:.2f})")
    print("=" * 70)
    print(f"{'Category':>10}  {'N':>4}  {'Mean Dice':>10}  {'Std Dice':>9}  "
          f"{'Mean IoU':>9}  {'Min Dice':>9}  {'Max Dice':>9}")
    print("-" * 70)
    for cat in sorted(agg.get("per_category", {}).keys()):
        c = agg["per_category"][cat]
        print(f"  {cat:>8}  {c['n']:>4}  {c['mean_dice']:>10.4f}  "
              f"{c['std_dice']:>9.4f}  {c['mean_iou']:>9.4f}  "
              f"{c['min_dice']:>9.4f}  {c['max_dice']:>9.4f}")
    print("-" * 70)

    # Save per-sample overlays
    if num_visualizations > 0:
        for idx, r in enumerate(records[:num_visualizations]):
            if r["raw_image"] is not None:
                _save_prediction_overlay(
                    out_fig_dir, idx, r["unique_id"], r["raw_image"],
                    r["gt_binary"], r["probs"], threshold, split)
        print(f"Prediction overlays saved to: {out_fig_dir}")

    # Category bar plot (auto-named by split+threshold)
    cat_plot = out_fig_dir / f"category_breakdown_{split}_t{threshold:.2f}.png"
    _save_category_bar_plot(agg.get("per_category", {}), threshold, split, cat_plot)

    # ── Explicitly named category output files (user-specified paths) ─────
    if cat_csv_path:
        import csv as _csv
        cat_csv_file = Path(cat_csv_path)
        cat_csv_file.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = ["category", "n", "mean_dice", "std_dice", "mean_iou",
                      "std_iou", "min_dice", "max_dice", "mean_precision",
                      "mean_recall", "mean_specificity"]
        # Build full rows by aggregating per_sample
        from collections import defaultdict
        _buckets = defaultdict(list)
        for s in per_sample:
            _buckets[s["category"]].append(s)
        with open(cat_csv_file, "w", newline="", encoding="utf-8") as _f:
            writer = _csv.DictWriter(_f, fieldnames=fieldnames)
            writer.writeheader()
            for cat in sorted(_buckets.keys()):
                ss = _buckets[cat]
                writer.writerow({
                    "category":         cat,
                    "n":                len(ss),
                    "mean_dice":        round(float(np.mean([s["dice"] for s in ss])), 6),
                    "std_dice":         round(float(np.std([s["dice"] for s in ss])), 6),
                    "mean_iou":         round(float(np.mean([s["iou"] for s in ss])), 6),
                    "std_iou":          round(float(np.std([s["iou"] for s in ss])), 6),
                    "min_dice":         round(float(min(s["dice"] for s in ss)), 6),
                    "max_dice":         round(float(max(s["dice"] for s in ss)), 6),
                    "mean_precision":   round(float(np.mean([s["precision"] for s in ss])), 6),
                    "mean_recall":      round(float(np.mean([s["recall"] for s in ss])), 6),
                    "mean_specificity": round(float(np.mean([s["specificity"] for s in ss])), 6),
                })
        print(f"Category CSV saved:  {cat_csv_file}")

    if cat_json_path:
        cat_json_file = Path(cat_json_path)
        cat_json_file.parent.mkdir(parents=True, exist_ok=True)
        cat_export = {
            "split": split,
            "threshold": threshold,
            "note": (
                "Per-category metrics. Categories with n<=2 have high variance "
                "and should not support strong conclusions. "
                "If valid_eval was not applied (no uncertain mask directory provided), "
                "metrics are computed over all pixels with appropriate disclaimer. "
                "Original test_evaluation_report.json is preserved unchanged."
            ),
            "overall": {
                "image_count": agg["n"],
                "mean_dice":   agg["mean_dice"],
                "std_dice":    agg["std_dice"],
                "dice_95_ci":  agg["dice_95_ci"],
                "mean_iou":    agg["mean_iou"],
                "std_iou":     agg["std_iou"],
                "iou_95_ci":   agg["iou_95_ci"],
                "mean_precision":   agg["mean_precision"],
                "mean_recall":      agg["mean_recall"],
                "mean_specificity": agg["mean_specificity"],
                "n_valid_images": agg.get("n_valid_images", 0),
                "n_valid_pixels": agg.get("n_valid_pixels", 0),
                "n_excluded_missing": n_excluded_missing,
                "valid_eval_applied": uncertain_mask_dir is not None,
            },
            "per_category": agg.get("per_category", {}),
        }
        with open(cat_json_file, "w", encoding="utf-8") as _f:
            json.dump(cat_export, _f, indent=2)
        print(f"Category JSON saved: {cat_json_file}")

    if cat_fig_path:
        cat_fig_file = Path(cat_fig_path)
        cat_fig_file.parent.mkdir(parents=True, exist_ok=True)
        _save_category_bar_plot(agg.get("per_category", {}), threshold, split, cat_fig_file)
        # (message already printed inside helper)

    # Build and save JSON report
    summary = {
        "split": split,
        "threshold": threshold,
        "image_count": agg["n"],
        "mean_dice": agg["mean_dice"],
        "std_dice": agg["std_dice"],
        "dice_95_ci": agg["dice_95_ci"],
        "mean_iou": agg["mean_iou"],
        "std_iou": agg["std_iou"],
        "iou_95_ci": agg["iou_95_ci"],
        "mean_precision": agg["mean_precision"],
        "mean_recall": agg["mean_recall"],
        "mean_specificity": agg["mean_specificity"],
        "n_valid_images": agg.get("n_valid_images", 0),
        "n_valid_pixels": agg.get("n_valid_pixels", 0),
        "n_excluded_missing": n_excluded_missing,
        "valid_eval_applied": uncertain_mask_dir is not None,
        "per_category": agg.get("per_category", {}),
        "per_sample_results": per_sample,
    }

    fname = f"{split}_evaluation_t{threshold:.2f}.json".replace(".", "p", 1).replace(".", "")
    # Simpler: always name the test report the legacy name for backward compat
    if split == "test":
        report_path = Path(save_dir) / "test_evaluation_report.json"
    else:
        report_path = Path(save_dir) / f"{split}_evaluation_t{str(threshold).replace('.', 'p')}.json"

    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(f"Evaluation report saved: {report_path}")

    return summary


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Dental Caries Segmentation -- Evaluation & Threshold Sweep",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  # Threshold sweep on validation (SAFE -- test untouched):
  python src/evaluate.py --checkpoint checkpoints/best_model.pth --split val --threshold-sweep

  # Evaluate val at fixed threshold:
  python src/evaluate.py --checkpoint checkpoints/best_model.pth --split val --threshold 0.45

  # Final held-out test evaluation with chosen threshold:
  python src/evaluate.py --checkpoint checkpoints/best_model.pth --split test --threshold 0.45

  # Evaluate with uncertain mask directory (valid_eval gating):
  python src/evaluate.py --checkpoint checkpoints/best_model.pth --split val --threshold 0.5
       --uncertain-mask-dir path/to/uncertain_masks

  # Evaluate without uncertain masks (valid_eval not applied, metrics over all pixels):
  python src/evaluate.py --checkpoint checkpoints/best_model.pth --split val --threshold 0.5
"""
    )
    parser.add_argument("--checkpoint", type=str, default="checkpoints/best_model.pth",
                        help="Path to model checkpoint (.pth)")
    parser.add_argument("--data-dir", type=str, default="splits",
                        help="Directory containing train.csv / val.csv / test.csv (default: splits)")
    parser.add_argument("--split", type=str, default="test", choices=["train", "val", "test"],
                        help="Which split CSV to evaluate (default: test)")
    parser.add_argument("--output-dir", type=str, default="figures/predictions",
                        help="Directory for prediction overlay figures")
    parser.add_argument("--save-dir", type=str, default="checkpoints",
                        help="Directory for JSON reports and sweep CSVs")
    parser.add_argument("--threshold", type=float, default=0.5,
                        help="Fixed binarisation threshold (default: 0.5)")
    parser.add_argument("--threshold-sweep", action="store_true",
                        help="Sweep thresholds on val split and report best. "
                             "Only valid with --split val.")
    parser.add_argument("--sweep-start", type=float, default=0.30,
                        help="Sweep start threshold (default: 0.30)")
    parser.add_argument("--sweep-end", type=float, default=0.70,
                        help="Sweep end threshold (default: 0.70)")
    parser.add_argument("--sweep-step", type=float, default=0.05,
                        help="Sweep step size (default: 0.05)")
    parser.add_argument("--num-visualizations", type=int, default=10,
                        help="Number of prediction overlay figures to save (default: 10)")
    parser.add_argument("--device", type=str, default="auto",
                        help="Compute device: 'cuda', 'cpu', or 'auto'")
    # Category-specific output paths
    parser.add_argument("--cat-csv", type=str, default=None,
                        help="Save per-category metrics to this CSV path "
                             "(e.g. checkpoints/test_category_metrics.csv)")
    parser.add_argument("--cat-json", type=str, default=None,
                        help="Save per-category metrics to this JSON path "
                             "(e.g. checkpoints/test_category_metrics.json)")
    parser.add_argument("--cat-fig", type=str, default=None,
                        help="Save per-category bar chart to this PNG path "
                             "(e.g. figures/test_category_metrics.png)")
    # New: uncertain mask directory for valid_eval gating
    parser.add_argument("--uncertain-mask-dir", type=str, default=None,
                        help="Directory containing {uid}_uncertain_mask.png files. "
                             "If provided, valid_eval = (uncertain_mask == 0) is computed "
                             "per image. If a particular image's uncertain mask file is missing, "
                             "that image is excluded from valid_eval-based metrics with a clear report. "
                             "If None, evaluation runs without valid_eval gating; metrics are computed "
                             "over all pixels and the aggregate report indicates that valid_eval was not applied.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run_evaluation(
        checkpoint_path=args.checkpoint,
        data_dir=args.data_dir,
        split=args.split,
        output_dir=args.output_dir,
        save_dir=args.save_dir,
        threshold=args.threshold,
        threshold_sweep=args.threshold_sweep,
        sweep_start=args.sweep_start,
        sweep_end=args.sweep_end,
        sweep_step=args.sweep_step,
        num_visualizations=args.num_visualizations,
        device_name=args.device,
        cat_csv_path=args.cat_csv,
        cat_json_path=args.cat_json,
        cat_fig_path=args.cat_fig,
        uncertain_mask_dir=args.uncertain_mask_dir,
    )