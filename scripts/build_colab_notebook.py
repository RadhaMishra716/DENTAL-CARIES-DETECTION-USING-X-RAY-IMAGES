"""Generate notebooks/DCD_End_to_End_Colab.ipynb (always valid JSON).

Edit the CELLS list below, then run:  python scripts/build_colab_notebook.py
"""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "notebooks" / "DCD_End_to_End_Colab.ipynb"

CELLS = []


def md(text):
    CELLS.append(("markdown", text.strip("\n")))


def code(text):
    CELLS.append(("code", text.strip("\n")))


md(r"""
# Dental Caries Segmentation: end-to-end Colab run

This notebook runs the whole project in order. Run the cells top to bottom.

| Step | What happens | Changes your data? |
|---|---|---|
| 0 | GPU check, mount Drive, get code | No |
| 1 | Inventory + leakage-safe split -> `prepared/` folder | No (writes new files only) |
| 2 | Visual overlay check of image + mask | No |
| 3 | Overfit sanity check (proves the pipeline can learn) | No |
| 4 | Train M1 (Attention Residual U-Net) | No |
| 5 | Ablation M2, M3, M4 (optional, same settings) | No |
| 6 | Threshold choice on **validation** only | No |
| 7 | **Test** evaluation, once, at the end | No |
| 8 | Grad-CAM / attention maps | No |

**Rules built into the code**
* Original images and masks are only read, never written.
* `_pseudo` masks (tooth/crown regions) are never used as lesion labels.
* The test split is never used for training or model choice. `src/evaluate.py` refuses to run on test unless you pass `--confirm-test`.
* Every report says: *Dice/IoU are measured against the dataset's annotations, NOT clinically verified caries-lesion ground truth.*
""")

md("## 0. Setup\n\nRuntime > Change runtime type > **T4 GPU**. Then run the cells below.")
code(r"""
!nvidia-smi --query-gpu=name,memory.total --format=csv || echo "No GPU: Runtime > Change runtime type > T4 GPU"
""")
code(r"""
from google.colab import drive
drive.mount('/content/drive')
""")
md(r"""
### Paths: edit these if your folders are different
`DATA_ROOT` must be the folder that contains **`Children's dental caries segmentation dataset`**.
`PREP_DIR` and `RUNS_DIR` are new folders. Use a new name (for example `_v2`) for a fresh experiment so old results are never overwritten.
""")
code(r"""
DCD_DIR   = '/content/drive/MyDrive/DCD'
# --- Code: either a zip you uploaded to Drive, or GitHub ---
CODE_ZIP  = f'{DCD_DIR}/DCD_colab_training.zip'   # the zip from Claude; if missing, code is cloned from GitHub
REPO_URL  = 'https://github.com/RadhaMishra716/DENTAL-CARIES-DETECTION-USING-X-RAY-IMAGES.git'
BRANCH    = 'main'          # used only when cloning; use the PR branch name until the PR is merged
REPO_DIR  = '/content/dcd'
# --- Data: either the dataset zip on Drive (copied to fast local disk), or the extracted folder on Drive ---
DATA_ZIP  = f'{DCD_DIR}/Dental dataset.zip'       # if this file exists it is unzipped to /content/data
DATA_ROOT = f'{DCD_DIR}/Dental dataset'           # used when DATA_ZIP does not exist
# --- Outputs (new folders; use _v2 etc. for a fresh experiment) ---
PREP_DIR  = f'{DCD_DIR}/prepared_v1'
RUNS_DIR  = f'{DCD_DIR}/runs_v1'
MASK_SOURCE = 'coco'        # 'coco' (dataset's own lesion polygons), 'folder', or 'caries_masks'
SEED = 42
import os; os.makedirs(RUNS_DIR, exist_ok=True)
""")
code(r"""
# Unzip the dataset to local disk (much faster than reading from Drive during training).
# The original zip on Drive is only read, never changed.
import os, zipfile
if os.path.exists(DATA_ZIP):
    if not os.path.isdir('/content/data'):
        print('Unzipping', DATA_ZIP, '... (a few minutes for ~1.5 GB)')
        zipfile.ZipFile(DATA_ZIP).extractall('/content/data')
    DATA_ROOT = '/content/data'
print('DATA_ROOT =', DATA_ROOT, '| exists:', os.path.isdir(DATA_ROOT))
!ls "{DATA_ROOT}" | head
""")
md(r"""
Get the code. If `CODE_ZIP` exists on Drive it is used. Otherwise the code is cloned from GitHub; if the repository is **private**, add a read-only GitHub token to Colab's **Secrets** panel (key icon) as `GITHUB_TOKEN`.
""")
code(r"""
import os, subprocess, zipfile
if not os.path.isdir(REPO_DIR):
    if os.path.exists(CODE_ZIP):
        zipfile.ZipFile(CODE_ZIP).extractall('/content/_code')
        inner = [d for d in os.listdir('/content/_code') if os.path.isdir(f'/content/_code/{d}')]
        src = f'/content/_code/{inner[0]}' if len(inner) == 1 else '/content/_code'
        os.rename(src, REPO_DIR)
        print('Code from', CODE_ZIP)
    else:
        token = None
        try:
            from google.colab import userdata
            token = userdata.get('GITHUB_TOKEN')
        except Exception:
            pass
        url = REPO_URL.replace('https://', f'https://{token}@') if token else REPO_URL
        subprocess.run(['git', 'clone', '--depth', '1', '--branch', BRANCH, url, REPO_DIR], check=True)
%cd {REPO_DIR}
!pip -q install -r requirements.txt
""")
code(r"""
!python -m pytest -q tests/test_pipeline.py -k "not overfit"   # ~1 min: checks the code on synthetic data
""")

md(r"""
## 1. Inventory and leakage-safe split
Reads every Children's image, records size, SHA-256 and a perceptual hash, rasterises the COCO lesion polygons, compares them with the other mask folders, merges duplicate images into one group, and splits **groups** (70/15/15) with a fixed seed. Writes `inventory.csv`, `manifest.csv`, `split_summary.json` into `PREP_DIR`.
""")
code(r"""
!python scripts/prepare_data.py --data-root "{DATA_ROOT}" --out-dir "{PREP_DIR}" --mask-source {MASK_SOURCE} --seed {SEED}
""")
code(r"""
import pandas as pd, json
inv = pd.read_csv(f'{PREP_DIR}/inventory.csv')
man = pd.read_csv(f'{PREP_DIR}/manifest.csv')
print('Images per sub-folder:'); print(inv['subset'].value_counts(), '\n')
print('Image sizes (WxH):'); print((inv['width'].astype(str)+'x'+inv['height'].astype(str)).value_counts(), '\n')
for c in ['coco_mask_path','folder_mask_path','pseudo_mask_path','caries_mask_path']:
    if c in inv: print(f'{c:20s} available for {(inv[c].fillna("")!="").sum()} images')
for c in ['folder_mask_size','caries_mask_size']:
    if c in inv: print(f'\n{c}:'); print(inv[c].value_counts())
for c in ['dice_coco_vs_folder','dice_coco_vs_caries_masks','dice_folder_vs_caries_masks']:
    if c in inv and inv[c].notna().any():
        print(f'\n{c}: median {inv[c].median():.3f}, min {inv[c].min():.3f}, n={inv[c].notna().sum()}')
print('\nDuplicate groups (same picture, several files):', (inv.groupby('group_id').size()>1).sum())
print(json.dumps(json.load(open(f'{PREP_DIR}/split_summary.json'))['summary'], indent=2))
""")
md(r"""
**Read this output before going on. Please share it with me.**
* `dice_coco_vs_caries_masks` near 1.0 means the 178 undocumented masks were drawn from the dataset's own polygons, which documents their source.
* If `coco` masks are missing, set `MASK_SOURCE = 'folder'` or `'caries_masks'` above and re-run Step 1 into a new `PREP_DIR`.
""")

md("## 2. Visual alignment check\nGreen outline = lesion mask drawn on the radiograph at native resolution. The outlines must sit on dark carious areas of teeth. If they are shifted or stretched, stop and tell me.")
code(r"""
import cv2, numpy as np, matplotlib.pyplot as plt, os
rng = np.random.RandomState(0)
pos_col = next((c for c in man.columns if c.endswith('_pos_frac')), None)
pool = man[man[pos_col] > 0] if pos_col else man      # prefer images that contain lesions
rows = pool.sample(min(8, len(pool)), random_state=0)
os.makedirs(f'{PREP_DIR}/overlays', exist_ok=True)
for _, r in rows.iterrows():
    img = cv2.cvtColor(cv2.imread(r['image_path']), cv2.COLOR_BGR2RGB)
    m = cv2.imread(r['mask_path'], 0)
    if m.shape != img.shape[:2]:
        print('size differs, resizing mask for display:', r['unique_id'], m.shape, img.shape[:2])
        m = cv2.resize(m, (img.shape[1], img.shape[0]), interpolation=cv2.INTER_NEAREST)
    cnts, _ = cv2.findContours((m > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    vis = img.copy(); cv2.drawContours(vis, cnts, -1, (0, 255, 0), 2)
    plt.figure(figsize=(16, 5)); plt.imshow(vis); plt.title(f"{r['unique_id']}  split={r['split']}"); plt.axis('off')
    plt.savefig(f"{PREP_DIR}/overlays/{r['unique_id']}.png", bbox_inches='tight'); plt.show()
""")
code(r"""
# What the model actually sees after preprocessing and augmentation (image, mask, valid-pixel mask)
import sys; sys.path.insert(0, REPO_DIR)
from src.data.dataset import get_dataloaders
tr, va, te = get_dataloaders(manifest_csv=f'{PREP_DIR}/manifest.csv', target_size=(512, 1024), batch_size=2, num_workers=0)
b = next(iter(tr))
fig, ax = plt.subplots(2, 3, figsize=(18, 6))
for i in range(2):
    x = b['image'][i].permute(1, 2, 0).numpy(); x = (x - x.min()) / (x.max() - x.min())
    ax[i,0].imshow(x); ax[i,1].imshow(x); ax[i,1].imshow(b['mask'][i,0], alpha=.5, cmap='autumn'); ax[i,2].imshow(b['valid_mask'][i,0], cmap='gray', vmin=0, vmax=1)
    for a in ax[i]: a.axis('off')
ax[0,0].set_title('input'); ax[0,1].set_title('mask overlay'); ax[0,2].set_title('valid pixels (white)'); plt.show()
""")

md(r"""
## 3. Overfit sanity check
Train on a single batch and validate on the same batch. Validation Dice should climb above ~0.8. If it does not, the pipeline has a problem and real training would be meaningless. Takes a few minutes.
""")
code(r"""
!python src/train.py --manifest "{PREP_DIR}/manifest.csv" --model m1 --base-channels 16 --overfit-batches 1 --batch-size 2 --epochs 150 --lr 1e-3 --scheduler none --seed {SEED} --save-dir "{RUNS_DIR}/overfit_check" --num-workers 2
""")

md(r"""
## 4. Train M1 (Attention Residual U-Net)
Settings: 512x1024 input, CLAHE, Dice+BCE loss, AdamW 3e-4, cosine LR, 100 epochs, early stopping (patience 20) on validation Dice, mixed precision. Time on a T4 is not measured yet; expect roughly 30-60 minutes. If Colab disconnects, re-run with `--resume "{RUNS_DIR}/m1_seed42/latest_model.pth"`.
If you get *CUDA out of memory*, use `--batch-size 2`.
""")
code(r"""
COMMON = f'--manifest "{PREP_DIR}/manifest.csv" --epochs 100 --batch-size 4 --base-channels 32 --loss dice_bce --lr 3e-4 --patience 20 --num-workers 2'
!python src/train.py {COMMON} --model m1 --seed {SEED} --save-dir "{RUNS_DIR}/m1_seed{SEED}"
""")
code(r"""
from IPython.display import Image, display
display(Image(f'{RUNS_DIR}/m1_seed{SEED}/learning_curves.png'))
""")

md(r"""
## 5. Ablation: M2, M3, M4 (optional but needed for the paper)
Same data, loss, seed and epochs; only the architecture changes. For a stronger paper, repeat with seeds 0, 1, 2 and report mean +/- std.
""")
code(r"""
RUN_ABLATION = False   # set True when you have GPU time (about 3x the M1 time)
SEEDS = [SEED]         # e.g. [0, 1, 2] for mean +/- std
if RUN_ABLATION:
    for s in SEEDS:
        for m in ['m1', 'm2', 'm3', 'm4']:
            out = f'{RUNS_DIR}/{m}_seed{s}'
            if os.path.exists(f'{out}/best_model.pth'):
                print('skip existing', out); continue
            !python src/train.py {COMMON} --model {m} --seed {s} --save-dir "{out}"
""")

md(r"""
## 6. Choose the threshold on validation only
""")
code(r"""
import glob
runs = sorted(d for d in glob.glob(f'{RUNS_DIR}/m*_seed*') if os.path.exists(f'{d}/best_model.pth'))
for d in runs:
    !python src/evaluate.py --checkpoint "{d}/best_model.pth" --manifest "{PREP_DIR}/manifest.csv" --split val --threshold-sweep --out-dir "{d}/eval_val"
rows = []
for d in runs:
    rep = json.load(open(f'{d}/eval_val/report_val.json')); m = rep['metrics']
    rows.append({'run': os.path.basename(d), 'threshold': rep['threshold'], 'val_dice': m['mean_dice'], 'val_iou': m['mean_iou'],
                 'val_precision': m['mean_precision'], 'val_recall': m['mean_recall'], 'val_dice_lesion_imgs': m['mean_dice_lesion_images'],
                 'lesion_recall': m['lesion_detection_recall'], 'fp_regions_per_img': m['fp_regions_per_image']})
val_table = pd.DataFrame(rows); val_table.to_csv(f'{RUNS_DIR}/validation_comparison.csv', index=False); val_table
""")

md(r"""
## 7. Test evaluation: run ONCE, at the very end
Only after every choice (model, loss, threshold) is final. Set `RUN_TEST = True` deliberately.
""")
code(r"""
RUN_TEST = False
FINAL_RUN = f'{RUNS_DIR}/m1_seed{SEED}'
if RUN_TEST:
    t = json.load(open(f'{FINAL_RUN}/eval_val/report_val.json'))['threshold']
    !python src/evaluate.py --checkpoint "{FINAL_RUN}/best_model.pth" --manifest "{PREP_DIR}/manifest.csv" --split test --threshold {t} --confirm-test --out-dir "{FINAL_RUN}/eval_test"
""")

md("## 8. Explainability: Grad-CAM and attention-gate maps (validation images)")
code(r"""
!python src/explain.py --checkpoint "{RUNS_DIR}/m1_seed{SEED}/best_model.pth" --manifest "{PREP_DIR}/manifest.csv" --split val --n 6 --out-dir "{RUNS_DIR}/m1_seed{SEED}/explain"
for p in sorted(glob.glob(f'{RUNS_DIR}/m1_seed{SEED}/explain/*.png'))[:6]:
    display(Image(p))
""")
md(r"""
## Share back with me
Send these files from Drive (they are small):
* `prepared_v1/split_summary.json` and the printed inventory output
* `runs_v1/*/training_history.csv`, `runs_v1/*/config.json`
* `runs_v1/*/eval_val/report_val.json`, `runs_v1/validation_comparison.csv`
* a few images from `prepared_v1/overlays/` and `eval_val/overlays/`
""")


def to_nb(cells):
    out = []
    for kind, text in cells:
        lines = text.split("\n")
        src = [l + "\n" for l in lines[:-1]] + [lines[-1]]
        c = {"cell_type": kind, "metadata": {}, "source": src}
        if kind == "code":
            c.update(execution_count=None, outputs=[])
        out.append(c)
    return {"cells": out, "metadata": {"accelerator": "GPU", "colab": {"provenance": []},
                                       "kernelspec": {"display_name": "Python 3", "name": "python3"},
                                       "language_info": {"name": "python"}},
            "nbformat": 4, "nbformat_minor": 5}


if __name__ == "__main__":
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(to_nb(CELLS), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {OUT} ({len(CELLS)} cells)")
