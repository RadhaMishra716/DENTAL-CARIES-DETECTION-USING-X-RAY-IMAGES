"""Dataset inventory, mask preparation and leakage-safe group splitting.

This module never modifies the original dataset. Everything it produces
(rasterised masks, inventory, manifest, split summary) goes into a separate
output directory.

Pipeline
--------
1. Discover every image of the Children's Dental Caries Segmentation dataset
   (any sub-folder that contains an ``images/`` directory, e.g. ``Train``,
   ``Test``, ``Supplemental content-93``).
2. For each image, find every available caries label:
     * ``coco``         - polygons in the sub-folder's ``annotations.json``
                          (the dataset authors' own lesion annotations),
                          rasterised to a binary mask;
     * ``folder``       - a mask file in the sub-folder's ``mask/`` directory;
     * ``caries_masks`` - a ``{stem}_caries_mask.png`` anywhere under a
                          ``caries_masks`` directory (provenance undocumented).
   Masks whose file name contains ``_pseudo`` are recorded but never used as
   lesion ground truth.
3. Hash every image (SHA-256 for exact copies, 64-bit dHash for re-encoded
   or resized copies) and merge duplicates into one ``group_id``.
4. Split *groups* (never single images) into train / val / test with a fixed
   seed, and assign every group to one of K cross-validation folds.

The output ``manifest.csv`` is the single source of truth for training and
evaluation.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
import pandas as pd

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff"}
CHILDREN_DIR_NAME = "Children's dental caries segmentation dataset"
MASK_SOURCES = ("coco", "folder", "caries_masks")


# ---------------------------------------------------------------------------
# Hashing and grouping
# ---------------------------------------------------------------------------


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dhash(image_gray: np.ndarray, hash_size: int = 8) -> int:
    """Difference hash: robust to resizing and re-encoding."""
    small = cv2.resize(image_gray, (hash_size + 1, hash_size), interpolation=cv2.INTER_AREA)
    diff = small[:, 1:] > small[:, :-1]
    value = 0
    for bit in diff.flatten():
        value = (value << 1) | int(bit)
    return value


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))

    def find(self, i: int) -> int:
        while self.parent[i] != i:
            self.parent[i] = self.parent[self.parent[i]]
            i = self.parent[i]
        return i

    def union(self, i: int, j: int) -> None:
        ri, rj = self.find(i), self.find(j)
        if ri != rj:
            self.parent[max(ri, rj)] = min(ri, rj)


def assign_groups(sha: List[str], dh: List[int], max_hamming: int = 4) -> List[str]:
    """Group images that are exact (SHA-256) or near (dHash) duplicates."""
    n = len(sha)
    uf = _UnionFind(n)
    first_by_sha: Dict[str, int] = {}
    for i, s in enumerate(sha):
        if s in first_by_sha:
            uf.union(first_by_sha[s], i)
        else:
            first_by_sha[s] = i
    if max_hamming >= 0:
        for i in range(n):
            for j in range(i + 1, n):
                if hamming(dh[i], dh[j]) <= max_hamming:
                    uf.union(i, j)
    roots = [uf.find(i) for i in range(n)]
    # Stable, readable group ids: g0000, g0001, ... in order of first appearance
    names: Dict[int, str] = {}
    out = []
    for r in roots:
        if r not in names:
            names[r] = f"g{len(names):04d}"
        out.append(names[r])
    return out


# ---------------------------------------------------------------------------
# Label discovery
# ---------------------------------------------------------------------------


def _looks_like_children_caries(name: str) -> bool:
    n = name.lower()
    return n == CHILDREN_DIR_NAME.lower() or ("caries" in n and "segmentation" in n and "adult" not in n)


def find_children_root(data_root: Path) -> Path:
    """Locate the Children's caries segmentation folder under ``data_root``.

    Accepts the name used on the project Drive ("Children's dental caries
    segmentation dataset") and the figshare package name ("Child Dental Caries
    Segmentation Dataset"), at any depth.
    """
    data_root = Path(data_root)
    if _looks_like_children_caries(data_root.name):
        return data_root
    cands = sorted((p for p in data_root.rglob("*") if p.is_dir() and _looks_like_children_caries(p.name)),
                   key=lambda p: len(p.parts))
    if cands:
        return cands[0]
    if any((d / "images").is_dir() for d in data_root.iterdir() if d.is_dir()):
        return data_root
    raise FileNotFoundError(
        f"Could not find the children's caries segmentation folder under {data_root}. "
        f"Pass the folder that contains Train/, Test/ etc."
    )


def load_coco_polygons(annotation_file: Path) -> Dict[str, Dict]:
    """Return {file_name: {"width", "height", "segmentations": [...]}}."""
    with open(annotation_file, "r", encoding="utf-8") as f:
        coco = json.load(f)
    images = {img["id"]: img for img in coco.get("images", [])}
    out: Dict[str, Dict] = {}
    for img in images.values():
        out[Path(img["file_name"]).name] = {
            "width": img.get("width"),
            "height": img.get("height"),
            "segmentations": [],
        }
    for ann in coco.get("annotations", []):
        img = images.get(ann.get("image_id"))
        if img is None:
            continue
        out[Path(img["file_name"]).name]["segmentations"].append(ann.get("segmentation"))
    return out


def rasterise_coco(segmentations: List, height: int, width: int) -> Tuple[np.ndarray, int]:
    """Rasterise COCO polygons (and uncompressed RLE) into a 0/1 mask.

    Returns (mask, n_skipped) where n_skipped counts annotations that could not
    be decoded (e.g. compressed RLE without pycocotools).
    """
    mask = np.zeros((height, width), dtype=np.uint8)
    skipped = 0
    for seg in segmentations:
        if isinstance(seg, list):
            for poly in seg:
                pts = np.asarray(poly, dtype=np.float32).reshape(-1, 2)
                if len(pts) >= 3:
                    cv2.fillPoly(mask, [np.round(pts).astype(np.int32)], 1)
        elif isinstance(seg, dict) and "counts" in seg:
            try:
                from pycocotools import mask as mask_utils  # type: ignore

                rle = seg
                if isinstance(seg["counts"], list):
                    rle = mask_utils.frPyObjects(seg, height, width)
                m = mask_utils.decode(rle)
                if m.ndim == 3:
                    m = m.max(axis=2)
                mask = np.maximum(mask, (m > 0).astype(np.uint8))
            except Exception:
                skipped += 1
        else:
            skipped += 1
    return mask, skipped


def find_folder_mask(mask_dir: Path, stem: str) -> Tuple[Optional[Path], Optional[Path]]:
    """Return (lesion_mask_path, pseudo_mask_path) found in ``mask_dir``."""
    if not mask_dir.is_dir():
        return None, None
    lesion, pseudo = None, None
    for p in sorted(mask_dir.iterdir()):
        if p.suffix.lower() not in IMAGE_EXTS:
            continue
        if not (p.stem == stem or p.stem.startswith(stem + "_")):
            continue
        if "_pseudo" in p.stem.lower():
            pseudo = pseudo or p
        elif "uncertain" in p.stem.lower():
            continue
        else:
            lesion = lesion or p
    return lesion, pseudo


def mask_stats(mask01: np.ndarray) -> Tuple[float, int]:
    pos = float(mask01.mean()) if mask01.size else 0.0
    n_comp = max(0, cv2.connectedComponents(mask01.astype(np.uint8))[0] - 1)
    return pos, int(n_comp)


def dice_np(a: np.ndarray, b: np.ndarray) -> float:
    a = a > 0
    b = b > 0
    s = a.sum() + b.sum()
    return 1.0 if s == 0 else float(2.0 * (a & b).sum() / s)


def _read_binary(path: Path, shape: Optional[Tuple[int, int]] = None) -> Optional[np.ndarray]:
    m = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    if m is None:
        return None
    m = (m > 0).astype(np.uint8)
    if shape is not None and m.shape != shape:
        m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST)
    return m


# ---------------------------------------------------------------------------
# Inventory
# ---------------------------------------------------------------------------


@dataclass
class PrepareConfig:
    data_root: Path
    out_dir: Path
    mask_source: str = "coco"
    uncertain_mask_dir: Optional[Path] = None
    val_frac: float = 0.15
    test_frac: float = 0.15
    n_folds: int = 5
    seed: int = 42
    max_hamming: int = 4
    drop_empty: bool = False
    extra: Dict = field(default_factory=dict)


def build_inventory(cfg: PrepareConfig, verbose: bool = True) -> pd.DataFrame:
    """Scan the dataset, rasterise COCO masks, and record every fact per image."""
    children = find_children_root(Path(cfg.data_root))
    out_dir = Path(cfg.out_dir)
    coco_out = out_dir / "masks_coco"
    coco_out.mkdir(parents=True, exist_ok=True)

    caries_index: Dict[str, Path] = {}
    for base in {children.parent, children.parent.parent, Path(cfg.data_root)}:
        cm = base / "caries_masks"
        if cm.is_dir():
            for p in cm.rglob("*_caries_mask.*"):
                caries_index.setdefault(p.name.split("_caries_mask")[0], p)

    rows = []
    subsets = sorted(d for d in children.iterdir() if d.is_dir() and (d / "images").is_dir())
    if verbose:
        print(f"Children's dataset: {children}")
        print(f"Sub-folders with images/: {[d.name for d in subsets]}")
    for subset in subsets:
        coco_file = subset / "annotations.json"
        coco = load_coco_polygons(coco_file) if coco_file.exists() else {}
        mask_dir = next((subset / n for n in ("mask", "masks") if (subset / n).is_dir()), subset / "mask")
        for img_path in sorted((subset / "images").iterdir()):
            if img_path.suffix.lower() not in IMAGE_EXTS:
                continue
            stem = img_path.stem
            uid = f"{subset.name.replace(' ', '_')}__{stem}"
            gray = cv2.imread(str(img_path), cv2.IMREAD_GRAYSCALE)
            if gray is None:
                rows.append({"unique_id": uid, "subset": subset.name, "image_path": str(img_path),
                             "readable": False})
                continue
            h, w = gray.shape
            row = {
                "unique_id": uid,
                "subset": subset.name,
                "stem": stem,
                "image_path": str(img_path),
                "readable": True,
                "width": w,
                "height": h,
                "sha256": sha256_file(img_path),
                "dhash": f"{dhash(gray):016x}",
            }

            # COCO polygons
            coco_rec = coco.get(img_path.name)
            coco_mask = None
            if coco_rec is not None:
                coco_mask, skipped = rasterise_coco(coco_rec["segmentations"], h, w)
                p = coco_out / f"{uid}.png"
                cv2.imwrite(str(p), coco_mask * 255)
                row.update(coco_mask_path=str(p), coco_n_annotations=len(coco_rec["segmentations"]),
                           coco_n_skipped=skipped,
                           coco_declared_size=f"{coco_rec['width']}x{coco_rec['height']}")
                row["coco_pos_frac"], row["coco_n_regions"] = mask_stats(coco_mask)
            else:
                row.update(coco_mask_path="", coco_n_annotations=0)

            # Folder masks
            lesion, pseudo = find_folder_mask(mask_dir, stem)
            row["folder_mask_path"] = str(lesion) if lesion else ""
            row["pseudo_mask_path"] = str(pseudo) if pseudo else ""
            folder_mask = None
            if lesion:
                raw = cv2.imread(str(lesion), cv2.IMREAD_GRAYSCALE)
                row["folder_mask_size"] = f"{raw.shape[1]}x{raw.shape[0]}" if raw is not None else "unreadable"
                folder_mask = _read_binary(lesion, (h, w))
                if folder_mask is not None:
                    row["folder_pos_frac"], row["folder_n_regions"] = mask_stats(folder_mask)

            # caries_masks folder (provenance undocumented)
            cm = caries_index.get(stem)
            row["caries_mask_path"] = str(cm) if cm else ""
            caries_mask = None
            if cm:
                raw = cv2.imread(str(cm), cv2.IMREAD_GRAYSCALE)
                row["caries_mask_size"] = f"{raw.shape[1]}x{raw.shape[0]}" if raw is not None else "unreadable"
                caries_mask = _read_binary(cm, (h, w))
                if caries_mask is not None:
                    row["caries_pos_frac"], row["caries_n_regions"] = mask_stats(caries_mask)

            # Agreement between label sources (resized to image size if needed)
            if coco_mask is not None and folder_mask is not None:
                row["dice_coco_vs_folder"] = dice_np(coco_mask, folder_mask)
            if coco_mask is not None and caries_mask is not None:
                row["dice_coco_vs_caries_masks"] = dice_np(coco_mask, caries_mask)
            if folder_mask is not None and caries_mask is not None:
                row["dice_folder_vs_caries_masks"] = dice_np(folder_mask, caries_mask)

            # Optional uncertainty masks
            if cfg.uncertain_mask_dir:
                ud = Path(cfg.uncertain_mask_dir)
                cands = [ud / f"{uid}_uncertain_mask.png", ud / f"{stem}_uncertain_mask.png"]
                um = next((c for c in cands if c.exists()), None)
                row["uncertain_mask_path"] = str(um) if um else ""
            rows.append(row)

    inv = pd.DataFrame(rows)
    if inv.empty:
        raise RuntimeError(f"No images found under {children}")
    readable = inv["readable"].fillna(False).astype(bool)
    inv["group_id"] = ""
    idx = inv.index[readable]
    inv.loc[idx, "group_id"] = assign_groups(
        inv.loc[idx, "sha256"].tolist(),
        [int(x, 16) for x in inv.loc[idx, "dhash"]],
        cfg.max_hamming,
    )
    inv["group_size"] = inv.groupby("group_id")["unique_id"].transform("count")
    return inv


# ---------------------------------------------------------------------------
# Manifest + split
# ---------------------------------------------------------------------------


def _pick_mask(row: pd.Series, source: str) -> str:
    col = {"coco": "coco_mask_path", "folder": "folder_mask_path", "caries_masks": "caries_mask_path"}[source]
    v = row.get(col, "")
    return v if isinstance(v, str) else ""


def split_groups(
    group_sizes: Dict[str, int],
    val_frac: float,
    test_frac: float,
    n_folds: int,
    seed: int,
) -> Tuple[Dict[str, str], Dict[str, int]]:
    """Seeded group-level split. Returns (group->split, group->fold)."""
    rng = np.random.RandomState(seed)
    groups = sorted(group_sizes)
    rng.shuffle(groups)
    total = sum(group_sizes.values())
    n_test = int(round(total * test_frac))
    n_val = int(round(total * val_frac))
    split: Dict[str, str] = {}
    c_test = c_val = 0
    for g in groups:
        if c_test < n_test:
            split[g] = "test"
            c_test += group_sizes[g]
        elif c_val < n_val:
            split[g] = "val"
            c_val += group_sizes[g]
        else:
            split[g] = "train"
    # K folds over non-test groups, balanced by image count (largest first)
    fold: Dict[str, int] = {}
    load = [0] * max(1, n_folds)
    for g in sorted((g for g in groups if split[g] != "test"), key=lambda g: -group_sizes[g]):
        k = int(np.argmin(load))
        fold[g] = k
        load[k] += group_sizes[g]
    for g in groups:
        fold.setdefault(g, -1)
    return split, fold


def build_manifest(inv: pd.DataFrame, cfg: PrepareConfig) -> Tuple[pd.DataFrame, Dict]:
    if cfg.mask_source not in MASK_SOURCES:
        raise ValueError(f"mask_source must be one of {MASK_SOURCES}")
    df = inv[inv["readable"].fillna(False).astype(bool)].copy()
    df["mask_path"] = df.apply(lambda r: _pick_mask(r, cfg.mask_source), axis=1)
    df["mask_source"] = cfg.mask_source

    excluded = []
    keep = []
    for _, r in df.iterrows():
        reason = ""
        if not r["mask_path"]:
            reason = f"no {cfg.mask_source} mask"
        elif "_pseudo" in Path(r["mask_path"]).name.lower():
            reason = "pseudo (tooth/crown) mask"
        elif cfg.drop_empty:
            pos = r.get({"coco": "coco_pos_frac", "folder": "folder_pos_frac",
                         "caries_masks": "caries_pos_frac"}[cfg.mask_source], 0) or 0
            if pos == 0:
                reason = "empty mask (drop_empty)"
        if reason:
            excluded.append({"unique_id": r["unique_id"], "reason": reason})
        keep.append(not reason)
    df = df[keep].copy()
    if df.empty:
        raise RuntimeError(
            f"No usable images with mask_source='{cfg.mask_source}'. "
            f"Check inventory.csv and try another --mask-source."
        )

    sizes = df.groupby("group_id")["unique_id"].count().to_dict()
    split, fold = split_groups(sizes, cfg.val_frac, cfg.test_frac, cfg.n_folds, cfg.seed)
    df["split"] = df["group_id"].map(split)
    df["fold"] = df["group_id"].map(fold)

    # Leakage self-check: a group must never appear in two splits.
    crossing = df.groupby("group_id")["split"].nunique()
    if (crossing > 1).any():
        raise AssertionError(f"Group crosses splits: {crossing[crossing > 1].index.tolist()}")
    # Hash-level check across splits
    for col in ("sha256", "dhash"):
        per = df.groupby(col)["split"].nunique()
        if (per > 1).any():
            raise AssertionError(f"Duplicate {col} appears in more than one split")

    pos_col = {"coco": "coco_pos_frac", "folder": "folder_pos_frac", "caries_masks": "caries_pos_frac"}[cfg.mask_source]
    summary = {
        "mask_source": cfg.mask_source,
        "seed": cfg.seed,
        "val_frac": cfg.val_frac,
        "test_frac": cfg.test_frac,
        "n_folds": cfg.n_folds,
        "max_hamming": cfg.max_hamming,
        "n_images_found": int(len(inv)),
        "n_unreadable": int((~inv["readable"].fillna(False).astype(bool)).sum()),
        "n_groups_total": int(inv["group_id"].replace("", np.nan).nunique()),
        "n_duplicate_groups": int((inv.groupby("group_id")["unique_id"].count() > 1).sum()),
        "n_excluded": len(excluded),
        "excluded_reasons": pd.Series([e["reason"] for e in excluded]).value_counts().to_dict() if excluded else {},
        "images_per_split": df["split"].value_counts().to_dict(),
        "groups_per_split": df.groupby("split")["group_id"].nunique().to_dict(),
        "images_with_lesion_per_split": df[df.get(pos_col, 0) > 0]["split"].value_counts().to_dict()
        if pos_col in df else {},
        "image_sizes": inv["width"].astype("Int64").astype(str).str.cat(
            inv["height"].astype("Int64").astype(str), sep="x").value_counts().to_dict(),
        "leakage_check": "passed: no group, SHA-256 or dHash appears in more than one split",
    }
    cols = ["unique_id", "subset", "image_path", "mask_path", "mask_source", "split", "fold",
            "group_id", "group_size", "sha256", "dhash", "width", "height"]
    if "uncertain_mask_path" in df:
        cols.append("uncertain_mask_path")
    if pos_col in df:
        cols.append(pos_col)
    return df[cols].reset_index(drop=True), {"summary": summary, "excluded": excluded}


def prepare(cfg: PrepareConfig, verbose: bool = True) -> Tuple[pd.DataFrame, pd.DataFrame, Dict]:
    out = Path(cfg.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    inv = build_inventory(cfg, verbose=verbose)
    inv.to_csv(out / "inventory.csv", index=False)
    manifest, info = build_manifest(inv, cfg)
    manifest.to_csv(out / "manifest.csv", index=False)
    with open(out / "split_summary.json", "w", encoding="utf-8") as f:
        json.dump(info, f, indent=2, default=str)
    if verbose:
        print(json.dumps(info["summary"], indent=2, default=str))
        print(f"Wrote {out / 'inventory.csv'}, {out / 'manifest.csv'}, {out / 'split_summary.json'}")
    return inv, manifest, info
