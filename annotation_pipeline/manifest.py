"""
Annotation Manifest Generator.

Constructs a standardized CSV manifest of candidate images and bounding boxes
for dental clinicians to trace localized caries lesions.
Enforces the ground-truth rule: pixel_mask_path remains empty and
annotation_status remains 'needs_manual_mask' until manually annotated and verified.
"""

import csv
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
import pandas as pd

from annotation_pipeline.parser import parse_pediatric_labelme

MANIFEST_COLUMNS = [
    "image_id",
    "image_path",
    "source_dataset",
    "source_annotation",
    "class_name",
    "bbox_coordinates",
    "pixel_mask_path",
    "annotation_status",
    "reviewer_status",
    "notes"
]

def build_caries_candidate_manifest(
    workspace_root: Path,
    output_csv_path: Optional[Path] = None
) -> pd.DataFrame:
    """
    Builds the formal CSV manifest of all clinician-annotated dental radiographs.
    Each caries bounding box generates a candidate row requiring manual lesion contouring.
    Images with no caries (or other non-caries disease only) are preserved with status 'negative_candidate'.
    """
    records = parse_pediatric_labelme(workspace_root)
    manifest_rows = []

    for r in records:
        uid = r["unique_id"]
        rel_img = r["relative_image_path"]
        rel_ann = r["relative_annotation_path"]
        src_ds = r["source_dataset"]
        
        caries_anns = r["caries_annotations"]
        non_caries_anns = r["non_caries_annotations"]

        if caries_anns:
            # Create a row for each verified caries bounding box candidate
            for idx, ann in enumerate(caries_anns):
                row_id = f"{uid}_caries_{idx+1:02d}"
                bbox_str = json.dumps([round(x, 1) for x in ann["bbox"]])
                notes = f"Bounding box candidate {idx+1}/{len(caries_anns)} from {ann['raw_label']}. Requires tracing visible cavitation boundary."
                manifest_rows.append({
                    "image_id": row_id,
                    "image_path": rel_img,
                    "source_dataset": src_ds,
                    "source_annotation": rel_ann,
                    "class_name": "dental_caries",
                    "bbox_coordinates": bbox_str,
                    "pixel_mask_path": "",  # STRICT RULE: Empty until drawn by clinician
                    "annotation_status": "needs_manual_mask",
                    "reviewer_status": "pending_dental_specialist",
                    "notes": notes
                })
        else:
            # Preserved as verified negative control (or other pathology)
            other_classes = list(set(a["standard_label"] for a in non_caries_anns))
            notes = f"Negative for caries. Other diagnosed findings: {', '.join(other_classes) if other_classes else 'None'}"
            manifest_rows.append({
                "image_id": f"{uid}_negative",
                "image_path": rel_img,
                "source_dataset": src_ds,
                "source_annotation": rel_ann,
                "class_name": "caries_negative_control",
                "bbox_coordinates": "[]",
                "pixel_mask_path": "",
                "annotation_status": "confirmed_negative_candidate",
                "reviewer_status": "verified_non_caries",
                "notes": notes
            })

    df = pd.DataFrame(manifest_rows, columns=MANIFEST_COLUMNS)
    
    if output_csv_path is not None:
        output_csv_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(output_csv_path, index=False, encoding="utf-8")
        print(f"[+] Saved annotation manifest to: {output_csv_path} ({len(df)} candidate entries)")

    return df


def generate_annotation_progress_summary(manifest_df: pd.DataFrame) -> Dict[str, Any]:
    """
    Summarize current status of the annotation manifest.
    """
    total = len(manifest_df)
    caries_candidates = (manifest_df["class_name"] == "dental_caries").sum()
    negatives = (manifest_df["class_name"] == "caries_negative_control").sum()
    needs_mask = (manifest_df["annotation_status"] == "needs_manual_mask").sum()
    completed = (manifest_df["annotation_status"] == "mask_verified").sum()
    empty_mask_paths = (manifest_df["pixel_mask_path"] == "").sum()

    summary = {
        "total_records": int(total),
        "caries_lesion_candidates_requiring_tracing": int(caries_candidates),
        "negative_control_images": int(negatives),
        "pending_manual_mask": int(needs_mask),
        "completed_verified_masks": int(completed),
        "empty_mask_paths": int(empty_mask_paths),
        "percent_annotated": round((completed / max(1, caries_candidates)) * 100.0, 2)
    }
    return summary
