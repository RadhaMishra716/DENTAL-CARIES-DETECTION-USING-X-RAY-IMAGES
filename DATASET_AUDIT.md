# Dataset Audit Report

**Audit Target:** `Dental dataset` (Panoramic Dental Radiographs)  
**Location:** `C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset`  
**Audit Scope:** Read-only inspection of dataset hierarchy, image integrity, resolutions, mask pairings, structured annotations, label taxonomy, train/test splits, and severity indications.

---

## 1. Number of Images

- **Total Image Files:** **3,187** image files across all directories.
- **Unique Images (by MD5 hash):** **2,400** distinct physical radiographs (787 files are cross-split or cross-folder duplicates).

### Breakdown by Sub-Dataset & Directory

| Sub-Dataset | Subfolder / Split | Image Count | Image Format |
| :--- | :--- | :--- | :--- |
| **Adult tooth segmentation** | `Archive/images` | 116 | PNG |
| | `Panoramic radiography database/images` | 598 | PNG |
| | `Dataset and code/train/images` | 1,500 | JPG |
| | `Dataset and code/test/images` | 478 | JPG |
| | `Dataset and code/test/masks_supplementary/img` | 202 | PNG |
| **Children's caries segmentation** | `Train/images` | 70 | PNG |
| | `Test/images` | 30 | PNG |
| | `Supplemental content-93/images` | 93 | 92 PNG, 1 JPG |
| **Pediatric disease detection** | `Train/images` | 70 | PNG |
| | `Test/images` | 30 | PNG |
| **Total** | | **3,187** | **1,208 PNG, 1,979 JPG** |

---

## 2. Image Formats and Sizes

All 3,187 images were decoded and verified using `.NET System.Drawing.Image`. The dataset standardizes strictly on **two uniform resolutions**:

1. **2000 × 942 pixels:**
   - **Cohorts:** Adult Archive (116), Adult Panoramic database (598), Children's dataset (193), Pediatric dataset (100).
   - **Formats:** PNG (except 1 JPG in Children Supplemental: `cate1_059.jpg`).
   - **File Size Range:** 97.2 KB to 2.75 MB (typical PNG: ~800 KB – 1.1 MB).
2. **1991 × 1127 pixels:**
   - **Cohorts:** Adult Dataset and code (`train`: 1,500, `test`: 478, `masks_supplementary`: 202).
   - **Formats:** JPG (train/test) and PNG (supplementary).
   - **File Size Range:** 95.8 KB to 216.8 KB (compressed JPG).
3. **Embedded Image Data:**
   - In `Pediatric dental disease detection dataset`, all 100 LabelMe JSON files contain complete base64-encoded image strings in the `imageData` field alongside image dimensions (2000 × 942).

---

## 3. Number of Masks / Annotations

Every image has a corresponding annotation. **0 orphan images and 0 orphan masks** exist across all folders.

### Pixel-Level Segmentation Masks (3,087 mask files)
- **Adult tooth segmentation:**
  - `Archive/mask`: 116 PNG masks (2000 × 942)
  - `Panoramic radiography database/mask`: 598 PNG masks (2000 × 942)
  - `Dataset and code/train/masks`: 1,500 BMP masks (1991 × 1127)
  - `Dataset and code/test/masks`: 478 masks (202 PNG + 276 BMP, 1991 × 1127)
  - `Dataset and code/test/masks_supplementary/mask`: 202 PNG masks (1991 × 1127)
- **Children's dental caries segmentation:**
  - `Train/mask`: 70 PNG masks (2000 × 942)
  - `Test/mask`: 30 PNG masks (2000 × 942)
  - `Supplemental content-93/mask`: 93 PNG masks (2000 × 942)

### Vector / Structured JSON Annotations (105 JSON files)
- **COCO Format Annotations (5 files):**
  - Adult `train.json`: 1,224 images, 1,224 tooth polygon/RLE instances *(Note: 276 train images omitted from JSON)*.
  - Adult `test.json`: 193 images, 6,987 tooth polygon/RLE instances *(Note: 285 test images omitted from JSON)*.
  - Children `Train/annotations.json`: 70 images, 1,258 caries polygon instances.
  - Children `Test/annotations.json`: 30 images, 87 caries polygon instances.
  - Children `Supplemental/annotations.json`: 93 images, 2,664 caries polygon instances.
- **LabelMe Format Annotations (100 files):**
  - Pediatric `Train/label` (70 JSONs) & `Test/label` (30 JSONs): **448 bounding boxes** total (`shape_type: rectangle`).

---

## 4. Available Labels and Classes

The dataset addresses three distinct clinical dental tasks with different class taxonomies:

### A. Tooth Segmentation (Adult Dataset)
- **Class Label:** Single foreground class: `tooth` (`category_id: 1`, `supercategory: teeth`).
- **File Prefix Categories (`cate1` – `cate10`):** Group adult scans into 10 radiographic categories (e.g., dentition characteristics/categories, ranging from 45 to 457 images per category in train).

### B. Caries Segmentation (Children's Dataset)
- **Class Label:** Binary segmentation task:
  - `Train` & `Test`: `龋齿分割` (Dental caries segmentation, `category_id: 1`)
  - `Supplemental content-93`: `龋齿` (Dental caries, `category_id: 1`)

### C. Pediatric Dental Disease Detection (Pediatric Dataset)
- **Class Labels:** 6 diagnostic bounding box classes across 448 annotations:
  1. **龋病 (Dental Caries):** 314 boxes (70.1%)
  2. **深窝沟 (Deep Pit and Fissure):** 35 boxes (7.8%)
  3. **根尖周炎 (Periapical Periodontitis):** 34 boxes (7.6%)
  4. **牙髓炎 (Pulpitis):** 29 boxes (6.5%)
  5. **牙齿发育异常 (Dental Developmental Anomaly):** 24 boxes (5.4%)
  6. **其他 (Other):** 12 boxes (2.7%)

---

## 5. Train / Validation / Test Split & Data Leakage Audit

### Official Split Structure
- **Validation Split:** **None** (0 validation splits exist anywhere).
- **Adult tooth segmentation:** `Dataset and code` provides 1,500 train images and 478 test images; `Archive` (116) and `Panoramic radiography database` (598) are unsplit.
- **Children's caries segmentation:** `Train` (70 images), `Test` (30 images), `Supplemental` (93 images).
- **Pediatric disease detection:** `Train` (70 images), `Test` (30 images).

### Critical Data Contamination Findings
1. **Adult Test Set Contamination (100% Leakage):**
   - **All 478 images** in `Adult.../test/images` are **exact binary duplicates (identical MD5)** of images in `Adult.../train/images` (spanning all of `cate1`, `cate2`, `cate3`, and `cate4`).
2. **Children's Test Set Contamination (93.3% Leakage):**
   - **28 out of 30 images** in `Children's.../Test/images` are exact duplicates of images in `Children's.../Train/images`. Only 2 test images are unique.
3. **Pediatric vs. Children Image Identity:**
   - The Pediatric dataset (`Train` 70, `Test` 30) uses the **exact same 100 images** as the Children's dataset, duplicating the 28/30 test set leakage.
4. **Archive vs. Panoramic Database Identity:**
   - **All 116 images** in `Archive/images` are exact duplicates of files in `Panoramic radiography database/images`.

---

## 6. Severity Labels

- **Severity Labels Exist?** **NO.**
- **Details:**
  - No numerical scales (ICDAS 1–6, D1–D4, C1–C4), depth metrics (enamel vs. dentin vs. pulp), or clinical grade tags (mild / moderate / severe) exist in any JSON metadata, bounding box flags (`flags: {}`), mask values, or filenames.
  - In the Pediatric dataset, disease progression is captured categorically as distinct diagnostic classes (`龋病` caries vs. `牙髓炎` pulpitis vs. `根尖周炎` periapical inflammation), but no severity staging is annotated for individual caries lesions.

---

## 7. Missing and Corrupt Files

- **Corrupted Image / Mask Files:** **0** (All 3,187 images and 3,087 masks successfully opened and verified with no read or header errors).
- **Corrupted JSON Annotations:** **0** (All 105 JSON files parsed without syntax or formatting errors).
- **Missing / Unmatched Masks:** **0** (100% 1-to-1 matching between images and segmentation masks / LabelMe JSONs).
- **Dataset Discrepancies:**
  - **Adult COCO train.json Discrepancy:** Only 1,224 of the 1,500 train images are registered in `train.json` (276 images from `cate2`, `cate3`, `cate4` are omitted from the JSON, though their `.bmp` mask files are present in `train/masks`).
  - **Adult COCO test.json Discrepancy:** Only 193 of the 478 test images are registered in `test.json` (285 images omitted from JSON, though masks exist).
  - **Heterogeneous Mask Formats:** Adult test masks are split across formats (202 `.png` and 276 `.bmp`).
  - **Supplemental Format Outlier:** One image in `Supplemental content-93/images` is `.jpg` (`cate1_059.jpg`), while the other 92 are `.png`.
  - **Redundant Archive:** `Dental dataset.zip` (1.53 GB) in the parent folder contains the exact same 6,415 entries as the extracted directory.
