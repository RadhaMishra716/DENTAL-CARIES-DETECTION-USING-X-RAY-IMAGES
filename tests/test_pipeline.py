"""End-to-end tests on synthetic data: prepare -> load -> train -> evaluate -> explain."""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import torch

from src.data.dataset import DentalCariesDataset, get_dataloaders
from src.data.prepare import PrepareConfig, assign_groups, prepare
from src.data.transforms import DentalTrainAugmentTransform
from src.losses.masked import MaskedSegLoss, masked_bce_with_logits
from src.metrics.metrics import MetricTracker, confusion_counts, metrics_from_counts
from src.models.unet import get_model

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- prepare / split
def test_duplicates_share_a_group(prepared):
    inv = prepared["inv"]
    a = inv[inv["stem"] == "cate1_te000"]["group_id"].item()
    b = inv[inv["stem"] == "cate1_tr000"]["group_id"].item()
    assert a == b, "exact duplicate Test/Train images must be in the same group"


def test_no_group_or_hash_crosses_splits(prepared):
    m = prepared["manifest"]
    assert (m.groupby("group_id")["split"].nunique() == 1).all()
    assert (m.groupby("sha256")["split"].nunique() == 1).all()
    assert set(m["split"]) == {"train", "val", "test"}


def test_pseudo_masks_never_used(prepared, fake_dataset, tmp_path):
    assert not prepared["manifest"]["mask_path"].str.contains("_pseudo").any()
    _, m_folder, info = prepare(PrepareConfig(data_root=fake_dataset, out_dir=tmp_path, mask_source="folder",
                                              seed=7), verbose=False)
    assert not m_folder["mask_path"].str.contains("_pseudo").any()
    assert info["summary"]["excluded_reasons"].get("no folder mask", 0) == 1


def test_coco_rasterisation_matches_folder_masks(prepared):
    inv = prepared["inv"]
    d = inv["dice_coco_vs_folder"].dropna()
    assert len(d) > 10 and (d > 0.95).all()


def test_split_is_deterministic(fake_dataset, tmp_path):
    a = prepare(PrepareConfig(data_root=fake_dataset, out_dir=tmp_path / "a", seed=3), verbose=False)[1]
    b = prepare(PrepareConfig(data_root=fake_dataset, out_dir=tmp_path / "b", seed=3), verbose=False)[1]
    assert a["split"].tolist() == b["split"].tolist()


def test_assign_groups_near_duplicates():
    g = assign_groups(["a", "b", "c"], [0b1111, 0b1110, 0xFFFF0000], max_hamming=2)
    assert g[0] == g[1] != g[2]


# ---------------------------------------------------------------- data loading
def test_dataloaders_from_manifest(prepared):
    tr, va, te = get_dataloaders(manifest_csv=str(prepared["out"] / "manifest.csv"), target_size=(64, 128),
                                 batch_size=2, num_workers=0)
    b = next(iter(tr))
    assert b["image"].shape == (2, 3, 64, 128)
    assert b["mask"].shape == b["valid_mask"].shape == (2, 1, 64, 128)
    assert set(torch.unique(b["mask"]).tolist()) <= {0.0, 1.0}
    assert len(te.dataset) > 0 and len(va.dataset) > 0


def test_cross_validation_fold_keeps_test_out(prepared):
    m = pd.read_csv(prepared["out"] / "manifest.csv")
    tr, va, te = get_dataloaders(manifest_csv=str(prepared["out"] / "manifest.csv"), target_size=(32, 64),
                                 batch_size=2, fold=0)
    test_ids = set(m[m["split"] == "test"]["unique_id"])
    assert not test_ids & set(tr.dataset.df["unique_id"])
    assert not test_ids & set(va.dataset.df["unique_id"])


def test_valid_mask_follows_augmentation():
    """Uncertain region == lesion region: after any flip/affine they must still coincide."""
    rng = np.random.RandomState(0)
    img = rng.randint(0, 255, (94, 200, 3), np.uint8)
    mask = np.zeros((94, 200), np.uint8)
    mask[30:60, 40:90] = 1
    valid = 1 - mask
    tf = DentalTrainAugmentTransform(target_size=(64, 128), hflip_prob=1.0, affine_prob=1.0, seed=1)
    for _ in range(10):
        out = tf(img, mask, valid=valid)
        assert out["valid"].shape == out["mask"].shape
        assert (out["mask"] * out["valid"]).sum() == 0


def test_augmentation_is_seeded():
    np.random.seed(42)
    a = DentalTrainAugmentTransform(target_size=(8, 8)).rng.rand()
    np.random.seed(42)
    b = DentalTrainAugmentTransform(target_size=(8, 8)).rng.rand()
    assert a == b


def test_uncertain_masks_are_used(prepared, tmp_path):
    m = pd.read_csv(prepared["out"] / "manifest.csv")
    row = m.iloc[0]
    import cv2
    um = np.zeros((int(row["height"]), int(row["width"])), np.uint8)
    um[:, :20] = 255
    cv2.imwrite(str(tmp_path / f"{row['unique_id']}_uncertain_mask.png"), um)
    ds = DentalCariesDataset(dataframe=m.iloc[:1], uncertain_mask_dir=str(tmp_path))
    item = ds[0]
    assert item["has_uncertain_mask"] and item["valid_mask"][0, :, :20].sum() == 0
    strict = DentalCariesDataset(dataframe=m.iloc[:2], uncertain_mask_dir=str(tmp_path), require_uncertain=True)
    assert len(strict) == 1 and strict.excluded == {"missing_uncertain_mask": 1}


# ---------------------------------------------------------------- metrics / loss
def test_specificity_ignores_invalid_pixels():
    probs = torch.ones(1, 1, 10, 10)
    tgt = torch.zeros(1, 1, 10, 10)
    valid = torch.zeros(1, 1, 10, 10)
    valid[..., :2, :] = 1
    tp, fp, fn, tn, nv = confusion_counts(probs, tgt, valid)[0].tolist()
    assert (tp, fp, fn, tn, nv) == (0, 20, 0, 0, 20)
    assert metrics_from_counts(tp, fp, fn, tn)["specificity"] == 0.0


def test_empty_image_conventions():
    m = metrics_from_counts(0, 0, 0, 100)
    assert m["dice"] == 1.0 and np.isnan(m["precision"]) and np.isnan(m["recall"])


def test_tracker_per_image_mean():
    t = MetricTracker()
    logits = torch.full((2, 1, 4, 4), -10.0)
    logits[0, 0, :2] = 10.0
    tgt = torch.zeros(2, 1, 4, 4)
    tgt[0, 0, :2] = 1
    t.update_batch(0.5, logits, tgt)
    avg = t.get_averages()
    assert avg["dice"] == 1.0 and avg["n_images"] == 2 and avg["dice_lesion_images"] == 1.0


def test_masked_losses():
    logits = torch.randn(2, 1, 8, 8, requires_grad=True)
    tgt = (torch.rand(2, 1, 8, 8) > 0.7).float()
    zero = torch.zeros_like(tgt)
    assert masked_bce_with_logits(logits, tgt, zero).item() == 0.0
    for name in ("bce", "dice_bce", "focal_tversky", "focal_tversky_bce"):
        loss = MaskedSegLoss(name)(logits, tgt, torch.ones_like(tgt))
        loss.backward()
        assert torch.isfinite(loss) and logits.grad is not None


@pytest.mark.parametrize("att,res", [(True, True), (False, True), (True, False), (False, False)])
def test_model_variants_shape(att, res):
    m = get_model(base_channels=4, use_attention=att, use_residual=res).eval()
    with torch.no_grad():
        assert m(torch.randn(1, 3, 64, 128)).shape == (1, 1, 64, 128)


# ---------------------------------------------------------------- train / evaluate / explain
TINY = dict(model="m1", base_channels=4, img_h=48, img_w=96, batch_size=2, num_workers=0, amp=False,
            seed=0, lr=3e-3, scheduler="none")


def test_quick_training_run(prepared, tmp_path):
    from src.train import train_model
    hist = train_model({**TINY, "manifest": str(prepared["out"] / "manifest.csv"), "epochs": 2,
                        "save_dir": str(tmp_path / "run")})
    assert len(hist) == 2
    for f in ("best_model.pth", "latest_model.pth", "config.json", "training_history.csv", "learning_curves.png"):
        assert (tmp_path / "run" / f).exists(), f
    with pytest.raises(FileExistsError):
        train_model({**TINY, "manifest": str(prepared["out"] / "manifest.csv"), "epochs": 1,
                     "save_dir": str(tmp_path / "run")})


def test_overfit_sanity_check_learns(prepared, tmp_path):
    from src.train import train_model
    hist = train_model({**TINY, "manifest": str(prepared["out"] / "manifest.csv"), "epochs": 60,
                        "overfit_batches": 1, "base_channels": 8, "save_dir": str(tmp_path / "of")})
    assert hist[-1]["train_loss"] < hist[0]["train_loss"]
    assert max(h["val_dice"] for h in hist) > 0.6


def test_evaluate_and_explain(prepared, tmp_path):
    from src.evaluate import run_evaluation
    from src.explain import run as explain
    from src.train import train_model
    man = str(prepared["out"] / "manifest.csv")
    train_model({**TINY, "manifest": man, "epochs": 1, "save_dir": str(tmp_path / "r")})
    ck = str(tmp_path / "r" / "best_model.pth")
    rep = run_evaluation(ck, "val", manifest=man, out_dir=str(tmp_path / "ev"), threshold_sweep=True,
                         sweep=(0.3, 0.7, 0.2), n_overlays=2)
    assert "best_threshold" in rep["threshold_sweep"] and (tmp_path / "ev" / "report_val.json").exists()
    with pytest.raises(PermissionError):
        run_evaluation(ck, "test", manifest=man, out_dir=str(tmp_path / "t"))
    with pytest.raises(ValueError):
        run_evaluation(ck, "test", manifest=man, threshold_sweep=True, confirm_test=True)
    rep_t = run_evaluation(ck, "test", manifest=man, out_dir=str(tmp_path / "t"), confirm_test=True, n_overlays=0)
    assert rep_t["metrics"]["n_images"] > 0 and "NOT clinically" in rep_t["qualification"]
    explain(ck, "val", manifest=man, n=1, out_dir=str(tmp_path / "x"))
    assert list((tmp_path / "x").glob("*.png"))


def test_colab_notebook_is_valid_json():
    nb = ROOT / "notebooks" / "DCD_End_to_End_Colab.ipynb"
    data = json.loads(nb.read_text(encoding="utf-8"))
    assert data["nbformat"] == 4 and len(data["cells"]) > 10
    for c in data["cells"]:
        if c["cell_type"] != "code":
            continue
        # IPython magics (!cmd, %cd) are not Python; replace them by `pass` at the same indent.
        lines = []
        for line in "".join(c["source"]).splitlines():
            stripped = line.lstrip()
            lines.append(line[: len(line) - len(stripped)] + "pass" if stripped.startswith(("!", "%")) else line)
        compile("\n".join(lines), "<cell>", "exec")
