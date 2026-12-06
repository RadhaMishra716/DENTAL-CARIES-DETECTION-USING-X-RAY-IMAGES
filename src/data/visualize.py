"""Visualization module for Dental Caries Image Preprocessing.

Generates 4-panel clinical visualizations:
1. Original Panoramic Radiograph
2. Processed Image (Resized + CLAHE contrast enhancement)
3. Ground-Truth Caries Mask (Binary Segmentation)
4. Radiograph with Semi-Transparent Mask & Contour Overlay

Saves outputs to figures/preprocessing/.
"""

import os
import sys
from pathlib import Path
from typing import Optional, List, Tuple

# Ensure project root is in sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pandas as pd
import numpy as np
import cv2
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend
import matplotlib.pyplot as plt

from src.data.dataset import DentalCariesDataset
from src.data.transforms import DentalPreprocessTransform


def create_overlay(
    image_rgb: np.ndarray,
    mask_binary: np.ndarray,
    color: Tuple[int, int, int] = (255, 40, 40),
    alpha: float = 0.45,
    contour_color: Tuple[int, int, int] = (255, 230, 0),
    contour_thickness: int = 2,
) -> np.ndarray:
    """Create a semi-transparent color overlay with crisp contour boundary on lesions.

    Args:
        image_rgb: Processed RGB image in range [0, 255].
        mask_binary: Binary mask array (H, W) where 1 indicates caries.
        color: RGB tuple for lesion fill.
        alpha: Opacity factor for the overlay fill.
        contour_color: RGB tuple for boundary contour line.
        contour_thickness: Line thickness in pixels.

    Returns:
        RGB image with blended lesions and boundary contours.
    """
    overlay = image_rgb.copy().astype(np.float32)
    mask_bool = (mask_binary > 0)

    # Blend color overlay on lesion areas
    fill_color = np.array(color, dtype=np.float32).reshape(1, 1, 3)
    overlay[mask_bool] = (1.0 - alpha) * overlay[mask_bool] + alpha * fill_color
    overlay = np.clip(overlay, 0, 255).astype(np.uint8)

    # Draw crisp contour boundaries
    contours, _ = cv2.findContours(
        mask_binary.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
    )
    cv2.drawContours(overlay, contours, -1, contour_color, contour_thickness)

    return overlay


def generate_preprocessing_visualizations(
    workspace_root: str,
    output_dir: str = "figures/preprocessing",
    num_samples: int = 10,
    target_size: Tuple[int, int] = (512, 1024),
    clahe_clip_limit: float = 2.0,
    random_seed: int = 42,
) -> List[Path]:
    """Generate and save 4-panel preprocessing figures for representative samples.

    Args:
        workspace_root: Base project directory.
        output_dir: Output folder for saved figures.
        num_samples: Number of individual sample figures to create.
        target_size: Resized dimensions (height, width).
        clahe_clip_limit: Clip limit for CLAHE.
        random_seed: Random seed for sample selection.

    Returns:
        List of generated file paths.
    """
    root = Path(workspace_root)
    out_path = root / output_dir
    out_path.mkdir(parents=True, exist_ok=True)

    splits_csv = root / "splits" / "all_splits.csv"
    if not splits_csv.exists():
        raise FileNotFoundError(f"Master split manifest not found at: {splits_csv}")

    df = pd.read_csv(splits_csv)

    # Select a diverse set of samples across train, val, and test splits with varying lesion counts
    # Pick top varying cases to give informative visualizations
    samples_per_split = {
        "train": 6,
        "val": 2,
        "test": 2,
    }

    selected_indices = []
    rng = np.random.RandomState(random_seed)

    for split_name, count in samples_per_split.items():
        subset = df[df["Split"] == split_name]
        # Sort by lesion count and pick spread across low, medium, high lesion density
        sorted_sub = subset.sort_values(by="CocoAnns", ascending=False)
        indices = sorted_sub.index.tolist()
        # Evenly spaced picks
        step = max(1, len(indices) // count)
        picked = [indices[i * step] for i in range(min(count, len(indices)))]
        selected_indices.extend(picked)

    # Ensure exactly num_samples
    selected_indices = selected_indices[:num_samples]

    transform = DentalPreprocessTransform(
        target_size=target_size,
        apply_clahe_flag=True,
        clahe_clip_limit=clahe_clip_limit,
    )

    dataset = DentalCariesDataset(
        csv_path=str(splits_csv),
        workspace_root=str(root),
        transform=transform,
        return_raw=True,
    )

    saved_files = []

    for i, idx in enumerate(selected_indices, start=1):
        item = dataset[idx]
        unique_id = item["unique_id"]
        row = df.loc[idx]
        split_label = row["Split"].upper()
        source_folder = row["SourceFolder"]
        lesion_count = int(row["CocoAnns"])
        caries_pixels = int(row["MaskCariesPixels"])

        raw_img = item["original_image"]
        raw_mask = item["original_mask"]
        proc_img = item["processed_image_uint8"]
        proc_mask = item["mask_uint8"]

        # Create overlay
        overlay = create_overlay(
            image_rgb=proc_img,
            mask_binary=proc_mask,
            color=(255, 40, 40),      # Red fill
            alpha=0.45,
            contour_color=(255, 230, 0),  # Yellow contour
            contour_thickness=2,
        )

        # Plot 4-panel figure
        fig, axes = plt.subplots(4, 1, figsize=(14, 16), dpi=150)
        plt.subplots_adjust(hspace=0.25)

        # 1. Original
        axes[0].imshow(raw_img)
        axes[0].set_title(
            f"1. Original Radiograph | {unique_id} ({source_folder}) | Original Size: {raw_img.shape[1]}x{raw_img.shape[0]} | Split: {split_label}",
            fontsize=12, fontweight="bold", pad=8
        )
        axes[0].axis("off")

        # 2. Processed with CLAHE
        axes[1].imshow(proc_img)
        axes[1].set_title(
            f"2. Processed Image (Resized to {target_size[1]}x{target_size[0]} + CLAHE [clip={clahe_clip_limit}, grid=(8,8)])",
            fontsize=12, fontweight="bold", pad=8
        )
        axes[1].axis("off")

        # 3. Ground-Truth Mask
        axes[2].imshow(proc_mask, cmap="gray", interpolation="nearest")
        axes[2].set_title(
            f"3. Ground-Truth Binary Mask (Nearest-Neighbor Resized) | Caries Lesions: {lesion_count} | Lesion Pixels: {caries_pixels:,}",
            fontsize=12, fontweight="bold", pad=8
        )
        axes[2].axis("off")

        # 4. Composite Overlay
        axes[3].imshow(overlay)
        axes[3].set_title(
            "4. Multi-Layer Overlay: Processed Radiograph + Caries Fill (Red, α=0.45) + Lesion Boundary (Yellow)",
            fontsize=12, fontweight="bold", pad=8
        )
        axes[3].axis("off")

        fig_filename = f"sample_{i:02d}_{unique_id}.png"
        fig_path = out_path / fig_filename
        plt.savefig(fig_path, bbox_inches="tight", facecolor="white")
        plt.close(fig)

        saved_files.append(fig_path)
        print(f"[{i}/{num_samples}] Saved visualization: {fig_filename}")

    # Also generate a clean 2x5 summary comparison grid (Processed vs Overlay)
    create_summary_grid(dataset, selected_indices, df, out_path / "preprocessing_overview_grid.png")

    print(f"\nAll {len(saved_files)} visualizations successfully saved to: {out_path}")
    return saved_files


def create_summary_grid(
    dataset: DentalCariesDataset,
    selected_indices: List[int],
    df: pd.DataFrame,
    save_path: Path,
) -> None:
    """Generate a compact multi-sample overview figure."""
    n = len(selected_indices)
    fig, axes = plt.subplots(n, 2, figsize=(14, 2.5 * n), dpi=130)
    plt.subplots_adjust(hspace=0.2, wspace=0.05)

    for i, idx in enumerate(selected_indices):
        item = dataset[idx]
        proc_img = item["processed_image_uint8"]
        proc_mask = item["mask_uint8"]
        row = df.loc[idx]

        overlay = create_overlay(proc_img, proc_mask, color=(255, 50, 50), alpha=0.4)

        axes[i, 0].imshow(proc_img)
        axes[i, 0].set_title(
            f"{i+1}. {item['unique_id']} [{row['Split'].upper()}] - CLAHE Enhanced",
            fontsize=9, pad=4
        )
        axes[i, 0].axis("off")

        axes[i, 1].imshow(overlay)
        axes[i, 1].set_title(
            f"Lesions: {int(row['CocoAnns'])} | Overlay",
            fontsize=9, pad=4
        )
        axes[i, 1].axis("off")

    plt.savefig(save_path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"Saved summary overview grid to: {save_path.name}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Generate preprocessing visualizations")
    parser.add_argument("--root", type=str, default=".", help="Project workspace root")
    parser.add_argument("--output", type=str, default="figures/preprocessing", help="Output directory")
    parser.add_argument("--samples", type=int, default=10, help="Number of samples")
    args = parser.parse_args()

    generate_preprocessing_visualizations(
        workspace_root=args.root,
        output_dir=args.output,
        num_samples=args.samples,
    )
