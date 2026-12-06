"""Training pipeline for Dental Caries Segmentation using Attention Residual U-Net.

Features:
- Automatic GPU hardware detection (NVIDIA CUDA / Apple MPS / CPU) with VRAM logging.
- Mixed precision training (torch.cuda.amp) for faster throughput on Colab T4/V100/A100.
- Masked BCE-only training loss ( Approach A ).
- Full metrics logging (Dice, IoU, Precision, Recall).
- Checkpointing of best and latest models with complete training history.
- Training loss and metric curve visualization.
- Strictly trains on train.csv and validates on val.csv. Held-out test.csv is untouched.
"""

import os
import sys
import time
import argparse
from pathlib import Path
from typing import Optional, Dict, List, Any, Tuple
import random
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import torch
import torch.nn as nn
from torch.cuda.amp import autocast, GradScaler

# Ensure src is importable
_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.data.dataset import get_dataloaders
from src.models.unet import get_model
from src.losses.dice_bce import DiceBCELoss
from src.metrics.metrics import (
    dice_coefficient,
    iou_score,
    precision_recall_specificity,
    MetricTracker,
)


def set_seed(seed: int = 42):
    """Set random seed across all libraries for deterministic execution."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False


def detect_device() -> torch.device:
    """Detect available hardware and print GPU specs."""
    print("=" * 60)
    print("HARDWARE & COMPUTE ACCELERATOR DETECTION")
    print("=" * 60)

    if torch.cuda.is_available():
        device = torch.device("cuda")
        gpu_name = torch.cuda.get_device_name(0)
        vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        print(f"  [+] CUDA GPU Detected: {gpu_name}")
        print(f"  [+] VRAM Capacity:     {vram_gb:.2f} GB")
        print(f"  [+] CUDA Version:      {torch.version.cuda}")
        print(f"  [+] PyTorch Version:   {torch.__version__}")
        print("  [+] Mixed Precision:   Enabled (FP16 autocast)")
    elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
        device = torch.device("mps")
        print("  [+] Apple Silicon MPS Detected")
    else:
        device = torch.device("cpu")
        print("  [!] No GPU detected. Running on CPU (training will be slower).")
    print("=" * 60)
    return device


# ---------------------------------------------------------------------------
# Approach A: masked BCE-only loss
# ---------------------------------------------------------------------------


def masked_bce_with_logits_loss(
    logits: torch.Tensor,
    target: torch.Tensor,
    valid: torch.Tensor,
) -> torch.Tensor:
    """Approach A: masked binary cross-entropy with logits.

    Uses BCEWithLogitsLoss(reduction='none'), applies the valid mask, and
    normalises by the number of valid pixels.

    per-image loss = sum(valid * pixelwise_bce) / sum(valid)

    If sum(valid) == 0 for every image in the batch, the caller must skip the
    optimizer update (no backward, no step).

    Args:
        logits: raw model output [B, 1, H, W] before sigmoid.
        target: binary ground-truth [B, 1, H, W] (0/1).
        valid: binary mask [B, 1, H, W] where 1 = pixel may supervise.

    Returns:
        scalar loss tensor.

    Raises:
        ValueError: If no valid pixels exist across the entire batch (sum(valid)==0),
                    indicating the batch should be excluded entirely.
    """
    bce = torch.nn.functional.binary_cross_entropy_with_logits(
        logits, target, reduction="none"
    )  # [B, 1, H, W]

    valid = valid.float()
    n_valid = valid.sum()

    if n_valid == 0:
        # No valid pixels — this batch should be excluded entirely.
        # Raise ValueError so the caller can catch it and skip the batch
        # without a backward/optimizer step.
        raise ValueError(
            "No valid pixels in batch (sum(valid)==0). "
            "This batch should be excluded from training. "
            "Ensure uncertain masks are provided and valid_mask is computed as (uncertain_mask == 0)."
        )

    loss = (bce * valid).sum() / n_valid
    return loss


# ---------------------------------------------------------------------------
# Training loop
# ---------------------------------------------------------------------------


def train_one_epoch(
    model: nn.Module,
    loader: torch.utils.data.DataLoader,
    criterion,
    optimizer: torch.optim.Optimizer,
    scaler: Optional[torch.cuda.amp.GradScaler],
    device: torch.device,
    use_amp: bool = False,
    max_batches: Optional[int] = None,
) -> Dict[str, float]:
    """Execute one training epoch with Approach A masked BCE.

    Key behaviours
    ------------
    - Valid-mask gating: pixels where valid=0 are excluded from the BCE loss.
    - Zero-valid-batch handling: if every image in the batch has sum(valid)==0,
      the training step is skipped entirely (no backward, no optimizer update,
      step-based scheduler does NOT advance).
    - Metrics (Dice, IoU, PRS) are computed with the ``valid`` mask so that
      uncertain pixels do not contribute.
    - Optimizer-step tracking: an explicit boolean flag records whether
      optimizer.parameters() were actually updated, independent of AMP state.

    Returns
    -------
    Dict[str, float] averaged metrics over the epoch.
    """
    model.train()
    tracker = MetricTracker()

    # Explicit flag: tracks whether optimizer.step() really updated parameters.
    # This is set per-batch and used by train_model() to decide whether
    # to advance the step-based scheduler. It is NOT inferred from metric values.
    optimizer_stepped_per_batch: List[bool] = []

    for i, batch in enumerate(loader):
        if max_batches is not None and i >= max_batches:
            break

        images = batch["image"].to(device, non_blocking=True)
        masks = batch["mask"].to(device, non_blocking=True)

        # --- valid mask: (uncertain_mask == 0).
        # The batch must provide 'valid_mask'. If it is absent, the sample
        # lacks the required uncertain mask and must be excluded from lesion
        # training (see issue #1 in the safety review).
        if "valid_mask" not in batch:
            raise ValueError(
                "Batch missing 'valid_mask' field. "
                "This sample lacks the required uncertain mask and must be "
                "excluded from lesion training. "
                "Do not use pseudo-mask datasets as lesion-training samples."
            )
        valid_mask = batch["valid_mask"].to(device, non_blocking=True)

        # --- Zero-valid check before any optimizer operations ---
        n_valid = valid_mask.sum().item()

        if n_valid == 0:
            # Skip this batch entirely: no backward, no optimizer step,
            # no optimizer state change, scheduler does NOT advance.
            optimizer_stepped_per_batch.append(False)

            # Compute metrics with valid mask (all zeros -> metrics will be None/0)
            with torch.no_grad():
                dice = dice_coefficient(logits=None, targets=masks, valid=valid_mask)
                iou = iou_score(logits=None, targets=masks, valid=valid_mask)
                pr = precision_recall_specificity(logits=None, targets=masks, valid=valid_mask)

            # Record neutral metrics; do NOT call optimizer.zero_grad() pattern
            # since we skipped the forward pass entirely. Re-zero gradients.
            optimizer.zero_grad()
            tracker.update(
                {"loss": 0.0, "dice": 0.0, "iou": 0.0, "precision": 0.0, "recall": 0.0},
                n=images.size(0),
            )
            continue  # Skip to next batch - no optimizer.step(), no scheduler step

        optimizer.zero_grad()

        if use_amp and scaler is not None:
            with autocast():
                logits = model(images)
                loss = criterion(logits, masks, valid_mask)
            # --- AMP: scale backward, step optimizer, update scaler ---
            # Use PyTorch's register_step_post_hook to detect whether optimizer.step()
            # actually executed. The callback signature is (optimizer, args, kwargs).
            # The hook fires after optimizer.step() executes; if AMP overflow skips
            # the step, the hook does NOT fire.
            stepped = False
            def step_hook(optim, args, kwargs):
                nonlocal stepped
                stepped = True
            hook_handle = optimizer.register_step_post_hook(step_hook)
            try:
                scaler.scale(loss).backward()
                scaler.step(optimizer)
                scaler.update()
            finally:
                hook_handle.remove()  # Always clean up the hook
            optimizer_stepped_per_batch.append(stepped)
        else:
            logits = model(images)
            loss = criterion(logits, masks, valid_mask)

            # --- Standard (non-AMP) backward and optimizer step ---
            loss.backward()
            optimizer.step()
            # In non-AMP mode, optimizer.step() always updates parameters
            # (barring extreme numerical issues), so we record True.
            optimizer_stepped_per_batch.append(True)

        # Compute metrics with valid mask
        with torch.no_grad():
            dice = dice_coefficient(logits, masks, valid_mask)
            iou = iou_score(logits, masks, valid_mask)
            pr = precision_recall_specificity(logits, masks, valid_mask)

        tracker.update(
            {"loss": loss.item(), "dice": dice, "iou": iou, "precision": pr["precision"], "recall": pr["recall"]},
            n=images.size(0),
        )

    return tracker.get_averages(), optimizer_stepped_per_batch


# ---------------------------------------------------------------------------
# Evaluation loop
# ---------------------------------------------------------------------------


def evaluate_one_epoch(
    model: nn.Module,
    loader: torch.utils.data.DataLoader,
    criterion,
    device: torch.device,
    max_batches: Optional[int] = None,
) -> Dict[str, float]:
    """Execute evaluation on validation set with uncertainty-aware metrics.

    Computes Dice, IoU, Precision, Recall, Specificity only over valid pixels
    (valid_eval = (uncertain_mask == 0)). Zero-valid images are excluded from
    metric aggregation and their count is reported.
    """
    model.eval()
    tracker = MetricTracker()

    with torch.no_grad():
        for i, batch in enumerate(loader):
            if max_batches is not None and i >= max_batches:
                break

            images = batch["image"].to(device, non_blocking=True)
            masks = batch["mask"].to(device, non_blocking=True)

            # Uncertainty-aware valid mask: (uncertain_mask == 0).
            # The batch must provide 'valid_eval'. If it is absent, the sample
            # lacks the required uncertain mask and must be excluded from lesion
            # evaluation (see issue #1 in the safety review).
            valid_mask = batch.get("valid_eval", None)
            if valid_mask is not None:
                valid_mask = valid_mask.to(device, non_blocking=True)
            else:
                # No valid_eval available - exclude this sample from lesion metrics.
                # Do not silently fall back to all-ones (full supervision).
                valid_mask = torch.zeros_like(masks, dtype=torch.float32)

            logits = model(images)
            loss = criterion(logits, masks, valid_mask)

            with torch.no_grad():
                dice = dice_coefficient(logits, masks, valid_mask)
                iou = iou_score(logits, masks, valid_mask)
                pr = precision_recall_specificity(logits, masks, valid_mask)

            # Track only images that have at least one valid pixel.
            n_valid = valid_mask.sum().item()
            if n_valid > 0:
                tracker.update(
                    {
                        "loss": loss.item(),
                        "dice": dice if dice is not None else 0.0,
                        "iou": iou if iou is not None else 0.0,
                        "precision": pr["precision"] if pr is not None else 0.0,
                        "recall": pr["recall"] if pr is not None else 0.0,
                    },
                    n=n_valid,
                )
            # If n_valid == 0 the image is excluded from the aggregation
            # (the MetricTracker simply does not count it).

    return tracker.get_averages()


# ---------------------------------------------------------------------------
# Scheduler safeguard
# ---------------------------------------------------------------------------


def step_scheduler_safe(scheduler, optimizer_has_stepped: bool) -> None:
    """Step the scheduler only if the optimizer actually updated parameters.

    Step-based schedulers (e.g., CosineAnnealingLR) must not advance when the
    optimizer has not stepped (zero-valid-batch scenario).  Epoch-based schedulers
    follow their own documented epoch-level policy separately.

    Args:
        scheduler: torch.optim.lr_scheduler instance.
        optimizer_has_stepped: True if optimizer.step() was called this iteration.
    """
    if optimizer_has_stepped:
        scheduler.step()


# ---------------------------------------------------------------------------
# Main training coordinator
# ---------------------------------------------------------------------------


def train_model(args):
    """Main training coordinator."""
    set_seed(args.seed)
    device = detect_device()
    use_amp = (device.type == "cuda")

    save_dir = Path(args.save_dir)
    save_dir.mkdir(parents=True, exist_ok=True)

    print("Loading dataset splits...")
    train_loader, val_loader, test_loader = get_dataloaders(
        workspace_root=str(_ROOT),
        splits_dir=args.data_dir,
        target_size=(args.img_h, args.img_w),
        batch_size=args.batch_size,
        num_workers=args.num_workers,
    )

    print(f"  [+] Train images: {len(train_loader.dataset)} ({len(train_loader)} batches/epoch)")
    print(f"  [+] Val images:   {len(val_loader.dataset)} ({len(val_loader)} batches/epoch)")
    print(f"  [+] Test images:  {len(test_loader.dataset)} (held-out, untouched during training)")

    use_attention = not getattr(args, "no_attention", False)
    use_residual = not getattr(args, "no_residual", False)

    arch_name = "Attention Residual U-Net"
    if not use_attention and not use_residual:
        arch_name = "Standard U-Net (Baseline)"
    elif use_attention and not use_residual:
        arch_name = "Attention U-Net (Ablation: w/o Residual)"
    elif not use_attention and use_residual:
        arch_name = "Residual U-Net (Ablation: w/o Attention)"

    print(f"\nInitializing {arch_name} (base_channels={args.base_channels})...")
    print(f"  [+] Attention Gates: {use_attention}")
    print(f"  [+] Residual Blocks: {use_residual}")

    model = get_model(
        in_channels=3,
        out_channels=1,
        base_channels=args.base_channels,
        use_attention=use_attention,
        use_residual=use_residual,
    ).to(device)

    param_count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"  [+] Trainable Parameters: {param_count:,}")

    # --- Approach A: masked BCE-only criterion ---
    # The criterion is a callable that matches the signature
    #   criterion(logits, target, valid_mask) -> scalar loss
    criterion = masked_bce_with_logits_loss

    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=args.weight_decay)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs, eta_min=1e-6)

    best_val_dice = 0.0
    epochs_no_improve = 0
    history = []

    print("\n" + "=" * 80)
    print(f"{'Epoch':<8}{'LR':<10}{'Train Loss':<12}{'Train Dice':<12}{'Val Loss':<12}{'Val Dice':<12}{'Val IoU':<10}{'Time':<8}")
    print("=" * 80)

    start_total_time = time.time()

    for epoch in range(1, args.epochs + 1):
        t0 = time.time()

        max_b = 2 if args.quick_test else None

        try:
            # train_one_epoch now returns (metrics_dict, optimizer_stepped_per_batch_list)
            train_result = train_one_epoch(
                model=model,
                loader=train_loader,
                criterion=criterion,
                optimizer=optimizer,
                scaler=scaler,
                device=device,
                use_amp=use_amp,
                max_batches=max_b,
            )
            # Handle two return values (in case the function signature evolves)
            if isinstance(train_result, tuple) and len(train_result) == 2:
                train_metrics, optimizer_stepped_per_batch = train_result
            else:
                # Compatibility: old single-return format
                train_metrics = train_result
                optimizer_stepped_per_batch = [True]  # assume stepped
            # If train_one_epoch raised ValueError, it would have propagated up
        except ValueError as e:
            # Batch was excluded (no valid pixels / missing uncertain mask).
            # Record a neutral metric snapshot so the epoch summary is still
            # informative, but do not change model parameters.
            print(f"  [!] Batch excluded: {e}")
            train_metrics = {
                "loss": 0.0,
                "dice": 0.0,
                "iou": 0.0,
                "precision": 0.0,
                "recall": 0.0,
            }
            optimizer_stepped_per_batch = []

        # Evaluate on val split (uncertainty-aware)
        val_metrics = evaluate_one_epoch(model, val_loader, criterion, device, max_batches=max_b)

        # Step the scheduler only if the optimizer actually updated parameters.
        # Use the explicitly tracked per-batch optimizer-step flags, not metric values.
        # If at least one batch had an optimizer step, the scheduler advances.
        # If all batches were skipped (zero-valid), the scheduler does NOT advance.
        if len(optimizer_stepped_per_batch) > 0:
            optimizer_has_stepped = any(optimizer_stepped_per_batch)
        else:
            # No batches were processed (e.g., all excluded); scheduler does not advance
            optimizer_has_stepped = False
        step_scheduler_safe(scheduler, optimizer_has_stepped)

        curr_lr = optimizer.param_groups[0]["lr"]
        epoch_time = time.time() - t0

        print(
            f"{epoch:<8}{curr_lr:<10.2e}{train_metrics['loss']:<12.4f}{train_metrics['dice']:<12.4f}"
            f"{val_metrics['loss']:<12.4f}{val_metrics['dice']:<12.4f}{val_metrics['iou']:<10.4f}{epoch_time:<8.1f}s"
        )

        record = {
            "epoch": epoch,
            "lr": curr_lr,
            "train_loss": train_metrics["loss"],
            "train_dice": train_metrics["dice"],
            "train_iou": train_metrics["iou"],
            "val_loss": val_metrics["loss"],
            "val_dice": val_metrics["dice"],
            "val_iou": val_metrics["iou"],
            "val_precision": val_metrics["precision"],
            "val_recall": val_metrics["recall"],
            "epoch_time_sec": epoch_time,
        }
        history.append(record)

        # Save Best Checkpoint based on Validation Dice
        if val_metrics["dice"] > best_val_dice:
            best_val_dice = val_metrics["dice"]
            epochs_no_improve = 0
            best_path = save_dir / "best_model.pth"
            torch.save(
                {
                    "epoch": epoch,
                    "model_state_dict": model.state_dict(),
                    "optimizer_state_dict": optimizer.state_dict(),
                    "best_val_dice": best_val_dice,
                    "val_metrics": val_metrics,
                    "args": vars(args),
                },
                best_path,
            )
            print(f"  [*] New best validation Dice: {best_val_dice:.4f} -> Saved to {best_path.name}")
        else:
            epochs_no_improve += 1

        # Always save latest checkpoint
        latest_path = save_dir / "latest_model.pth"
        torch.save(
            {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "val_dice": val_metrics["dice"],
                "args": vars(args),
            },
            latest_path,
        )

        # Early Stopping
        if epochs_no_improve >= args.patience and not args.quick_test:
            print(f"\n[!] Early stopping triggered: Validation Dice did not improve for {args.patience} epochs.")
            break

    total_time = time.time() - start_total_time
    print("=" * 80)
    print(f"Training completed in {total_time / 60:.2f} minutes.")
    print(f"Best Validation Dice: {best_val_dice:.4f}")

    # Save training history CSV
    hist_df = pd.DataFrame(history)
    hist_csv = save_dir / "training_history.csv"
    hist_df.to_csv(hist_csv, index=False)
    print(f"Training history saved to: {hist_csv}")

    # Plot learning curves
    plot_path = save_dir / "learning_curves.png"
    plot_training_history(history, plot_path)
    print(f"Learning curves plot saved to: {plot_path}")

    return history


def plot_training_history(history: List[Dict[str, Any]], save_path: Path):
    """Plot Loss, Dice, and IoU progression over epochs."""
    df = pd.DataFrame(history)

    fig, axes = plt.subplots(1, 3, figsize=(18, 5), dpi=150)

    # 1. Loss
    axes[0].plot(df["epoch"], df["train_loss"], label="Train Loss", color="royalblue", lw=2)
    axes[0].plot(df["epoch"], df["val_loss"], label="Val Loss", color="darkorange", lw=2, linestyle="--")
    axes[0].set_title("Loss (Masked BCE)", fontsize=13, fontweight="bold")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Loss")
    axes[0].legend()
    axes[0].grid(True, alpha=0.3)

    # 2. Dice Coefficient
    axes[1].plot(df["epoch"], df["train_dice"], label="Train Dice", color="royalblue", lw=2)
    axes[1].plot(df["epoch"], df["val_dice"], label="Val Dice", color="green", lw=2, linestyle="--")
    axes[1].axhline(y=0.83, color="crimson", linestyle=":", label="Target Benchmark (83%)")
    axes[1].set_title("Dice Coefficient (F1)", fontsize=13, fontweight="bold")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Dice Score")
    axes[1].legend()
    axes[1].grid(True, alpha=0.3)

    # 3. IoU Score
    axes[2].plot(df["epoch"], df["train_iou"], label="Train IoU", color="royalblue", lw=2)
    axes[2].plot(df["epoch"], df["val_iou"], label="Val IoU", color="purple", lw=2, linestyle="--")
    axes[2].set_title("Intersection over Union (Jaccard)", fontsize=13, fontweight="bold")
    axes[2].set_xlabel("Epoch")
    axes[2].set_ylabel("IoU")
    axes[2].legend()
    axes[2].grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(save_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def parse_args():
    parser = argparse.ArgumentParser(description="Train Attention U-Net on Dental Caries Dataset")
    parser.add_argument("--data-dir", type=str, default="splits", help="Directory containing train.csv, val.csv, test.csv (default: splits)")
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size (default 4)")
    parser.add_argument("--lr", type=float, default=5e-4, help="Initial learning rate")
    parser.add_argument("--weight-decay", type=float, default=1e-4, help="AdamW weight decay")
    parser.add_argument("--base-channels", type=int, default=16, help="U-Net base feature channels (default: 16)")
    parser.add_argument("--img-h", type=int, default=512, help="Image height")
    parser.add_argument("--img-w", type=int, default=1024, help="Image width")
    parser.add_argument("--patience", type=int, default=15, help="Early stopping patience")
    parser.add_argument("--save-dir", type=str, default="checkpoints", help="Directory to save checkpoints")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--num-workers", type=int, default=2 if sys.platform != "win32" else 0, help="DataLoader workers")
    parser.add_argument("--no-attention", action="store_true", help="Disable attention gates on skip connections (for ablation)")
    parser.add_argument("--no-residual", action="store_true", help="Disable residual shortcuts in conv blocks (for ablation)")
    parser.add_argument("--quick-test", action="store_true", help="Run 1 quick epoch with 2 batches for testing")
    return parser.parse_args()


if __name__ == "__main__":
    train_model(parse_args())