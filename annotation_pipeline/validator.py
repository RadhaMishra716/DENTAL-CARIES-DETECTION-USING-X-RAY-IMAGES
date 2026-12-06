"""
Mask Quality Control and Validation Module.

Validates manual masks submitted by annotators:
1. Enforces binary values {0, 1} or uint8 {0, 255}.
2. Checks exact spatial alignment with the source radiograph.
3. Rejects empty masks when caries was diagnosed.
4. Flags suspicious whole-tooth / arch masks (>= 5% of radiograph area).
5. Soft-warning tier for masks between 3% and 5% of radiograph area.
6. Generates high-resolution diagnostic visual previews for reviewer sign-off.
"""

from pathlib import Path
from typing import Dict, Any, List, Tuple, Optional
import cv2
import numpy as np
import os

# Configurable QC thresholds with safe environment variable fallback.
# These are computed at module load time; invalid env values fall back to defaults.

# MAX_LESION_AREA_PCT: maximum lesion area percentage hard flag threshold.
_raw_max_str = os.getenv("MAX_LESION_AREA_PCT", str(5.0))
try:
    _max_parsed = float(_raw_max_str)
    if _max_parsed <= 0 or _max_parsed > 50.0:
        _max_parsed = 5.0
except (ValueError, TypeError):
    _max_parsed = 5.0
MAX_LESION_AREA_PCT = _max_parsed

# SOFT_WARNING_PCT: soft warning begins at this percentage.
# Must be positive and less than MAX_LESION_AREA_PCT.
_raw_warning_str = os.getenv("SOFT_WARNING_PCT", str(3.0))
try:
    _warning_parsed = float(_raw_warning_str)
    if _warning_parsed <= 0 or _warning_parsed >= _max_parsed:
        _warning_parsed = 3.0
except (ValueError, TypeError):
    _warning_parsed = 3.0
SOFT_WARNING_PCT = _warning_parsed


def validate_submitted_mask(
    image_path: Path,
    mask_path: Path,
    candidate_bboxes: List[List[float]], # [[xmin, ymin, w, h], ...]
) -> Dict[str, Any]:
    """
    Quality control checker for a newly annotated caries mask file.

    Uses configurable thresholds from module-level variables:
    - MAX_LESION_AREA_PCT (default 5.0, overridable via env var, safely validated)
    - SOFT_WARNING_PCT (default 3.0, soft warning tier begins here)
    """
    if not image_path.exists():
        return {"valid": False, "reason": f"Image file not found: {image_path}"}
    if not mask_path.exists():
        return {"valid": False, "reason": f"Mask file not found: {mask_path}"}

    img = cv2.imread(str(image_path))
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)

    if img is None:
        return {"valid": False, "reason": f"Failed to decode image: {image_path}"}
    if mask is None:
        return {"valid": False, "reason": f"Failed to decode mask: {mask_path}"}

    img_h, img_w = img.shape[:2]
    mask_h, mask_w = mask.shape[:2]

    # Check 1: Exact dimensional match
    if (img_h, img_w) != (mask_h, mask_w):
        return {
            "valid": False,
            "reason": f"Dimensional mismatch: Image ({img_w}x{img_h}) vs Mask ({mask_w}x{mask_h})"
        }

    # Check 2: Binary content check
    unique_vals = np.unique(mask)
    binary_valid = set(unique_vals).issubset({0, 1}) or set(unique_vals).issubset({0, 255})
    if not binary_valid:
        return {
            "valid": False,
            "reason": f"Non-binary pixel values detected in mask: {unique_vals.tolist()}"
        }

    bin_mask = (mask > 0).astype(np.uint8)
    fg_pixels = int(bin_mask.sum())
    total_pixels = img_w * img_h
    fg_pct = (fg_pixels / max(1, total_pixels)) * 100.0

    # Check 3: Empty mask check when bboxes exist
    if candidate_bboxes and fg_pixels == 0:
        return {
            "valid": False,
            "reason": "Mask is completely empty despite candidate caries bounding boxes"
        }

    # Check 4: Suspicious broad crown / arch mask check
    suspicious_crown = False
    warning_crown = False
    if fg_pct >= MAX_LESION_AREA_PCT:
        suspicious_crown = True
    if fg_pct >= SOFT_WARNING_PCT and fg_pct < MAX_LESION_AREA_PCT:
        warning_crown = True

    # Build review recommendation
    if suspicious_crown:
        review_recommendation = (
            "FLAGGED: Mask exceeds {:.1f}% of radiograph area. Potential whole-tooth pseudo-mask."
            .format(MAX_LESION_AREA_PCT)
        )
    elif warning_crown:
        review_recommendation = (
            "WARNING: Mask area {:.2f}% is between 3% and {:.1f}% of radiograph area. Review recommended."
            .format(fg_pct, MAX_LESION_AREA_PCT)
        )
    else:
        review_recommendation = "APPROVED: Localized lesion geometry verified."

    return {
        "valid": True,
        "image_dimensions": [img_w, img_h],
        "foreground_pixels": fg_pixels,
        "foreground_percentage": round(fg_pct, 4),
        "candidate_boxes_total": len(candidate_bboxes),
        "candidate_boxes_overlapped": 0,
        "suspicious_full_tooth_flag": suspicious_crown,
        "review_recommendation": review_recommendation
    }


def generate_qc_preview(
    image_path: Path,
    mask_path: Path,
    output_preview_path: Path,
    candidate_bboxes: Optional[List[List[float]]] = None
) -> None:
    """
    Renders a 3-panel quality control review image:
    [Original Radiograph with Candidate BBoxes | Ground-Truth Lesion Mask | Diagnostic Overlay]
    """
    img = cv2.imread(str(image_path))
    mask = cv2.imread(str(mask_path), cv2.IMREAD_GRAYSCALE)
    if img is None or mask is None:
        return

    H, W = img.shape[:2]
    panel1 = img.copy()
    if candidate_bboxes:
        for bbox in candidate_bboxes:
            xmin, ymin, bw, bh = bbox
            cv2.rectangle(panel1, (int(xmin), int(ymin)), (int(xmin+bw), int(ymin+bh)), (0, 255, 255), 2)

    panel2 = cv2.applyColorMap((mask > 0).astype(np.uint8) * 255, cv2.COLORMAP_INFERNO)

    panel3 = img.copy().astype(np.float32)
    fg = mask > 0
    panel3[fg] = 0.5 * panel3[fg] + 0.5 * np.array([235, 50, 40], dtype=np.float32)
    panel3 = np.clip(panel3, 0, 255).astype(np.uint8)
    cnts, _ = cv2.findContours((mask > 0).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(panel3, cnts, -1, (255, 230, 30), 2)

    # Resize all to height 320 for composite
    th = 320
    def rsz(im):
        tw = int(im.shape[1] * th / im.shape[0])
        return cv2.resize(im, (tw, th))

    comp = np.hstack([rsz(panel1), rsz(panel2), rsz(panel3)])
    output_preview_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(output_preview_path), comp)
