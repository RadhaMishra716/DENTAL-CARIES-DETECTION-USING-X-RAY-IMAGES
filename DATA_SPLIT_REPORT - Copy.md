# Data Split & Integrity Report: Dental Caries Segmentation

**Dataset Target:** Children's Dental Caries Segmentation Dataset  
**Source Location:** `C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Children's dental caries segmentation dataset`  
**Generated Split Manifests:** `C:\Users\sonam\OneDrive\Desktop\DCD\splits/`  
**Status:** Non-destructive split completed, verified, and audited. Zero original files modified or deleted.

---

## 1. Initial Dataset Selection & Scope

The **Children's Dental Caries Segmentation Dataset** was selected as the foundational benchmark for dental caries research. This dataset contains pixel-level annotations specifically dedicated to dental caries segmentation on pediatric panoramic radiographs (OPGs).

Across its three source cohorts (`Train`, `Test`, and `Supplemental content-93`), the dataset comprises **193 panoramic radiographs**:
- `Train`: 70 radiographs
- `Test`: 30 radiographs
- `Supplemental content-93`: 93 radiographs

All images share a uniform resolution of **2000 × 942 pixels** and are formatted as PNG (with a single JPG in supplemental content, `cate7_0008.jpg`).

---

## 2. Duplicate Analysis, Hash Verification & Disambiguation

### Binary Hash Verification
To prevent cross-split contamination, MD5 cryptographic hashes were computed across all 193 image files:
- **Total image files scanned:** 193
- **Unique MD5 hashes:** **193**
- **Exact duplicate images (identical hash):** **0**

### The Critical Filename Collision Hazard
Although all 193 images represent distinct scans (different patients and binary hashes), **28 images in `Test/images` share identical filenames (`cate1_000.png` through `cate1_027.png`) with images in `Train/images`**:

| Filename | Train File Size | Train MD5 Hash | Test File Size | Test MD5 Hash | Binary Identical? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `cate1_000.png` | 1,011,210 B | `F665B6D1...` | 1,053,816 B | `3AF5846D...` | **False** (Different Scans) |
| `cate1_001.png` | 984,421 B | `426CFA85...` | 987,552 B | `C74CC103...` | **False** (Different Scans) |
| `cate1_002.png` | 963,762 B | `1538CE12...` | 1,016,563 B | `2897B685...` | **False** (Different Scans) |

> [!WARNING]
> **Filename Overwrite Hazard:** If `Train` and `Test` directories are ever merged into a flat directory without path-prefixing or disambiguation, 28 distinct patient scans would be irreversibly overwritten and lost.

**Solution Implemented:** Every image is assigned an immutable `UniqueId` based on its source cohort and basename:
- `train_cate1_xxx` (from `Train/`)
- `test_cate1_xxx` (from `Test/`)
- `supp_cate1_xxxx` (from `Supplemental content-93/`)

---

## 3. Train / Validation / Test Split Structure

A stratified **70% / 15% / 15%** split was constructed using a deterministic pseudo-random seed (`seed = 42`) to guarantee 100% reproducibility. The split is stratified across source cohorts to preserve representative cohort proportions and balanced caries lesion density across all three partitions.

### Split Summary Table

| Split Partition | Image Count | Percentage | Cohort Breakdown (`Train` / `Test` / `Supp`) | Total Caries Lesions | Mean Lesions / Image | Total Caries Mask Pixels |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Train** | **135** | 69.95% | 49 / 21 / 65 | 2,771 | 20.53 | 120,454,851 |
| **Validation** | **29** | 15.03% | 10 / 5 / 14 | 610 | 21.03 | 27,445,971 |
| **Test** | **29** | 15.03% | 11 / 4 / 14 | 628 | 21.66 | 26,944,398 |
| **Total** | **193** | **100.0%** | **70 / 30 / 93** | **4,009** | **20.77** | **174,845,220** |

### Zero-Overlap & Leakage Verification
- **Train vs. Validation Hash Overlap:** **0**
- **Train vs. Test Hash Overlap:** **0**
- **Validation vs. Test Hash Overlap:** **0**
- **Duplicate Unique IDs:** **0**

---

## 4. Mask & Annotation Pairing Verification

Each image record was individually verified for 1-to-1 pairing against both its binary mask file and its COCO polygon annotations:

- **Missing Images on Disk:** **0** (135 Train, 29 Val, 29 Test all resolve directly).
- **Missing Masks on Disk:** **0** (135 Train, 29 Val, 29 Test all resolve directly).
- **Mask Format & Sizing:** All masks are 2000 × 942 pixels, exactly matching the spatial dimensions of their input radiographs.
- **COCO JSON Pairing:**
  - `train_coco.json`: 135 images, 2,771 polygon annotations (`category_id: 1`, `name: "caries"`).
  - `val_coco.json`: 29 images, 610 polygon annotations (`category_id: 1`, `name: "caries"`).
  - `test_coco.json`: 29 images, 628 polygon annotations (`category_id: 1`, `name: "caries"`).

---

## 5. Non-Destructive Operation Guarantee

In accordance with strict research data governance:
- **0 original files** were altered, moved, overwritten, or deleted in `Dental dataset/`.
- All outputs are stored exclusively in the newly created `splits/` directory.
- All file paths inside the CSV manifests and COCO JSON files use normalized relative paths (e.g., `Dental dataset/Children's dental caries segmentation dataset/Train/images/cate1_001.png`), ensuring immediate portability across Windows, Linux, and cloud training environments.

---

## 6. Generated Split Files Reference

All split manifests have been generated in `C:\Users\sonam\OneDrive\Desktop\DCD\splits/`:

1. **`splits/train.csv` (135 records):** Contains `UniqueId`, `SourceFolder`, `ImageFileName`, `RelativeImagePath`, `RelativeMaskPath`, `MD5`, `Width`, `Height`, `MaskCariesPixels`, `CocoAnns`, `Split`.
2. **`splits/val.csv` (29 records):** Validation split manifest with the same columns.
3. **`splits/test.csv` (29 records):** Held-out test split manifest with the same columns.
4. **`splits/all_splits.csv` (193 records):** Comprehensive master manifest combining all partitions.
5. **`splits/train_coco.json`:** Standard COCO polygon segmentation format for the training partition.
6. **`splits/val_coco.json`:** Standard COCO polygon segmentation format for the validation partition.
7. **`splits/test_coco.json`:** Standard COCO polygon segmentation format for the test partition.
8. **`splits/split_manifest.json`:** High-level machine-readable metadata and verification summary.

---

## 7. Research Limitations & Methodological Recommendations

Because the total volume of unique images ($N = 193$) is modest, direct naive training and evaluation entail several methodological limitations that must be addressed in your research paper:

### A. High Metric Variance on the Small Test Set ($N = 29$)
- In a test cohort of only 29 panoramic radiographs, **each individual image accounts for $\sim 3.45\%$ of the total evaluation metric** (e.g., Mean IoU, Dice coefficient, or Average Precision).
- A single challenging or atypical case (e.g., severe artifact, overlapping crown, or unusual eruption pattern) will cause substantial fluctuations in test metrics, leading to wide confidence intervals and potentially misleading conclusions about model superiority.

### B. Validation Set Instability ($N = 29$)
- Using only 29 images for model checkpointing and early stopping can cause the model to stop on a checkpoint that overfits to the validation set's idiosyncrasies rather than one that generalizes best.

### C. Domain & Scanner Homogeneity
- All scans originate from the same acquisition system ($2000 \times 942$ resolution). Models trained solely on this dataset may experience performance degradation when evaluated on scans from other clinic sites or different X-ray machines (domain shift).

### D. Recommended Methodological Best Practices
1. **5-Fold Cross-Validation:** Alongside reporting held-out test metrics ($N = 29$), conduct a 5-fold cross-validation across the combined dataset ($N = 193$) to report mean $\pm$ standard deviation across all folds.
2. **Bootstrap Confidence Intervals:** Compute and report 95% bootstrap confidence intervals for all reported Dice / IoU scores.
3. **Heavy Pre-training & Transfer Learning:** Utilize backbones pre-trained on large-scale vision benchmarks (ImageNet) or medical imaging datasets (RadImageNet) before fine-tuning.
4. **Extensive Data Augmentation:** Employ aggressive spatial and intensity augmentations (random affine transformations, horizontal flips, elastic deformations, brightness/contrast jitter, and random Gaussian noise) to prevent overfitting.
