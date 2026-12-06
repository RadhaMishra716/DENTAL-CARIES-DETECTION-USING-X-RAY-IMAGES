"""Build inventory.csv, manifest.csv and split_summary.json (read-only on the dataset).

Example (Colab)::

    python scripts/prepare_data.py \
        --data-root "/content/drive/MyDrive/DCD/Dental dataset" \
        --out-dir   "/content/drive/MyDrive/DCD/prepared" \
        --mask-source coco --seed 42
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data.prepare import MASK_SOURCES, PrepareConfig, prepare  # noqa: E402

p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--data-root", required=True, help="folder containing \"Children's dental caries segmentation dataset\"")
p.add_argument("--out-dir", required=True, help="where to write outputs (never inside the original dataset)")
p.add_argument("--mask-source", choices=MASK_SOURCES, default="coco")
p.add_argument("--uncertain-mask-dir")
p.add_argument("--val-frac", type=float, default=0.15)
p.add_argument("--test-frac", type=float, default=0.15)
p.add_argument("--n-folds", type=int, default=5)
p.add_argument("--seed", type=int, default=42)
p.add_argument("--max-hamming", type=int, default=4, help="dHash distance treated as the same image (-1 disables)")
p.add_argument("--drop-empty", action="store_true", help="exclude images whose mask is empty")
p.add_argument("--overwrite", action="store_true")
a = p.parse_args()

out = Path(a.out_dir)
if (out / "manifest.csv").exists() and not a.overwrite:
    sys.exit(f"{out / 'manifest.csv'} already exists. Use another --out-dir or --overwrite.")
prepare(PrepareConfig(data_root=Path(a.data_root), out_dir=out, mask_source=a.mask_source,
                      uncertain_mask_dir=Path(a.uncertain_mask_dir) if a.uncertain_mask_dir else None,
                      val_frac=a.val_frac, test_frac=a.test_frac, n_folds=a.n_folds, seed=a.seed,
                      max_hamming=a.max_hamming, drop_empty=a.drop_empty))
