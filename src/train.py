"""Train a U-Net variant (M1-M4) for dental caries segmentation.

Examples
--------
# Recommended: manifest written by scripts/prepare_data.py
python src/train.py --manifest /content/drive/MyDrive/DCD/prepared/manifest.csv \
    --model m1 --epochs 100 --batch-size 4 --save-dir runs/m1_seed42

# Pipeline sanity check: overfit 1 batch (Dice should approach 1)
python src/train.py --manifest .../manifest.csv --overfit-batches 1 --epochs 150 \
    --save-dir runs/overfit_check

Model variants
--------------
m1 Attention Residual U-Net | m2 Residual U-Net | m3 Attention U-Net | m4 U-Net

What is saved in --save-dir
---------------------------
config.json, environment.json, training_history.csv/json, learning_curves.png,
best_model.pth (best validation metric), latest_model.pth.
The test split is never loaded here.
"""

from __future__ import annotations

import argparse
import json
import math
import platform
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

import torch
import torch.nn as nn

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.data.dataset import get_dataloaders  # noqa: E402
from src.losses.masked import MaskedSegLoss, masked_bce_with_logits  # noqa: E402
from src.metrics.metrics import MetricTracker  # noqa: E402
from src.models.unet import get_model  # noqa: E402

MODEL_VARIANTS = {
    "m1": dict(use_attention=True, use_residual=True, name="Attention Residual U-Net (M1)"),
    "m2": dict(use_attention=False, use_residual=True, name="Residual U-Net (M2)"),
    "m3": dict(use_attention=True, use_residual=False, name="Attention U-Net (M3)"),
    "m4": dict(use_attention=False, use_residual=False, name="U-Net (M4)"),
}

DEFAULTS: Dict[str, Any] = dict(
    manifest=None, data_dir="splits", workspace_root=str(_ROOT), uncertain_mask_dir=None,
    require_uncertain=False, fold=None,
    model="m1", base_channels=32,
    img_h=512, img_w=1024, clahe=True,
    epochs=100, batch_size=4, lr=3e-4, weight_decay=1e-4, scheduler="cosine",
    loss="dice_bce", dice_weight=0.5, bce_weight=0.5, pos_weight=1.0,
    monitor="dice", patience=20, threshold=0.5, amp=True, grad_clip=1.0,
    seed=42, num_workers=2, save_dir="runs/m1", overwrite=False, resume=None,
    quick_test=False, overfit_batches=0, max_train_batches=None, deterministic=True,
)

# Backwards compatibility: old code imported this name from src.train
masked_bce_with_logits_loss = masked_bce_with_logits


def set_seed(seed: int = 42, deterministic: bool = True) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = deterministic
    torch.backends.cudnn.benchmark = not deterministic


def detect_device() -> torch.device:
    if torch.cuda.is_available():
        d = torch.device("cuda")
        p = torch.cuda.get_device_properties(0)
        print(f"[device] CUDA {p.name}, {p.total_memory / 1024 ** 3:.1f} GB, torch {torch.__version__}")
    elif getattr(torch.backends, "mps", None) and torch.backends.mps.is_available():
        d = torch.device("mps")
        print("[device] Apple MPS")
    else:
        d = torch.device("cpu")
        print("[device] CPU (training will be slow)")
    return d


def environment_info() -> Dict[str, Any]:
    info = {"python": sys.version.split()[0], "torch": torch.__version__, "platform": platform.platform(),
            "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None}
    try:
        import subprocess
        info["git_commit"] = subprocess.check_output(["git", "-C", str(_ROOT), "rev-parse", "HEAD"],
                                                     stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        info["git_commit"] = None
    return info


def build_model(cfg: Dict[str, Any]) -> nn.Module:
    v = MODEL_VARIANTS[cfg["model"]]
    model = get_model(in_channels=3, out_channels=1, base_channels=cfg["base_channels"],
                      use_attention=v["use_attention"], use_residual=v["use_residual"])
    return model


def _forward_loss(model, criterion, batch, device, use_amp):
    images = batch["image"].to(device, non_blocking=True)
    masks = batch["mask"].to(device, non_blocking=True)
    valid = batch["valid_mask"].to(device, non_blocking=True)
    with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
        logits = model(images)
    loss = criterion(logits.float(), masks, valid)
    return logits.float(), masks, valid, loss


def train_one_epoch(model, loader, criterion, optimizer, scaler, device, use_amp=False,
                    max_batches: Optional[int] = None, grad_clip: float = 0.0, threshold: float = 0.5):
    """One pass over the training loader. Returns (metrics, n_optimizer_steps)."""
    model.train()
    tracker = MetricTracker(threshold)
    steps = 0
    for i, batch in enumerate(loader):
        if max_batches is not None and i >= max_batches:
            break
        if batch["valid_mask"].sum() == 0:
            continue  # nothing to learn from; no backward, no step
        optimizer.zero_grad(set_to_none=True)
        logits, masks, valid, loss = _forward_loss(model, criterion, batch, device, use_amp)
        if not torch.isfinite(loss):
            print(f"  [!] non-finite loss at batch {i}; skipped")
            continue
        scaler.scale(loss).backward()
        if grad_clip and grad_clip > 0:
            scaler.unscale_(optimizer)
            nn.utils.clip_grad_norm_(model.parameters(), grad_clip)
        scale_before = scaler.get_scale()
        scaler.step(optimizer)
        scaler.update()
        # With AMP an overflow makes GradScaler skip the step and lower the scale.
        if not scaler.is_enabled() or scaler.get_scale() >= scale_before:
            steps += 1
        tracker.update_batch(loss.item(), logits.detach(), masks, valid)
    return tracker.get_averages(), steps


@torch.no_grad()
def evaluate_one_epoch(model, loader, criterion, device, use_amp=False, max_batches=None, threshold=0.5):
    model.eval()
    tracker = MetricTracker(threshold)
    for i, batch in enumerate(loader):
        if max_batches is not None and i >= max_batches:
            break
        logits, masks, valid, loss = _forward_loss(model, criterion, batch, device, use_amp)
        tracker.update_batch(loss.item() if valid.sum() > 0 else None, logits, masks, valid)
    return tracker.get_averages()


def plot_training_history(history: List[Dict[str, Any]], save_path: Path, monitor: str = "dice") -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    df = pd.DataFrame(history)
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5), dpi=130)
    for ax, key, title in zip(axes, ["loss", "dice", "iou"], ["Loss", "Dice (per-image mean)", "IoU"]):
        ax.plot(df["epoch"], df[f"train_{key}"], label="train", lw=2)
        ax.plot(df["epoch"], df[f"val_{key}"], label="val", lw=2, ls="--")
        ax.set_title(title)
        ax.set_xlabel("epoch")
        ax.grid(alpha=0.3)
        ax.legend()
    fig.suptitle("Metrics vs dataset annotations (not clinically verified ground truth)", fontsize=9)
    plt.tight_layout()
    plt.savefig(save_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def train_model(cfg: Dict[str, Any]) -> List[Dict[str, Any]]:
    cfg = {**DEFAULTS, **cfg}
    save_dir = Path(cfg["save_dir"])
    if (save_dir / "best_model.pth").exists() and not cfg["overwrite"] and not cfg["resume"]:
        raise FileExistsError(f"{save_dir} already holds a checkpoint. Use a new --save-dir, "
                              f"--resume, or --overwrite.")
    save_dir.mkdir(parents=True, exist_ok=True)

    set_seed(cfg["seed"], cfg["deterministic"])
    device = detect_device()
    use_amp = bool(cfg["amp"]) and device.type == "cuda"

    if cfg["quick_test"]:
        cfg.update(epochs=1, max_train_batches=2)
    print("Loading data...")
    train_loader, val_loader, _ = get_dataloaders(
        workspace_root=cfg["workspace_root"], splits_dir=cfg["data_dir"], manifest_csv=cfg["manifest"],
        target_size=(cfg["img_h"], cfg["img_w"]), batch_size=cfg["batch_size"],
        num_workers=cfg["num_workers"], apply_clahe=cfg["clahe"],
        uncertain_mask_dir=cfg["uncertain_mask_dir"], require_uncertain=cfg["require_uncertain"],
        seed=cfg["seed"], fold=cfg["fold"], pin_memory=device.type == "cuda",
    )
    if cfg["overfit_batches"]:
        # Sanity check: train AND validate on the same few training batches, no augmentation.
        from torch.utils.data import DataLoader, Subset
        from src.data.transforms import DentalPreprocessTransform
        ds = train_loader.dataset
        ds.transform = DentalPreprocessTransform(target_size=(cfg["img_h"], cfg["img_w"]), apply_clahe_flag=cfg["clahe"])
        n = min(len(ds), cfg["overfit_batches"] * cfg["batch_size"])
        sub = Subset(ds, list(range(n)))
        train_loader = DataLoader(sub, batch_size=cfg["batch_size"], shuffle=False)
        val_loader = DataLoader(sub, batch_size=cfg["batch_size"], shuffle=False)
        cfg["patience"] = 10 ** 9
        print(f"[overfit] {n} training images used for both train and val")

    model = build_model(cfg).to(device)
    n_params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Model: {MODEL_VARIANTS[cfg['model']]['name']}, base_channels={cfg['base_channels']}, "
          f"params={n_params:,}")

    criterion = MaskedSegLoss(cfg["loss"], cfg["dice_weight"], cfg["bce_weight"], cfg["pos_weight"])
    optimizer = torch.optim.AdamW(model.parameters(), lr=cfg["lr"], weight_decay=cfg["weight_decay"])
    if cfg["scheduler"] == "plateau":
        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, mode="max", factor=0.5, patience=5,
                                                               min_lr=1e-6)
    elif cfg["scheduler"] == "cosine":
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=cfg["epochs"], eta_min=1e-6)
    else:
        scheduler = None
    scaler = torch.amp.GradScaler("cuda", enabled=use_amp)

    start_epoch, best, history, no_improve = 1, -math.inf, [], 0
    if cfg["resume"]:
        ck = torch.load(cfg["resume"], map_location=device, weights_only=False)
        model.load_state_dict(ck["model_state_dict"])
        optimizer.load_state_dict(ck["optimizer_state_dict"])
        if scheduler is not None and ck.get("scheduler_state_dict"):
            scheduler.load_state_dict(ck["scheduler_state_dict"])
        start_epoch = ck["epoch"] + 1
        best = ck.get("best_metric", -math.inf)
        history = ck.get("history", [])
        print(f"Resumed from {cfg['resume']} at epoch {start_epoch}")

    model_meta = {"model": cfg["model"], "base_channels": cfg["base_channels"],
                  **{k: MODEL_VARIANTS[cfg["model"]][k] for k in ("use_attention", "use_residual")}}
    cfg_saved = {**cfg, "n_params": n_params, "model_meta": model_meta,
                 "metric_note": "Dice/IoU are measured against dataset annotations, "
                                "NOT clinically verified caries-lesion ground truth."}
    (save_dir / "config.json").write_text(json.dumps(cfg_saved, indent=2, default=str))
    (save_dir / "environment.json").write_text(json.dumps(environment_info(), indent=2))

    print(f"{'ep':>4} {'lr':>9} {'tr_loss':>8} {'tr_dice':>8} {'va_loss':>8} {'va_dice':>8} {'va_iou':>7} "
          f"{'va_rec':>7} {'sec':>6}")
    t_start = time.time()
    for epoch in range(start_epoch, cfg["epochs"] + 1):
        t0 = time.time()
        tr, steps = train_one_epoch(model, train_loader, criterion, optimizer, scaler, device, use_amp,
                                    cfg["max_train_batches"], cfg["grad_clip"], cfg["threshold"])
        va = evaluate_one_epoch(model, val_loader, criterion, device, use_amp,
                                cfg["max_train_batches"] if cfg["quick_test"] else None, cfg["threshold"])
        score = va.get(cfg["monitor"], float("nan"))
        if scheduler is not None and steps > 0:
            if isinstance(scheduler, torch.optim.lr_scheduler.ReduceLROnPlateau):
                scheduler.step(score if not math.isnan(score) else -1.0)
            else:
                scheduler.step()
        lr = optimizer.param_groups[0]["lr"]
        rec = {"epoch": epoch, "lr": lr, "optimizer_steps": steps, "epoch_time_sec": time.time() - t0}
        rec.update({f"train_{k}": tr[k] for k in ("loss", "dice", "iou", "precision", "recall")})
        rec.update({f"val_{k}": va[k] for k in ("loss", "dice", "iou", "precision", "recall", "specificity",
                                                "pooled_dice", "dice_lesion_images")})
        history.append(rec)
        print(f"{epoch:>4} {lr:>9.2e} {tr['loss']:>8.4f} {tr['dice']:>8.4f} {va['loss']:>8.4f} "
              f"{va['dice']:>8.4f} {va['iou']:>7.4f} {va['recall']:>7.4f} {rec['epoch_time_sec']:>6.1f}")

        state = {"epoch": epoch, "model_state_dict": model.state_dict(),
                 "optimizer_state_dict": optimizer.state_dict(),
                 "scheduler_state_dict": scheduler.state_dict() if scheduler is not None else None,
                 "val_metrics": va, "monitor": cfg["monitor"], "config": cfg_saved, "model_meta": model_meta,
                 "args": {**cfg, "no_attention": not model_meta["use_attention"],
                          "no_residual": not model_meta["use_residual"]},
                 "history": history}
        if not math.isnan(score) and score > best:
            best, no_improve = score, 0
            torch.save({**state, "best_metric": best, "best_val_dice": va["dice"]}, save_dir / "best_model.pth")
            print(f"       new best val {cfg['monitor']} = {best:.4f}")
        else:
            no_improve += 1
        torch.save({**state, "best_metric": best}, save_dir / "latest_model.pth")
        pd.DataFrame(history).to_csv(save_dir / "training_history.csv", index=False)
        if no_improve >= cfg["patience"]:
            print(f"Early stopping: no {cfg['monitor']} improvement for {cfg['patience']} epochs.")
            break

    total = time.time() - t_start
    summary = {"best_val_metric": best, "monitor": cfg["monitor"], "epochs_run": len(history),
               "total_time_min": total / 60}
    (save_dir / "training_history.json").write_text(json.dumps({"summary": summary, "history": history},
                                                               indent=2, default=str))
    try:
        plot_training_history(history, save_dir / "learning_curves.png", cfg["monitor"])
    except Exception as e:  # plotting must never lose a finished run
        print(f"[!] could not plot curves: {e}")
    print(f"Done in {total / 60:.1f} min. Best val {cfg['monitor']}: {best:.4f}. Outputs in {save_dir}")
    return history


def parse_args(argv=None) -> Dict[str, Any]:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--config", help="JSON file with any of the options below (CLI flags win)")
    p.add_argument("--manifest", help="manifest.csv from scripts/prepare_data.py")
    p.add_argument("--data-dir", help="legacy: folder with train.csv/val.csv/test.csv")
    p.add_argument("--workspace-root", help="base folder for relative paths in CSVs")
    p.add_argument("--uncertain-mask-dir")
    p.add_argument("--require-uncertain", action="store_true", default=None)
    p.add_argument("--fold", type=int, help="cross-validation fold to use as validation")
    p.add_argument("--model", choices=list(MODEL_VARIANTS))
    p.add_argument("--no-attention", action="store_true", help="legacy alias (with --no-residual) for picking m2/m3/m4")
    p.add_argument("--no-residual", action="store_true")
    p.add_argument("--base-channels", type=int)
    p.add_argument("--img-h", type=int)
    p.add_argument("--img-w", type=int)
    p.add_argument("--no-clahe", dest="clahe", action="store_false", default=None)
    p.add_argument("--epochs", type=int)
    p.add_argument("--batch-size", type=int)
    p.add_argument("--lr", type=float)
    p.add_argument("--weight-decay", type=float)
    p.add_argument("--scheduler", choices=["cosine", "plateau", "none"])
    p.add_argument("--loss", choices=["bce", "dice_bce", "focal_tversky", "focal_tversky_bce"])
    p.add_argument("--dice-weight", type=float)
    p.add_argument("--bce-weight", type=float)
    p.add_argument("--pos-weight", type=float)
    p.add_argument("--monitor", choices=["dice", "pooled_dice", "dice_lesion_images", "iou"])
    p.add_argument("--patience", type=int)
    p.add_argument("--threshold", type=float)
    p.add_argument("--no-amp", dest="amp", action="store_false", default=None)
    p.add_argument("--grad-clip", type=float)
    p.add_argument("--seed", type=int)
    p.add_argument("--num-workers", type=int)
    p.add_argument("--save-dir")
    p.add_argument("--overwrite", action="store_true", default=None)
    p.add_argument("--resume")
    p.add_argument("--quick-test", action="store_true", default=None)
    p.add_argument("--overfit-batches", type=int)
    p.add_argument("--max-train-batches", type=int)
    a = vars(p.parse_args(argv))
    cfg: Dict[str, Any] = {}
    cfg_path = a.pop("config")
    if cfg_path:
        cfg.update(json.loads(Path(cfg_path).read_text()))
    no_att, no_res = a.pop("no_attention"), a.pop("no_residual")
    if a.get("model") is None and (no_att or no_res):
        a["model"] = {(False, False): "m1", (True, False): "m2", (False, True): "m3", (True, True): "m4"}[(no_att, no_res)]
    cfg.update({k: v for k, v in a.items() if v is not None})
    return cfg


if __name__ == "__main__":
    train_model(parse_args())
