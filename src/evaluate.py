"""Evaluate a trained checkpoint.

Two modes
---------
1. Threshold sweep (validation only)::

    python src/evaluate.py --checkpoint runs/m1/best_model.pth --manifest .../manifest.csv \
        --split val --threshold-sweep --out-dir runs/m1/eval_val

2. Fixed-threshold evaluation. The test split additionally needs
   ``--confirm-test`` so it is never evaluated by accident::

    python src/evaluate.py --checkpoint runs/m1/best_model.pth --manifest .../manifest.csv \
        --split test --threshold 0.45 --confirm-test --out-dir runs/m1/eval_test

Metrics are computed at the image's **native resolution** (probabilities are
upsampled back to the original size) unless ``--model-resolution`` is given.
Every report states: dataset, split, mask source, threshold and that the
metrics are measured against dataset annotations, not clinically verified
lesion ground truth.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import cv2
import numpy as np
import pandas as pd
import torch

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.data.dataset import DentalCariesDataset, load_split_frames  # noqa: E402
from src.data.transforms import DentalPreprocessTransform  # noqa: E402
from src.metrics.metrics import lesion_level_counts, metrics_from_counts  # noqa: E402
from src.models.unet import get_model  # noqa: E402

QUALIFICATION = ("Dice/IoU are measured against the dataset's available mask annotations, "
                 "NOT clinically verified caries-lesion ground truth.")


def load_checkpoint_model(path: str, device: torch.device):
    ck = torch.load(path, map_location=device, weights_only=False)
    meta = ck.get("model_meta")
    if meta is None:  # checkpoints written by the old train.py
        a = ck.get("args", {})
        meta = {"base_channels": a.get("base_channels", 16),
                "use_attention": not a.get("no_attention", False),
                "use_residual": not a.get("no_residual", False)}
    model = get_model(base_channels=meta["base_channels"], use_attention=meta["use_attention"],
                      use_residual=meta["use_residual"])
    model.load_state_dict(ck["model_state_dict"])
    model.to(device).eval()
    cfg = ck.get("config", ck.get("args", {}))
    return model, meta, cfg, ck


@torch.no_grad()
def collect_probabilities(model, dataset: DentalCariesDataset, device, native: bool = True,
                          amp: bool = True) -> List[Dict[str, Any]]:
    """Run inference once; return per-image probability maps and targets."""
    records = []
    use_amp = amp and device.type == "cuda"
    for i in range(len(dataset)):
        item = dataset[i]
        x = item["image"][None].to(device)
        with torch.autocast(device_type=device.type, dtype=torch.float16, enabled=use_amp):
            logits = model(x)
        prob = torch.sigmoid(logits.float())[0, 0].cpu().numpy()
        if native:
            gt = item["original_mask"].astype(np.uint8)
            h, w = gt.shape
            prob = cv2.resize(prob, (w, h), interpolation=cv2.INTER_LINEAR)
            valid = item["valid_mask"][0].numpy()
            valid = cv2.resize(valid, (w, h), interpolation=cv2.INTER_NEAREST)
            image = item["original_image"]
        else:
            gt = item["mask"][0].numpy().astype(np.uint8)
            valid = item["valid_mask"][0].numpy()
            image = None
        row = dataset.df.iloc[i]
        records.append({"unique_id": item["unique_id"], "subset": row.get("subset", ""),
                        "probs": prob.astype(np.float16), "gt": gt, "valid": valid.astype(np.uint8),
                        "image": image})
    return records


def per_image_metrics(records, threshold: float) -> pd.DataFrame:
    rows = []
    for r in records:
        pred = r["probs"].astype(np.float32) > threshold
        v = r["valid"] > 0
        gt = r["gt"] > 0
        tp = float((pred & gt & v).sum())
        fp = float((pred & ~gt & v).sum())
        fn = float((~pred & gt & v).sum())
        tn = float((~pred & ~gt & v).sum())
        m = metrics_from_counts(tp, fp, fn, tn)
        m.update(lesion_level_counts(pred.astype(np.uint8), gt.astype(np.uint8), v.astype(np.uint8)))
        m.update(unique_id=r["unique_id"], subset=r["subset"], tp=tp, fp=fp, fn=fn, tn=tn,
                 n_valid=float(v.sum()), has_lesion=bool((gt & v).any()),
                 lesion_area_px=float((gt & v).sum()))
        rows.append(m)
    return pd.DataFrame(rows)


def bootstrap_ci(values: np.ndarray, n: int = 2000, seed: int = 0, alpha: float = 0.05):
    values = values[~np.isnan(values)]
    if values.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.RandomState(seed)
    means = [rng.choice(values, size=values.size, replace=True).mean() for _ in range(n)]
    return (float(np.percentile(means, 100 * alpha / 2)), float(np.percentile(means, 100 * (1 - alpha / 2))))


def aggregate(df: pd.DataFrame) -> Dict[str, Any]:
    df = df[df["n_valid"] > 0]
    out: Dict[str, Any] = {"n_images": int(len(df)), "n_images_with_lesion": int(df["has_lesion"].sum())}
    for k in ("dice", "iou", "precision", "recall", "specificity"):
        vals = df[k].to_numpy(dtype=float)
        out[f"mean_{k}"] = float(np.nanmean(vals)) if np.isfinite(vals).any() else float("nan")
        out[f"ci95_{k}"] = bootstrap_ci(vals)
    les = df[df["has_lesion"]]
    out["mean_dice_lesion_images"] = float(les["dice"].mean()) if len(les) else float("nan")
    tp, fp, fn, tn = (df[c].sum() for c in ("tp", "fp", "fn", "tn"))
    pooled = metrics_from_counts(tp, fp, fn, tn)
    out.update({f"pooled_{k}": v for k, v in pooled.items()})
    n_les = df["n_lesions"].sum()
    out["lesion_detection_recall"] = float(df["n_detected"].sum() / n_les) if n_les else float("nan")
    out["fp_regions_per_image"] = float(df["n_fp_regions"].mean()) if len(df) else float("nan")
    return out


def save_overlay(r: Dict[str, Any], threshold: float, path: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    img = r["image"] if r["image"] is not None else np.zeros((*r["gt"].shape, 3), np.uint8)
    pred = r["probs"].astype(np.float32) > threshold
    gt = r["gt"] > 0
    err = np.zeros((*gt.shape, 3), np.uint8)
    err[pred & gt] = (0, 200, 0)       # true positive: green
    err[pred & ~gt] = (230, 40, 40)    # false positive: red
    err[~pred & gt] = (40, 90, 255)    # missed lesion: blue
    fig, ax = plt.subplots(1, 3, figsize=(18, 4.5), dpi=110)
    ax[0].imshow(img)
    ax[0].set_title(r["unique_id"])
    ax[1].imshow(img)
    ax[1].imshow(r["probs"].astype(np.float32), cmap="magma", alpha=0.45, vmin=0, vmax=1)
    ax[1].set_title("probability")
    ax[2].imshow(img)
    ax[2].imshow(err, alpha=0.55)
    ax[2].set_title(f"green TP, red FP, blue FN (t={threshold:.2f})")
    for a in ax:
        a.axis("off")
    plt.tight_layout()
    plt.savefig(path, bbox_inches="tight")
    plt.close(fig)


def run_evaluation(checkpoint: str, split: str, manifest: Optional[str] = None, data_dir: str = "splits",
                   workspace_root: Optional[str] = None, out_dir: str = "eval", threshold: float = 0.5,
                   threshold_sweep: bool = False, sweep: tuple = (0.1, 0.9, 0.05), confirm_test: bool = False,
                   native: bool = True, uncertain_mask_dir: Optional[str] = None, n_overlays: int = 8,
                   ) -> Dict[str, Any]:
    if split == "test" and threshold_sweep:
        raise ValueError("Threshold sweep on the test split is not allowed. Sweep on val, then fix the threshold.")
    if split == "test" and not confirm_test:
        raise PermissionError("Evaluating the test split requires --confirm-test (do it once, at the end).")
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, meta, cfg, ck = load_checkpoint_model(checkpoint, device)
    img_h, img_w = int(cfg.get("img_h", 512)), int(cfg.get("img_w", 1024))
    clahe = bool(cfg.get("clahe", True))

    frames = load_split_frames(manifest, workspace_root or cfg.get("workspace_root"), data_dir)
    ds = DentalCariesDataset(dataframe=frames[split], workspace_root=workspace_root or cfg.get("workspace_root"),
                             transform=DentalPreprocessTransform(target_size=(img_h, img_w), apply_clahe_flag=clahe),
                             return_raw=True, uncertain_mask_dir=uncertain_mask_dir or cfg.get("uncertain_mask_dir"))
    print(f"Evaluating {checkpoint} on {split}: {len(ds)} images (excluded {ds.excluded or 'none'})")
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    records = collect_probabilities(model, ds, device, native=native)

    mask_source = frames[split]["mask_source"].iloc[0] if "mask_source" in frames[split] and len(ds) else "unknown"
    report: Dict[str, Any] = {
        "checkpoint": str(checkpoint), "epoch": ck.get("epoch"), "model_meta": meta, "split": split,
        "n_images": len(ds), "mask_source": mask_source, "resolution": "native" if native else f"{img_h}x{img_w}",
        "qualification": QUALIFICATION,
    }
    if threshold_sweep:
        ts = np.round(np.arange(sweep[0], sweep[1] + 1e-9, sweep[2]), 4)
        rows = []
        for t in ts:
            agg = aggregate(per_image_metrics(records, float(t)))
            rows.append({"threshold": float(t), **{k: v for k, v in agg.items() if not k.startswith("ci95")}})
            print(f"  t={t:.2f}  dice={agg['mean_dice']:.4f}  iou={agg['mean_iou']:.4f}  "
                  f"recall={agg['mean_recall']:.4f}")
        sweep_df = pd.DataFrame(rows)
        sweep_df.to_csv(out / "threshold_sweep.csv", index=False)
        best = sweep_df.loc[sweep_df["mean_dice"].idxmax()]
        threshold = float(best["threshold"])
        report["threshold_sweep"] = {"best_threshold": threshold, "best_mean_dice": float(best["mean_dice"])}
        try:
            import matplotlib
            matplotlib.use("Agg")
            import matplotlib.pyplot as plt
            plt.figure(figsize=(7, 4), dpi=120)
            for k in ("mean_dice", "mean_iou", "mean_recall", "mean_precision"):
                plt.plot(sweep_df["threshold"], sweep_df[k], marker="o", label=k)
            plt.axvline(threshold, color="k", ls=":")
            plt.xlabel("threshold")
            plt.legend()
            plt.grid(alpha=0.3)
            plt.title(f"Validation threshold sweep (best {threshold:.2f})")
            plt.savefig(out / "threshold_sweep.png", bbox_inches="tight")
            plt.close()
        except Exception as e:
            print(f"[!] sweep plot failed: {e}")

    per = per_image_metrics(records, threshold)
    per.to_csv(out / f"per_image_{split}.csv", index=False)
    report["threshold"] = threshold
    report["metrics"] = aggregate(per)
    if "subset" in per and per["subset"].nunique() > 1:
        report["per_subset"] = {s: aggregate(g) for s, g in per.groupby("subset")}
    les = per[per["has_lesion"]]
    if len(les) >= 4:
        q = pd.qcut(les["lesion_area_px"], q=min(3, les["lesion_area_px"].nunique()), duplicates="drop")
        report["dice_by_lesion_area_tercile"] = {str(k): float(v) for k, v in les.groupby(q, observed=True)["dice"].mean().items()}

    if n_overlays:
        ov = out / "overlays"
        ov.mkdir(exist_ok=True)
        order = per.sort_values("dice")["unique_id"].tolist()
        pick = order[: n_overlays // 2] + order[-(n_overlays - n_overlays // 2):]
        by_id = {r["unique_id"]: r for r in records}
        for uid in dict.fromkeys(pick):
            save_overlay(by_id[uid], threshold, ov / f"{uid}.png")

    (out / f"report_{split}.json").write_text(json.dumps(report, indent=2, default=str))
    m = report["metrics"]
    print(json.dumps({k: m[k] for k in ("n_images", "mean_dice", "ci95_dice", "mean_iou", "mean_precision",
                                         "mean_recall", "pooled_dice", "lesion_detection_recall",
                                         "fp_regions_per_image")}, indent=2, default=str))
    print(f"threshold={threshold}  |  {QUALIFICATION}")
    print(f"Saved to {out}")
    return report


def parse_args(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--split", choices=["val", "test"], default="val")
    p.add_argument("--manifest")
    p.add_argument("--data-dir", default="splits")
    p.add_argument("--workspace-root")
    p.add_argument("--out-dir", default="eval")
    p.add_argument("--threshold", type=float, default=0.5)
    p.add_argument("--threshold-sweep", action="store_true")
    p.add_argument("--sweep-start", type=float, default=0.1)
    p.add_argument("--sweep-end", type=float, default=0.9)
    p.add_argument("--sweep-step", type=float, default=0.05)
    p.add_argument("--confirm-test", action="store_true")
    p.add_argument("--model-resolution", action="store_true", help="score at model input size instead of native")
    p.add_argument("--uncertain-mask-dir")
    p.add_argument("--n-overlays", type=int, default=8)
    return p.parse_args(argv)


if __name__ == "__main__":
    a = parse_args()
    run_evaluation(a.checkpoint, a.split, a.manifest, a.data_dir, a.workspace_root, a.out_dir, a.threshold,
                   a.threshold_sweep, (a.sweep_start, a.sweep_end, a.sweep_step), a.confirm_test,
                   not a.model_resolution, a.uncertain_mask_dir, a.n_overlays)
