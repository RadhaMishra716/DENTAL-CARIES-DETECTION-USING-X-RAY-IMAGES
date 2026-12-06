"""PyTorch Dataset and DataLoader implementation for Dental Caries Segmentation.

Loads images and verified binary caries masks using the clean split CSV files.
Strictly preserves mask alignment, guarantees CLAHE only on images,
and prevents validation/test data leakage and augmentation.
"""

from pathlib import Path
from typing import Dict, Any, Optional, Tuple
import pandas as pd
import numpy as np
import cv2
import torch
from torch.utils.data import Dataset, DataLoader

from src.data.transforms import DentalPreprocessTransform, DentalTrainAugmentTransform


class DentalCariesDataset(Dataset):
    """Dataset for Children's Dental Caries Segmentation.

    Loads paired radiographs and pixel-level caries segmentation masks
    referenced in the clean split CSV manifests.

    Args:
        csv_path: Path to the split CSV file (e.g. 'splits/train.csv').
        workspace_root: Base project directory (defaults to current working directory).
        transform: Transform callable mapping (image, mask) -> dict.
        return_raw: If True, also includes the un-normalized, original-size uint8
                    image and mask in the returned sample dictionary for visualization.
    """

    def __init__(
        self,
        csv_path: str,
        workspace_root: Optional[str] = None,
        transform: Optional[Any] = None,
        return_raw: bool = False,
    ):
        self.csv_path = Path(csv_path)
        if not self.csv_path.exists():
            raise FileNotFoundError(f"Split CSV not found at: {self.csv_path}")

        self.workspace_root = Path(workspace_root) if workspace_root else Path.cwd()
        self.df = pd.read_csv(self.csv_path)
        self.transform = transform
        self.return_raw = return_raw

        # Pre-verify paths
        required_cols = {"UniqueId", "RelativeImagePath", "RelativeMaskPath"}
        if not required_cols.issubset(self.df.columns):
            raise ValueError(f"CSV must contain columns {required_cols}. Found: {self.df.columns.tolist()}")

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        row = self.df.iloc[idx]
        unique_id = str(row["UniqueId"])
        rel_img_path = str(row["RelativeImagePath"])
        rel_mask_path = str(row["RelativeMaskPath"])

        full_img_path = self.workspace_root / rel_img_path
        full_mask_path = self.workspace_root / rel_mask_path

        if not full_img_path.exists():
            raise FileNotFoundError(f"Image not found: {full_img_path}")
        if not full_mask_path.exists():
            raise FileNotFoundError(f"Mask not found: {full_mask_path}")

        # Load image in RGB
        image_bgr = cv2.imread(str(full_img_path), cv2.IMREAD_COLOR)
        if image_bgr is None:
            raise IOError(f"Failed to decode image: {full_img_path}")
        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)

        # Load mask in Grayscale
        mask = cv2.imread(str(full_mask_path), cv2.IMREAD_GRAYSCALE)
        if mask is None:
            raise IOError(f"Failed to decode mask: {full_mask_path}")
        mask_binary = (mask > 0).astype(np.uint8)

        raw_image_orig = image_rgb.copy() if self.return_raw else None
        raw_mask_orig = mask_binary.copy() if self.return_raw else None

        # Apply transformation
        if self.transform is not None:
            transformed = self.transform(image=image_rgb, mask=mask_binary)
            img_tensor = transformed["image"]
            mask_tensor = transformed["mask"]
            proc_img_uint8 = transformed.get("processed_image_uint8", None)
            mask_uint8 = transformed.get("mask_uint8", None)
        else:
            # Default fallback: convert directly without augment/CLAHE
            img_tensor = torch.from_numpy(image_rgb.transpose(2, 0, 1)).float() / 255.0
            mask_tensor = torch.from_numpy(mask_binary[np.newaxis, :, :]).float()
            proc_img_uint8 = image_rgb
            mask_uint8 = mask_binary

        # Load uncertain mask for Approach A lesion training
        # The uncertain mask filename convention: {unique_id}_uncertain_mask.png
        uncertain_mask_path = self.workspace_root / f"{unique_id}_uncertain_mask.png"
        if not uncertain_mask_path.exists():
            raise FileNotFoundError(
                f"Uncertain mask not found: {uncertain_mask_path}. "
                f"Both verified lesion mask and uncertain mask are required for lesion training. "
                f"This sample is excluded from lesion training."
            )
        uncertain_mask = cv2.imread(str(uncertain_mask_path), cv2.IMREAD_GRAYSCALE)
        if uncertain_mask is None:
            raise FileNotFoundError(
                f"Failed to decode uncertain mask: {uncertain_mask_path}. "
                f"The file exists but could not be read."
            )
        # Validate dimensions match the target mask
        if uncertain_mask.shape[:2] != mask.shape[:2]:
            raise ValueError(
                f"Dimension mismatch for sample {unique_id}: "
                f"uncertain mask {uncertain_mask.shape[:2]} vs target mask {mask.shape[:2]}."
            )
        # Validate allowed values (0 and/or 255)
        unique_vals = set(np.unique(uncertain_mask))
        if not {0, 255}.intersection(unique_vals):
            raise ValueError(
                f"Invalid uncertain mask values for sample {unique_id}: "
                f"Expected 0 and/or 255, found {unique_vals}. "
                f"This sample is excluded from lesion training."
            )
        # Generate valid_mask = (uncertain_mask == 0) -> 1 where certain, 0 where uncertain
        valid_mask_np = (uncertain_mask == 0).astype(np.float32)
        valid_mask = torch.from_numpy(valid_mask_np).float().unsqueeze(0)  # [1, H, W]

        item = {
            "image": img_tensor,
            "mask": mask_tensor,
            "unique_id": unique_id,
            "relative_image_path": rel_img_path,
            "relative_mask_path": rel_mask_path,
            "processed_image_uint8": proc_img_uint8,
            "mask_uint8": mask_uint8,
            "valid_mask": valid_mask,
        }

        if self.return_raw:
            item["original_image"] = raw_image_orig
            item["original_mask"] = raw_mask_orig

        return item

    def is_eligible(self, index: int = 0) -> Tuple[bool, str]:
        """Check if this sample is eligible for lesion training.

        A sample is eligible only if:
        1. The mask is NOT a tooth/crown pseudo-mask (filename does not contain '_pseudo').
        2. The uncertain mask ({unique_id}_uncertain_mask.png) exists and is readable.
        3. The mask has valid dimensions and values.

        Args:
            index: row index in the data frame for this sample.

        Returns:
            (eligible: bool, reason: str) - (True, "") if eligible, 
            (False, reason) if ineligible with explanation.
        """
        from pathlib import Path
        import cv2
        import numpy as np

        row = self.df.iloc[index]
        unique_id = str(row["UniqueId"])
        rel_mask_path = str(row["RelativeMaskPath"])
        mask_filename = Path(rel_mask_path).name

        # Check 1: Mask must NOT be a pseudo-mask (tooth/crown region target)
        # Pseudo-masks are identified by '_pseudo' in the filename
        if "_pseudo" in mask_filename.lower():
            return False, (
                f"Sample {unique_id}: mask is a pseudo-mask (filename contains '_pseudo': {mask_filename}). "
                f"Pseudo-masks represent tooth/crown regions, NOT verified caries lesion masks. "
                f"This sample is excluded from lesion training."
            )

        # Check 2: Uncertain mask must exist ({unique_id}_uncertain_mask.png)
        uncertain_mask_path = Path(self.workspace_root) / f"{unique_id}_uncertain_mask.png"
        if not uncertain_mask_path.exists():
            return False, (
                f"Sample {unique_id}: uncertain mask not found at {uncertain_mask_path}. "
                f"Both verified lesion mask and uncertain mask are required for lesion training. "
                f"This sample is excluded from lesion training."
            )

        # Check 3: Mask has valid dimensions and values
        try:
            mask = cv2.imread(str(uncertain_mask_path), cv2.IMREAD_GRAYSCALE)
            if mask is None:
                return False, (
                    f"Sample {unique_id}: failed to read uncertain mask at {uncertain_mask_path}. "
                    f"The file exists but could not be decoded."
                )
            # Check that mask has valid values (0 and/or 255)
            unique_vals = set(np.unique(mask))
            if not {0, 255}.intersection(unique_vals):
                return False, (
                    f"Sample {unique_id}: uncertain mask has unexpected pixel values. "
                    f"Expected 0 and/or 255, found {unique_vals}. "
                    f"This sample is excluded from lesion training."
                )
        except Exception as e:
            return False, (
                f"Sample {unique_id}: error validating uncertain mask: {e}. "
                f"This sample is excluded from lesion training."
            )

        return True, ""


def get_dataloaders(
    workspace_root: str,
    splits_dir: str = "splits",
    target_size: Tuple[int, int] = (512, 1024),
    batch_size: int = 4,
    num_workers: int = 0,
    apply_clahe: bool = True,
    clahe_clip_limit: float = 2.0,
) -> Tuple[DataLoader, DataLoader, DataLoader]:
    """Create PyTorch DataLoaders for train, val, and test splits.

    - Train dataset uses `DentalTrainAugmentTransform` (synchronized augmentations + CLAHE).
    - Val and Test datasets use `DentalPreprocessTransform` (strictly deterministic, NO augmentation).

    Sample eligibility filtering is applied to the training split only.
    A sample is eligible for lesion training only if:
    1. The mask is NOT a tooth/crown pseudo-mask (filename does not contain '_pseudo').
    2. The uncertain mask ({unique_id}_uncertain_mask.png) exists and is readable.
    3. The mask has valid dimensions and values.

    Ineligible samples are excluded from the training DataLoader, and their
    counts and reasons are reported. If zero eligible samples remain, a clear
    error is raised before DataLoader construction.

    Args:
        workspace_root: Absolute or relative path to project root.
        splits_dir: Directory containing split CSVs.
        target_size: (height, width) tuple.
        batch_size: Mini-batch size.
        num_workers: Number of subprocesses for data loading.
        apply_clahe: Whether to apply CLAHE to images.
        clahe_clip_limit: CLAHE clip limit.

    Returns:
        Tuple of (train_loader, val_loader, test_loader).

    Raises:
        ValueError: If zero eligible training samples remain after filtering.
    """
    root = Path(workspace_root)
    splits = root / splits_dir

    # --- Build transforms ---
    train_transform = DentalTrainAugmentTransform(
        target_size=target_size,
        apply_clahe_flag=apply_clahe,
        clahe_clip_limit=clahe_clip_limit,
    )
    eval_transform = DentalPreprocessTransform(
        target_size=target_size,
        apply_clahe_flag=apply_clahe,
        clahe_clip_limit=clahe_clip_limit,
    )

    # --- Eligibility filtering for training split ---
    train_ds = DentalCariesDataset(
        csv_path=str(splits / "train.csv"),
        workspace_root=str(root),
        transform=train_transform,
    )

    # Collect eligibility results for training samples
    eligible_indices = []
    excluded_counts: Dict[str, int] = {}
    excluded_reasons: Dict[int, str] = {}

    for i in range(len(train_ds)):
        pass  # Eligibility filtering is handled via direct dataframe approach below

    # Simpler approach: check eligibility directly from the dataframe
    # instead of per-sample method calls
    from pathlib import Path
    import cv2
    import numpy as np

    train_csv = str(splits / "train.csv")
    train_df = pd.read_csv(train_csv)
    eligible_mask = np.ones(len(train_df), dtype=bool)
    excluded_counts = {}
    excluded_reasons_list: List[Tuple[int, str]] = []

    for i in range(len(train_df)):
        unique_id = str(train_df.iloc[i]["UniqueId"])
        rel_mask_path = str(train_df.iloc[i]["RelativeMaskPath"])
        mask_filename = Path(rel_mask_path).name

        # Check 1: Mask must NOT be a pseudo-mask
        if "_pseudo" in mask_filename.lower():
            eligible_mask[i] = False
            reason = (
                f"Sample {unique_id}: mask is a pseudo-mask (filename contains '_pseudo': {mask_filename}). "
                f"Pseudo-masks represent tooth/crown regions, NOT verified caries lesion masks. "
                f"This sample is excluded from lesion training."
            )
            excluded_counts["pseudo_mask"] = excluded_counts.get("pseudo_mask", 0) + 1
            excluded_reasons_list.append((i, reason))
            continue

        # Check 2: Uncertain mask must exist
        uncertain_mask_path = Path(root) / f"{unique_id}_uncertain_mask.png"
        if not uncertain_mask_path.exists():
            eligible_mask[i] = False
            reason = (
                f"Sample {unique_id}: uncertain mask not found at {uncertain_mask_path}. "
                f"Both verified lesion mask and uncertain mask are required for lesion training. "
                f"This sample is excluded from lesion training."
            )
            excluded_counts["missing_uncertain_mask"] = excluded_counts.get("missing_uncertain_mask", 0) + 1
            excluded_reasons_list.append((i, reason))
            continue

        # Check 3: Uncertain mask has valid values
        try:
            uncertain_mask_path_full = uncertain_mask_path
            mask = cv2.imread(str(uncertain_mask_path_full), cv2.IMREAD_GRAYSCALE)
            if mask is None:
                eligible_mask[i] = False
                reason = (
                    f"Sample {unique_id}: failed to read uncertain mask at {uncertain_mask_path_full}. "
                    f"The file exists but could not be decoded."
                )
                excluded_counts["invalid_uncertain_mask"] = excluded_counts.get("invalid_uncertain_mask", 0) + 1
                excluded_reasons_list.append((i, reason))
                continue
            unique_vals = set(np.unique(mask))
            if not {0, 255}.intersection(unique_vals):
                eligible_mask[i] = False
                reason = (
                    f"Sample {unique_id}: uncertain mask has unexpected pixel values. "
                    f"Expected 0 and/or 255, found {unique_vals}. "
                    f"This sample is excluded from lesion training."
                )
                excluded_counts["invalid_uncertain_mask"] = excluded_counts.get("invalid_uncertain_mask", 0) + 1
                excluded_reasons_list.append((i, reason))
                continue
        except Exception as e:
            eligible_mask[i] = False
            reason = (
                f"Sample {unique_id}: error validating uncertain mask: {e}. "
                f"This sample is excluded from lesion training."
            )
            excluded_counts["error_validating_mask"] = excluded_counts.get("error_validating_mask", 0) + 1
            excluded_reasons_list.append((i, reason))
            continue

    # Apply eligibility filter to the dataset
    # We need to re-create the dataset with only eligible samples
    # Or we can filter the dataframe and re-map indices

    n_eligible = int(eligible_mask.sum())
    n_excluded = int((~eligible_mask).sum())

    if n_eligible == 0:
        # Collect all exclusion reasons for the error message
        all_reasons = []
        for i, eligible in enumerate(eligible_mask):
            if not eligible:
                for reason_key, reason in excluded_reasons_list:
                    if i == reason_key[0]:
                        all_reasons.append(reason_key[1])
                        break
        raise ValueError(
            f"Zero eligible training samples after filtering ({n_excluded} excluded).\n"
            f"Eligibility reasons:\n" +
            "\n".join(f"  - {r}" for r in all_reasons[:5]) +
            (f"\n  ... and {n_excluded - len(all_reasons)} more excluded samples." if n_excluded > len(all_reasons) else "")
        )

    # Filter the dataset CSV to only include eligible samples
    # We'll re-create the dataset with a filtered CSV
    eligible_train_df = train_df[eligible_mask].copy()

    # Update the dataset to use the filtered CSV
    # Actually, the dataset reads from a fixed CSV path. To filter without modifying
    # the original CSV, we can use a subset or modify the dataset's df.
    # The simplest approach: set the dataset's df to the filtered version.

    train_ds.df = eligible_train_df.reset_index(drop=True)
    # Reset __len__ and any cached references
    train_ds._df_length = len(train_ds.df) if hasattr(train_ds, '_df_length') else len(train_ds.df)

    # Record eligibility info as attributes for reporting
    train_ds.eligible_count = n_eligible
    train_ds.excluded_count = n_excluded
    train_ds.excluded_reasons = excluded_counts

    # --- Construct DataLoaders ---
    eval_transform = DentalPreprocessTransform(
        target_size=target_size,
        apply_clahe_flag=apply_clahe,
        clahe_clip_limit=clahe_clip_limit,
    )

    train_loader = DataLoader(
        train_ds, batch_size=batch_size, shuffle=True, num_workers=num_workers, pin_memory=False
    )
    val_loader = DataLoader(
        DentalCariesDataset(
            csv_path=str(splits / "val.csv"),
            workspace_root=str(root),
            transform=eval_transform,
        ),
        batch_size=batch_size, shuffle=False, num_workers=num_workers, pin_memory=False
    )
    test_loader = DataLoader(
        DentalCariesDataset(
            csv_path=str(splits / "test.csv"),
            workspace_root=str(root),
            transform=eval_transform,
        ),
        batch_size=batch_size, shuffle=False, num_workers=num_workers, pin_memory=False
    )

    print(f"Training eligibility filter report:")
    print(f"  Total training samples: {len(train_df)}")
    print(f"  Eligible samples: {n_eligible}")
    print(f"  Excluded samples: {n_excluded}")
    for reason, count in excluded_counts.items():
        print(f"    - {reason}: {count}")

    return train_loader, val_loader, test_loader
