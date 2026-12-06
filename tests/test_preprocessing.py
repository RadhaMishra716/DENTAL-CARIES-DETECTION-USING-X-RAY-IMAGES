"""Unit and integration test suite for preprocessing and data loading."""

import sys
from pathlib import Path
import numpy as np
import torch

# Ensure src is in python path
root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root))

from src.data.transforms import (
    apply_clahe,
    resize_pair,
    normalize_image,
    DentalPreprocessTransform,
    DentalTrainAugmentTransform,
)
from src.data.dataset import DentalCariesDataset, get_dataloaders


def test_clahe():
    """Verify CLAHE behavior on 2D and 3D images."""
    print("Testing CLAHE...")
    img_gray = np.random.randint(50, 200, size=(100, 200), dtype=np.uint8)
    enhanced_gray = apply_clahe(img_gray, clip_limit=2.0)
    assert enhanced_gray.shape == img_gray.shape, "Grayscale shape mismatch"
    assert enhanced_gray.dtype == np.uint8, "Grayscale dtype mismatch"

    img_rgb = np.random.randint(50, 200, size=(100, 200, 3), dtype=np.uint8)
    enhanced_rgb = apply_clahe(img_rgb, clip_limit=2.0)
    assert enhanced_rgb.shape == img_rgb.shape, "RGB shape mismatch"
    assert enhanced_rgb.dtype == np.uint8, "RGB dtype mismatch"
    print("  -> CLAHE tests passed.")


def test_resize_pair():
    """Verify consistent resizing and binary mask integrity."""
    print("Testing resize_pair...")
    img = np.zeros((942, 2000, 3), dtype=np.uint8)
    mask = np.zeros((942, 2000), dtype=np.uint8)
    mask[200:400, 500:800] = 1

    target_size = (512, 1024)
    r_img, r_mask = resize_pair(img, mask, target_size=target_size)
    assert r_img.shape == (512, 1024, 3), f"Resized img shape mismatch: {r_img.shape}"
    assert r_mask.shape == (512, 1024), f"Resized mask shape mismatch: {r_mask.shape}"
    # Verify mask remains strictly binary {0, 1}
    unique_vals = np.unique(r_mask)
    assert set(unique_vals).issubset({0, 1}), f"Non-binary values in resized mask: {unique_vals}"
    print("  -> resize_pair tests passed.")


def test_normalization():
    """Verify ImageNet normalization math."""
    print("Testing normalize_image...")
    img = np.full((10, 10, 3), 255, dtype=np.uint8)
    norm = normalize_image(img)
    assert norm.dtype == np.float32, "Normalized image dtype should be float32"
    assert norm.shape == (10, 10, 3), "Normalized image shape mismatch"
    # When pixel=255 -> (1.0 - 0.485)/0.229 ≈ 2.2489
    expected_r = (1.0 - 0.485) / 0.229
    assert np.isclose(norm[0, 0, 0], expected_r, atol=1e-3), "Red channel normalization value mismatch"
    print("  -> Normalization tests passed.")


def test_transforms_determinism_and_alignment():
    """Verify deterministic val transform and synchronized train augmentations."""
    print("Testing transforms...")
    h, w = 512, 1024
    img = np.random.randint(0, 256, (942, 2000, 3), dtype=np.uint8)
    mask = np.zeros((942, 2000), dtype=np.uint8)
    mask[300:500, 800:1200] = 1

    # 1. Test Val Transform (must be 100% deterministic)
    val_tf = DentalPreprocessTransform(target_size=(h, w))
    res1 = val_tf(img, mask)
    res2 = val_tf(img, mask)

    assert torch.equal(res1["image"], res2["image"]), "Val transform is not deterministic!"
    assert torch.equal(res1["mask"], res2["mask"]), "Val mask is not deterministic!"
    assert res1["image"].shape == (3, h, w), f"Image tensor shape mismatch: {res1['image'].shape}"
    assert res1["mask"].shape == (1, h, w), f"Mask tensor shape mismatch: {res1['mask'].shape}"
    assert set(torch.unique(res1["mask"]).numpy()).issubset({0.0, 1.0}), "Val mask is not binary!"

    # 2. Test Train Transform (must preserve binary mask values)
    train_tf = DentalTrainAugmentTransform(target_size=(h, w))
    for seed in range(5):
        train_tf.rng = np.random.RandomState(seed)
        res_aug = train_tf(img, mask)
        assert res_aug["image"].shape == (3, h, w), "Train image tensor shape mismatch"
        assert res_aug["mask"].shape == (1, h, w), "Train mask tensor shape mismatch"
        mask_vals = set(torch.unique(res_aug["mask"]).numpy())
        assert mask_vals.issubset({0.0, 1.0}), f"Augmented mask contains non-binary values: {mask_vals}"

    print("  -> Transforms tests passed.")


import pytest


@pytest.mark.skipif(not (root / "splits" / "train.csv").exists(),
                    reason="needs the historical splits/ CSVs and dataset, which are not in the repository; "
                           "tests/test_pipeline.py covers loading on synthetic data")
def test_dataset_and_dataloaders():
    """Verify dataset loading and dataloader mini-batches."""
    print("Testing DentalCariesDataset and get_dataloaders...")
    train_loader, val_loader, test_loader = get_dataloaders(
        workspace_root=str(root),
        splits_dir="splits",
        target_size=(256, 512),  # quick size for fast testing
        batch_size=4,
        num_workers=0,
    )

    print(f"  Train batches: {len(train_loader)} (total {len(train_loader.dataset)} samples)")
    print(f"  Val batches:   {len(val_loader)} (total {len(val_loader.dataset)} samples)")
    print(f"  Test batches:  {len(test_loader)} (total {len(test_loader.dataset)} samples)")

    assert len(train_loader.dataset) == 135, f"Train count mismatch: {len(train_loader.dataset)}"
    assert len(val_loader.dataset) == 29, f"Val count mismatch: {len(val_loader.dataset)}"
    assert len(test_loader.dataset) == 29, f"Test count mismatch: {len(test_loader.dataset)}"

    # Fetch 1 batch from train
    train_batch = next(iter(train_loader))
    assert train_batch["image"].shape == (4, 3, 256, 512), f"Train batch image shape: {train_batch['image'].shape}"
    assert train_batch["mask"].shape == (4, 1, 256, 512), f"Train batch mask shape: {train_batch['mask'].shape}"
    assert train_batch["image"].dtype == torch.float32, "Train batch image dtype error"
    assert train_batch["mask"].dtype == torch.float32, "Train batch mask dtype error"

    # Fetch 1 batch from val
    val_batch = next(iter(val_loader))
    assert val_batch["image"].shape == (4, 3, 256, 512), f"Val batch image shape: {val_batch['image'].shape}"
    assert val_batch["mask"].shape == (4, 1, 256, 512), f"Val batch mask shape: {val_batch['mask'].shape}"

    # Fetch 1 batch from test
    test_batch = next(iter(test_loader))
    assert test_batch["image"].shape == (4, 3, 256, 512), f"Test batch image shape: {test_batch['image'].shape}"
    assert test_batch["mask"].shape == (4, 1, 256, 512), f"Test batch mask shape: {test_batch['mask'].shape}"

    print("  -> Dataset and DataLoader tests passed.")


if __name__ == "__main__":
    test_clahe()
    test_resize_pair()
    test_normalization()
    test_transforms_determinism_and_alignment()
    test_dataset_and_dataloaders()
    print("\nALL PREPROCESSING TESTS PASSED SUCCESSFULLY!")
