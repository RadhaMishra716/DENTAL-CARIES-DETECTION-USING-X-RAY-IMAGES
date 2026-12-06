"""Explainability for the segmentation models: Grad-CAM and attention-gate maps.

Grad-CAM for segmentation (Vinogradova et al., 2020): the target score is the
sum of logits inside the predicted lesion region (or the whole image if the
model predicts nothing), back-propagated to a chosen layer.

Usage::

    python src/explain.py --checkpoint runs/m1/best_model.pth --manifest .../manifest.csv \
        --split val --n 6 --out-dir runs/m1/explain

These maps show where the model looked. They do not prove clinical reasoning.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import torch
import torch.nn as nn

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from src.data.dataset import DentalCariesDataset, load_split_frames  # noqa: E402
from src.data.transforms import DentalPreprocessTransform  # noqa: E402
from src.evaluate import load_checkpoint_model  # noqa: E402
from src.models.unet import AttentionGate  # noqa: E402


def _get_layer(model: nn.Module, name: str) -> nn.Module:
    mod = model
    for part in name.split("."):
        mod = getattr(mod, part)
    return mod


def grad_cam(model: nn.Module, image: torch.Tensor, layer: str = "up4", threshold: float = 0.5) -> Dict[str, np.ndarray]:
    """Return {"cam": HxW in [0,1], "prob": HxW} for one image tensor (3,H,W)."""
    model.eval()
    target_layer = _get_layer(model, layer)
    store: Dict[str, torch.Tensor] = {}
    h1 = target_layer.register_forward_hook(lambda m, i, o: store.__setitem__("act", o))
    h2 = target_layer.register_full_backward_hook(lambda m, gi, go: store.__setitem__("grad", go[0]))
    try:
        x = image[None].requires_grad_(False)
        logits = model(x)
        prob = torch.sigmoid(logits)
        region = (prob > threshold).float()
        if region.sum() == 0:
            region = torch.ones_like(region)
        score = (logits * region).sum()
        model.zero_grad()
        score.backward()
        act, grad = store["act"][0], store["grad"][0]
        weights = grad.mean(dim=(1, 2), keepdim=True)
        cam = torch.relu((weights * act).sum(0))
        cam = torch.nn.functional.interpolate(cam[None, None], size=x.shape[-2:], mode="bilinear",
                                              align_corners=False)[0, 0]
        cam = cam / cam.max().clamp_min(1e-8)
    finally:
        h1.remove()
        h2.remove()
    return {"cam": cam.detach().cpu().numpy(), "prob": prob[0, 0].detach().cpu().numpy()}


@torch.no_grad()
def attention_maps(model: nn.Module, image: torch.Tensor) -> List[np.ndarray]:
    """Attention coefficients (alpha) of every attention gate, upsampled to input size."""
    maps: List[torch.Tensor] = []
    hooks = []
    for m in model.modules():
        if isinstance(m, AttentionGate):
            hooks.append(m.psi.register_forward_hook(lambda mod, i, o: maps.append(o)))
    try:
        model(image[None])
    finally:
        for h in hooks:
            h.remove()
    size = image.shape[-2:]
    return [torch.nn.functional.interpolate(a, size=size, mode="bilinear", align_corners=False)[0, 0].cpu().numpy()
            for a in maps]


def run(checkpoint: str, split: str = "val", manifest: Optional[str] = None, data_dir: str = "splits",
        workspace_root: Optional[str] = None, n: int = 6, out_dir: str = "explain", layer: str = "up4",
        threshold: float = 0.5) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, meta, cfg, _ = load_checkpoint_model(checkpoint, device)
    tf = DentalPreprocessTransform(target_size=(int(cfg.get("img_h", 512)), int(cfg.get("img_w", 1024))),
                                   apply_clahe_flag=bool(cfg.get("clahe", True)))
    frames = load_split_frames(manifest, workspace_root or cfg.get("workspace_root"), data_dir)
    ds = DentalCariesDataset(dataframe=frames[split], workspace_root=workspace_root or cfg.get("workspace_root"),
                             transform=tf)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for i in range(min(n, len(ds))):
        item = ds[i]
        x = item["image"].to(device)
        g = grad_cam(model, x, layer, threshold)
        atts = attention_maps(model, x) if meta.get("use_attention") else []
        disp = x.cpu().numpy().transpose(1, 2, 0)
        disp = (disp - disp.min()) / (disp.max() - disp.min() + 1e-8)
        cols = 4 + (1 if atts else 0)
        fig, ax = plt.subplots(1, cols, figsize=(5 * cols, 3.2), dpi=110)
        ax[0].imshow(disp); ax[0].set_title(item["unique_id"])
        ax[1].imshow(item["mask"][0].numpy(), cmap="gray"); ax[1].set_title("annotation")
        ax[2].imshow(disp); ax[2].imshow(g["prob"], cmap="magma", alpha=0.5, vmin=0, vmax=1); ax[2].set_title("probability")
        ax[3].imshow(disp); ax[3].imshow(g["cam"], cmap="jet", alpha=0.45); ax[3].set_title(f"Grad-CAM ({layer})")
        if atts:
            ax[4].imshow(disp); ax[4].imshow(atts[-1], cmap="viridis", alpha=0.5); ax[4].set_title("attention gate (finest)")
        for a in ax:
            a.axis("off")
        plt.tight_layout()
        plt.savefig(out / f"{item['unique_id']}_explain.png", bbox_inches="tight")
        plt.close(fig)
    print(f"Saved {min(n, len(ds))} explanation panels to {out}")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--checkpoint", required=True)
    p.add_argument("--split", choices=["train", "val", "test"], default="val")
    p.add_argument("--manifest")
    p.add_argument("--data-dir", default="splits")
    p.add_argument("--workspace-root")
    p.add_argument("--n", type=int, default=6)
    p.add_argument("--out-dir", default="explain")
    p.add_argument("--layer", default="up4")
    p.add_argument("--threshold", type=float, default=0.5)
    a = p.parse_args()
    run(a.checkpoint, a.split, a.manifest, a.data_dir, a.workspace_root, a.n, a.out_dir, a.layer, a.threshold)
