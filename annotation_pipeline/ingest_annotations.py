"""
Automated Review Ingestion, Polygon-to-Mask Rasterization, and QC Verification.

Scans the review workspace for completed `caries_lesion_polygon` shapes in LabelMe JSON files,
converts verified polygons to binary pixel masks at original dimensions,
runs quality control checks, generates diagnostic previews, and updates the manifest.
"""

import json
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import cv2
import numpy as np
import pandas as pd

# Workspace root
root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from annotation_pipeline.validator import validate_submitted_mask, generate_qc_preview

def ingest_completed_annotations(
    workspace_root: Path = root_dir,
    verified_mask_dir: Optional[Path] = None,
    manifest_csv: Optional[Path] = None,
    qc_preview_dir: Optional[Path] = None
) -> Dict[str, Any]:
    """
    Scans annotation_workspace/labelme_review_workspace/annotations_to_edit/
    Finds shapes labeled 'caries_lesion_polygon' (or 'caries_lesion'),
    rasterizes them to full-resolution binary masks, runs QC, and updates manifest.
    """
    review_dir = workspace_root / "annotation_workspace" / "labelme_review_workspace" / "annotations_to_edit"
    images_dir = workspace_root / "annotation_workspace" / "labelme_review_workspace" / "images"
    
    if verified_mask_dir is None:
        verified_mask_dir = workspace_root / "annotation_workspace" / "verified_masks"
    if manifest_csv is None:
        manifest_csv = workspace_root / "annotation_workspace" / "candidate_caries_manifest.csv"
    if qc_preview_dir is None:
        qc_preview_dir = workspace_root / "annotation_workspace" / "qc_previews"

    verified_mask_dir.mkdir(parents=True, exist_ok=True)
    qc_preview_dir.mkdir(parents=True, exist_ok=True)

    if not manifest_csv.exists():
        raise FileNotFoundError(f"Manifest not found: {manifest_csv}")

    # Read as strings to avoid pandas NaN/float coercion corrupting path/status updates.
    df = pd.read_csv(manifest_csv, dtype=str, keep_default_na=False)

    stats = {
        "total_manifest_entries": len(df),
        "total_review_files_scanned": 0,
        "files_with_completed_polygons": 0,
        "polygons_found": 0,
        "masks_generated": 0,
        "masks_passed_qc": 0,
        "masks_flagged": 0,
        "pending_annotation": 0,
        "unresolved_candidates": []
    }

    if not review_dir.exists():
        return stats

    json_files = sorted(review_dir.glob("*.json"))
    stats["total_review_files_scanned"] = len(json_files)

    for json_p in json_files:
        uid = json_p.stem
        img_p = images_dir / f"{uid}.png"
        if not img_p.exists():
            continue

        with open(json_p, "r", encoding="utf-8") as f:
            try:
                data = json.load(f)
            except Exception:
                continue

        # Look for clinical lesion polygons
        shapes = data.get("shapes", [])
        lesion_polygons = [
            s for s in shapes 
            if s.get("shape_type") == "polygon" and ("lesion" in s.get("label", "").lower() or "caries" in s.get("label", "").lower())
        ]
        candidate_boxes = [
            s for s in shapes 
            if s.get("shape_type") == "rectangle"
        ]

        if not lesion_polygons:
            stats["pending_annotation"] += 1
            stats["unresolved_candidates"].append(uid)
            continue

        stats["files_with_completed_polygons"] += 1
        stats["polygons_found"] += len(lesion_polygons)

        # Rasterize polygons to binary mask
        H = data.get("imageHeight")
        W = data.get("imageWidth")
        if H is None or W is None:
            im = cv2.imread(str(img_p))
            H, W = im.shape[:2]

        mask = np.zeros((H, W), dtype=np.uint8)
        for poly in lesion_polygons:
            pts = np.array(poly.get("points"), dtype=np.float32).reshape(-1, 2).astype(np.int32)
            if len(pts) >= 3:
                cv2.fillPoly(mask, [pts], color=1)

        mask_out_p = verified_mask_dir / f"{uid}_verified_mask.png"
        cv2.imwrite(str(mask_out_p), (mask * 255).astype(np.uint8))
        stats["masks_generated"] += 1

        # Format candidate boxes for validator
        cand_bboxes_list = []
        for cb in candidate_boxes:
            pts = cb.get("points", [])
            if len(pts) >= 2:
                xmin = min(pts[0][0], pts[1][0])
                ymin = min(pts[0][1], pts[1][1])
                bw = abs(pts[1][0] - pts[0][0])
                bh = abs(pts[1][1] - pts[0][1])
                cand_bboxes_list.append([xmin, ymin, bw, bh])

        # Run automated QC validation
        qc_res = validate_submitted_mask(img_p, mask_out_p, cand_bboxes_list)
        preview_out_p = qc_preview_dir / f"{uid}_qc_preview.png"
        generate_qc_preview(img_p, mask_out_p, preview_out_p, cand_bboxes_list)

        rel_mask_path = str(mask_out_p.relative_to(workspace_root)).replace("\\", "/")

        # Update manifest matching rows
        matching_mask = df["image_id"].str.startswith(uid)
        if matching_mask.any():
            if qc_res["valid"] and not qc_res["suspicious_full_tooth_flag"]:
                df.loc[matching_mask, "pixel_mask_path"] = rel_mask_path
                df.loc[matching_mask, "annotation_status"] = "mask_verified"
                df.loc[matching_mask, "reviewer_status"] = "qc_passed_pending_final_signoff"
                stats["masks_passed_qc"] += 1
            else:
                df.loc[matching_mask, "pixel_mask_path"] = rel_mask_path
                df.loc[matching_mask, "annotation_status"] = "flagged_for_expert_review"
                df.loc[matching_mask, "reviewer_status"] = qc_res.get("review_recommendation", "flagged")
                stats["masks_flagged"] += 1

    # Save updated manifest
    df.to_csv(manifest_csv, index=False, encoding="utf-8")
    return stats

if __name__ == "__main__":
    print("Running annotation ingestion and QC check...")
    results = ingest_completed_annotations()
    print("Ingestion results:")
    for k, v in results.items():
        if k != "unresolved_candidates":
            print(f"  {k}: {v}")
    print(f"  Unresolved radiographs awaiting clinician tracing: {len(results['unresolved_candidates'])}")
