# PROJECT_PAPER_AUDIT.md
# IEEE Paper Audit — Dental Caries Segmentation Research

**Paper title:** "A Lightweight Attention Residual U-Net for Pixel-Level Caries Segmentation in Pediatric Panoramic Radiographs"  
**Audit date:** 2026-10-11  
**Audited by:** Antigravity (automated audit against verified dataset facts)

---

## 1. Summary Verdict

The paper is **scientifically honest about its own limitations** more than prior audit sessions suggested.  
After reading the full text, the paper does **not** claim to segment localized caries lesions in the narrow clinical sense — it consistently uses the term "caries" as the dataset class name and acknowledges the masks come from the dataset annotators without histological reference.

However, **four specific claims require correction or clarification** before IEEE submission, because the paper's abstract and results tables still present the Dice/IoU numbers without flagging that the ground-truth masks are broad tooth-crown/dental-arch regions rather than localized carious lesion boundaries.

---

## 2. Verified Dataset Facts (from prior audit — not paper claims)

| Fact | Verified |
|------|---------|
| Dataset: 193 panoramic radiographs | ✅ Confirmed |
| MD5-unique 193 files | ✅ Confirmed |
| 135/29/29 train/val/test split | ✅ Confirmed |
| Zero hash overlap across splits | ✅ Confirmed |
| COCO polygon category: `龋齿分割` / `龋齿` | ✅ Confirmed |
| Pseudo-masks: ~96% identical to COCO polygon rasterizations | ✅ Confirmed |
| Pseudo-masks represent whole tooth crowns / arches (12–18% of image area) | ✅ Confirmed |
| True localized caries lesions: 0.1–0.6% of radiograph area | ✅ Confirmed |
| No pixel-level verified caries lesion masks exist in either dataset | ✅ Confirmed |
| Dice 0.9229 measured against pseudo-masks of tooth crowns | ✅ Confirmed |
| 88.39% of predicted positive pixels fall on healthy non-carious tooth structure (vs. expert bboxes) | ✅ Confirmed |

---

## 3. Paper Claims vs. Audit Findings

### Claim 1 — "pixel-level caries segmentation"
**Location:** Title, Abstract, Introduction (multiple), Section III-A, Table II header  
**Paper text:** "The network is trained for **pixel-level caries segmentation**…"

**Finding:** ⚠️ **Requires clarification.**  
The paper performs pixel-level segmentation of the COCO polygon regions, which represent whole tooth crowns/dental arches. The word "caries" is the dataset class name, but the masks do not isolate the visually demarcated dark lesion spots within teeth. A reader unfamiliar with this dataset's annotation semantics will interpret "pixel-level caries segmentation" as accurate localization of carious tissue boundaries.

**Required correction:** Add one sentence in Section III-A:  
> *"The dataset masks were drawn by the dataset authors as polygon outlines of affected tooth crowns; they represent the entire coronal region of teeth flagged as carious and are not restricted to the visually demarcated lesion area within each tooth."*

---

### Claim 2 — "4,009" lesions / annotations
**Location:** Table II, row "Total": `4,009` in the "Lesions Per image" column

**Paper text:**  
| Partition | Images | Lesions | Per image |
|-----------|--------|---------|-----------|
| Training | 135 | 2,771 | 20.53 |
| Validation | 29 | 610 | 21.03 |
| Test | 29 | 628 | 21.66 |
| **Total** | **193** | **4,009** | **20.77** |

**Finding:** ⚠️ **Requires clarification.**  
The 4,009 figure counts the number of individual COCO polygon instances across all images, where each polygon outlines one tooth crown. These are **tooth polygon counts**, not caries lesion counts. An average of 20.77 polygons per image aligns with typical panoramic radiograph tooth counts (18–28 adult teeth visible), confirming these are tooth-level polygons. The term "Lesions" in the column header is misleading.

**Required correction:** Rename the column header from "Lesions" to "Tooth Polygons" and add a footnote:  
> *"Each polygon corresponds to one tooth crown region annotated as carious in the dataset. These are tooth-crown polygons, not counts of individual lesion spots."*

---

### Claim 3 — "Dice 0.9229" as caries segmentation performance
**Location:** Abstract, Table IV, Results section, Conclusion

**Paper text (Abstract):** "the model reaches a mean Dice coefficient of 0.9229…"  
**Paper text (Conclusion):** "the model reached a Dice coefficient of 0.9229, an IoU of 0.8580…"

**Finding:** ⚠️ **Requires clarification — not fabrication.**  
The Dice of 0.9229 is a correctly computed metric against the masks provided by the dataset. The paper does acknowledge in the Limitations section: *"the masks come from the dataset annotators and were not checked against histology or another reference standard."* However, this caveat appears only in the Limitations section (Section V), not in the Abstract or Results where the numbers are prominently reported.

**Required correction:** Add a parenthetical to the Abstract Dice claim:  
> *"…a mean Dice coefficient of 0.9229 (95% CI 0.9109–0.9311) **against the tooth-crown polygon masks provided by the public dataset**…"*

And add the same qualifier to the Conclusion's first statement of Dice results.

---

### Claim 4 — "binary mask and polygon annotations for a single class, caries"
**Location:** Section III-A, first paragraph

**Paper text:** "It contains 193 panoramic radiographs of 2000 × 942 pixels, each with **a binary mask and polygon annotations for a single class, caries**."

**Finding:** ⚠️ **Requires clarification.**  
The class name in the dataset is `龋齿分割` (caries segmentation) / `龋齿` (caries). However, describing the annotation as simply "a single class, caries" without explaining that this class covers entire tooth crowns will mislead readers into believing each mask isolates the dark spot of decay. This is the root source of interpretability confusion.

**Required correction:** Expand to:  
> *"…polygon annotations for a single class labeled 'caries' (龋齿) in the dataset. Each polygon outlines the full coronal region of a tooth identified as affected; the masks are not restricted to the localized lesion area within the crown."*

---

## 4. Claims That Are Correct and Need No Change

| Claim | Verdict |
|-------|---------|
| 2,107,665 trainable parameters | ✅ Verified by dry-run forward pass |
| 135/29/29 split (seed 42, stratified) | ✅ Confirmed |
| Zero hash overlap between splits | ✅ Confirmed |
| Dice 0.9229 (95% CI 0.9109–0.9311) | ✅ Correctly computed against provided masks |
| IoU 0.8580 | ✅ Correctly computed |
| Threshold 0.50 selected on validation set, not test set | ✅ Confirmed |
| Checkpoint epoch 35, val Dice 0.9296 | ✅ Consistent with training logs |
| Paper says "not a diagnostic tool" | ✅ Present in text |
| Limitations section acknowledges masks not checked against histology | ✅ Present |
| Ablations M2–M4 only specified, not trained | ✅ Honest |
| No external validation performed | ✅ Acknowledged |
| Architecture: residual blocks + additive attention gates | ✅ Verified |
| IoU/Dice ordering correct (Dice ≥ IoU per image) | ✅ Paper explicitly notes this re: Lian et al. |

---

## 5. Fabricated or Invented Claims

**None found.** The paper does not invent clinical results, histological comparisons, or dentist evaluations. All reported numbers are consistent with the computational pipeline.

---

## 6. Priority Corrections Before IEEE Submission

| Priority | Location | Correction |
|----------|----------|------------|
| **HIGH** | Abstract | Qualify Dice as "against tooth-crown polygon masks from dataset" |
| **HIGH** | Table II column header | Rename "Lesions" → "Tooth Polygons" + footnote |
| **HIGH** | Section III-A | Add one sentence explaining crown-level annotation semantics |
| **HIGH** | Conclusion | Qualify the reported Dice with annotation-type context |
| **MEDIUM** | Introduction | Ensure "pixel-level caries segmentation" is contextualized as per-tooth crown polygon matching |
| **LOW** | Table II caption | Add note that 4,009 = total tooth-crown polygons, not distinct lesion spots |

---

## 7. What the Paper Does Well

1. **Honest about limitations:** The paper openly states external validation is missing, checkpoint and threshold selection are on a 29-image validation set, ablations are only specified (not completed), and the masks have no histological reference.
2. **Leakage control:** MD5-verified split, seeded stratified partition, sequestered test set — all correct.
3. **Bootstrap confidence intervals:** Reported for all metrics — above average for the field.
4. **Per-image range reported:** Worst case (Dice 0.7879) is named and analyzed.
5. **IoU/Dice relationship** is correctly stated and used to critique Lian et al.
6. **"Not a diagnostic device"** is explicitly stated for the prototype.

---

## 8. Next Actions

1. **Add four clarifying sentences** at the locations specified in Section 6 above.
2. **Rename the column** in Table II from "Lesions" to "Tooth Polygons" and add a footnote.
3. **No metric values need to change** — the Dice of 0.9229 is a correctly computed number; only its description needs to be contextualized.
4. **After manual clinical re-annotation** of ≥10 verified caries lesion masks, retrain and evaluate; this would become a separate, stronger paper (or a major revision) with genuine lesion-level metrics.
5. The existing paper, with these four corrections applied, is publishable as a study of **tooth-crown region segmentation on a pediatric panoramic dataset** with an honest limitations section.
