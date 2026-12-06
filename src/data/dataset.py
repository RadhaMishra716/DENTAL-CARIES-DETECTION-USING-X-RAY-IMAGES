"""PyTorch Dataset and DataLoaders for Dental Caries Segmentation.

Two input formats are supported:

1. **Manifest** (recommended): one ``manifest.csv`` written by
   ``scripts/prepare_data.py`` with columns ``unique_id, image_path,
   mask_path, split`` (+ optional ``uncertain_mask_path``).
2. **Legacy split CSVs**: ``{splits_dir}/train.csv``, ``val.csv``,
   ``test.csv`` with columns ``UniqueId, RelativeImagePath,
   RelativeMaskPath`` (paths relative to ``workspace_root``).

Valid-pixel mask ("Approach A")
-------------------------------
If an uncertainty mask ``{uid}_uncertain_mask.png`` is available, pixels where
it is non-zero are excluded from loss and metrics
(``valid = uncertain_mask == 0``). The valid mask goes through *exactly* the
same resize / flip / affine as the lesion mask, so it stays aligned.

If no uncertainty mask exists the behaviour is controlled by
``require_uncertain``:
* ``False`` (default): every pixel is valid (standard supervised training).
* ``True``: the sample is excluded, and an error is raised if nothing is left.

Pseudo masks (file name contains ``_pseudo``; tooth/crown regions) are
excluded from every split, because they are not lesion ground truth.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, Dataset

from src.data.transforms import DentalPreprocessTransform, DentalTrainAugmentTransform

_LEGACY_COLS = {"UniqueId": "unique_id", "RelativeImagePath": "image_path", "RelativeMaskPath": "mask_path"}


def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    df = df.rename(columns={k: v for k, v in _LEGACY_COLS.items() if k in df.columns})
    missing = {"unique_id", "image_path", "mask_path"} - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing columns {missing}. Found: {df.columns.tolist()}")
    df["unique_id"] = df["unique_id"].astype(str)
    return df


def _resolve(path: str, root: Path) -> Path:
    p = Path(str(path))
    return p if p.is_absolute() else root / p


class DentalCariesDataset(Dataset):
    """Paired radiograph + binary caries mask (+ optional valid mask).

    Args:
        csv_path: a manifest or legacy split CSV. Ignored if ``dataframe`` given.
        workspace_root: base directory for relative paths (default: cwd).
        transform: callable ``(image, mask, valid=None) -> dict``.
        return_raw: also return the original-size image and mask (for plots).
        dataframe: use this DataFrame instead of reading ``csv_path``.
        uncertain_mask_dir: directory with ``{uid}_uncertain_mask.png`` files.
            The manifest column ``uncertain_mask_path`` takes priority.
        require_uncertain: see module docstring.
    """

    def __init__(
        self,
        csv_path: Optional[str] = None,
        workspace_root: Optional[str] = None,
        transform: Optional[Any] = None,
        return_raw: bool = False,
        dataframe: Optional[pd.DataFrame] = None,
        uncertain_mask_dir: Optional[str] = None,
        require_uncertain: bool = False,
    ):
        if dataframe is None:
            if csv_path is None or not Path(csv_path).exists():
                raise FileNotFoundError(f"Split CSV not found at: {csv_path}")
            dataframe = pd.read_csv(csv_path)
        self.workspace_root = Path(workspace_root) if workspace_root else Path.cwd()
        self.transform = transform
        self.return_raw = return_raw
        self.uncertain_mask_dir = Path(uncertain_mask_dir) if uncertain_mask_dir else None
        self.require_uncertain = require_uncertain

        df = _normalise_columns(dataframe.copy()).fillna({"mask_path": ""})
        self.excluded: Dict[str, int] = {}
        keep = []
        for _, row in df.iterrows():
            ok, reason = self._eligibility(row)
            keep.append(ok)
            if not ok:
                self.excluded[reason] = self.excluded.get(reason, 0) + 1
        self.df = df[keep].reset_index(drop=True)

    # ------------------------------------------------------------------
    def _uncertain_path(self, row: pd.Series) -> Optional[Path]:
        v = row.get("uncertain_mask_path", "")
        if isinstance(v, str) and v:
            p = _resolve(v, self.workspace_root)
            return p if p.exists() else None
        if self.uncertain_mask_dir is not None:
            p = self.uncertain_mask_dir / f"{row['unique_id']}_uncertain_mask.png"
            return p if p.exists() else None
        return None

    def _eligibility(self, row: pd.Series) -> Tuple[bool, str]:
        mask_path = str(row["mask_path"])
        if not mask_path:
            return False, "no_mask"
        if "_pseudo" in Path(mask_path).name.lower():
            return False, "pseudo_mask"
        if self.require_uncertain and self._uncertain_path(row) is None:
            return False, "missing_uncertain_mask"
        return True, ""

    def is_eligible(self, index: int = 0) -> Tuple[bool, str]:
        """Kept for backwards compatibility: every row left in ``df`` is eligible."""
        return self._eligibility(self.df.iloc[index])

    def __len__(self) -> int:
        return len(self.df)

    def __getitem__(self, idx: int) -> Dict[str, Any]:
        row = self.df.iloc[idx]
        uid = str(row["unique_id"])
        img_path = _resolve(row["image_path"], self.workspace_root)
        mask_path = _resolve(row["mask_path"], self.workspace_root)

        image_bgr = cv2.imread(str(img_path), cv2.IMREAD_COLOR)
        if image_bgr is None:
            raise IOError(f"Failed to read image: {img_path}")
        image = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        mask_raw = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
        if mask_raw is None:
            raise IOError(f"Failed to read mask: {mask_path}")
        mask = (mask_raw > 0).astype(np.uint8)

        h, w = image.shape[:2]
        size_mismatch = mask.shape != (h, w)
        if size_mismatch:
            # Same field of view at a different resolution: bring the mask onto
            # the image grid with nearest-neighbour. Verify visually first
            # (see the overlay cell in the Colab notebook).
            mask = cv2.resize(mask, (w, h), interpolation=cv2.INTER_NEAREST)

        valid = np.ones((h, w), dtype=np.uint8)
        has_uncertain = False
        up = self._uncertain_path(row)
        if up is not None:
            um = cv2.imread(str(up), cv2.IMREAD_GRAYSCALE)
            if um is None:
                raise IOError(f"Failed to read uncertain mask: {up}")
            if um.shape != (h, w):
                um = cv2.resize(um, (w, h), interpolation=cv2.INTER_NEAREST)
            valid = (um == 0).astype(np.uint8)
            has_uncertain = True

        if self.transform is not None:
            t = self.transform(image=image, mask=mask, valid=valid)
            img_t, mask_t, valid_t = t["image"], t["mask"], t["valid"]
            proc_img, proc_mask = t.get("processed_image_uint8"), t.get("mask_uint8")
        else:
            img_t = torch.from_numpy(image.transpose(2, 0, 1)).float() / 255.0
            mask_t = torch.from_numpy(mask[None]).float()
            valid_t = torch.from_numpy(valid[None]).float()
            proc_img, proc_mask = image, mask

        item = {
            "image": img_t,
            "mask": mask_t,
            "valid_mask": valid_t,
            "unique_id": uid,
            "has_uncertain_mask": has_uncertain,
            "mask_size_mismatch": size_mismatch,
        }
        if self.return_raw:
            item["original_image"] = image
            item["original_mask"] = mask
            item["processed_image_uint8"] = proc_img
            item["mask_uint8"] = proc_mask
        return item


def seed_worker(worker_id: int) -> None:
    """Give every DataLoader worker its own reproducible augmentation RNG."""
    seed = torch.initial_seed() % (2**31 - 1)
    info = torch.utils.data.get_worker_info()
    if info is not None:
        tf = getattr(info.dataset, "transform", None)
        if hasattr(tf, "reseed"):
            tf.reseed(seed)
    np.random.seed(seed % (2**32 - 1))


def load_split_frames(
    manifest_csv: Optional[str] = None,
    workspace_root: Optional[str] = None,
    splits_dir: str = "splits",
) -> Dict[str, pd.DataFrame]:
    """Return {"train": df, "val": df, "test": df} from a manifest or legacy CSVs."""
    if manifest_csv:
        df = pd.read_csv(manifest_csv)
        if "split" not in df.columns:
            raise ValueError("manifest.csv needs a 'split' column")
        return {s: df[df["split"] == s].reset_index(drop=True) for s in ("train", "val", "test")}
    root = Path(workspace_root) if workspace_root else Path.cwd()
    base = Path(splits_dir)
    base = base if base.is_absolute() else root / base
    out = {}
    for s in ("train", "val", "test"):
        p = base / f"{s}.csv"
        if not p.exists():
            raise FileNotFoundError(f"Split CSV not found: {p}")
        out[s] = pd.read_csv(p)
    return out


def get_dataloaders(
    workspace_root: Optional[str] = None,
    splits_dir: str = "splits",
    target_size: Tuple[int, int] = (512, 1024),
    batch_size: int = 4,
    num_workers: int = 0,
    apply_clahe: bool = True,
    clahe_clip_limit: float = 2.0,
    manifest_csv: Optional[str] = None,
    uncertain_mask_dir: Optional[str] = None,
    require_uncertain: bool = False,
    seed: int = 42,
    fold: Optional[int] = None,
    pin_memory: bool = False,
) -> Tuple[DataLoader, DataLoader, DataLoader]:
    """Build train / val / test DataLoaders.

    ``fold`` (manifest only): use cross-validation fold ``k`` of the non-test
    data as validation and the remaining folds as training. The test split is
    never touched.
    """
    frames = load_split_frames(manifest_csv, workspace_root, splits_dir)
    if fold is not None:
        if "fold" not in frames["train"].columns:
            raise ValueError("fold requested but manifest has no 'fold' column")
        pool = pd.concat([frames["train"], frames["val"]], ignore_index=True)
        frames["val"] = pool[pool["fold"] == fold].reset_index(drop=True)
        frames["train"] = pool[pool["fold"] != fold].reset_index(drop=True)

    train_tf = DentalTrainAugmentTransform(
        target_size=target_size, apply_clahe_flag=apply_clahe, clahe_clip_limit=clahe_clip_limit, seed=seed
    )
    eval_tf = DentalPreprocessTransform(
        target_size=target_size, apply_clahe_flag=apply_clahe, clahe_clip_limit=clahe_clip_limit
    )
    common = dict(
        workspace_root=workspace_root,
        uncertain_mask_dir=uncertain_mask_dir,
        require_uncertain=require_uncertain,
    )
    datasets = {
        "train": DentalCariesDataset(dataframe=frames["train"], transform=train_tf, **common),
        "val": DentalCariesDataset(dataframe=frames["val"], transform=eval_tf, **common),
        "test": DentalCariesDataset(dataframe=frames["test"], transform=eval_tf, **common),
    }
    for name, ds in datasets.items():
        print(f"  [{name}] {len(ds)} samples; excluded: {ds.excluded or 'none'}")
    if len(datasets["train"]) == 0:
        raise ValueError(f"Zero eligible training samples. Exclusions: {datasets['train'].excluded}")

    g = torch.Generator()
    g.manual_seed(seed)
    kw = dict(num_workers=num_workers, pin_memory=pin_memory, worker_init_fn=seed_worker)
    train_loader = DataLoader(datasets["train"], batch_size=batch_size, shuffle=True, generator=g,
                              drop_last=len(datasets["train"]) > batch_size, **kw)
    val_loader = DataLoader(datasets["val"], batch_size=batch_size, shuffle=False, **kw)
    test_loader = DataLoader(datasets["test"], batch_size=batch_size, shuffle=False, **kw)
    return train_loader, val_loader, test_loader
