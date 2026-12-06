"""
Annotation Parser for Dental Datasets.

Extracts clinician-annotated bounding boxes from the Pediatric Dental Disease Detection Dataset
and logs COCO pseudo-labels from the Children's Dental Caries Segmentation Dataset.
Validates file existence, coordinates, and image dimensions.
"""

import json
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
import cv2

# Standard Chinese to English clinical class translation mapping
CLASS_TRANSLATION = {
    "龋病": "dental_caries",
    "深窝沟": "deep_fissure",
    "根尖周炎": "periapical_periodontitis",
    "牙髓炎": "pulpitis",
    "牙齿发育异常": "abnormal_tooth_development",
    "其他": "other",
    "龋齿": "dental_caries_pseudo",
    "龋齿分割": "dental_caries_segmentation_pseudo"
}

def parse_pediatric_labelme(dataset_root: Path) -> List[Dict[str, Any]]:
    """
    Parse all LabelMe JSON files in the Pediatric dental disease detection dataset.
    Returns a list of structured image records with validated bounding box annotations.
    """
    records = []
    ped_dir = dataset_root / "Dental dataset" / "Pediatric dental disease detection dataset"
    if not ped_dir.exists():
        raise FileNotFoundError(f"Pediatric dataset not found at: {ped_dir}")

    for subfolder in ["Train", "Test"]:
        label_dir = ped_dir / subfolder / "label"
        images_dir = ped_dir / subfolder / "images"
        if not label_dir.exists():
            continue

        for json_path in sorted(label_dir.glob("*.json")):
            with open(json_path, "r", encoding="utf-8") as f:
                try:
                    data = json.load(f)
                except Exception as e:
                    print(f"[ERROR] Failed to load JSON: {json_path} - {e}")
                    continue

            stem = json_path.stem
            img_filename = f"{stem}.png"
            img_path = images_dir / img_filename
            
            # Check image existence
            img_exists = img_path.exists()
            img_h = data.get("imageHeight")
            img_w = data.get("imageWidth")

            if img_exists and (img_h is None or img_w is None):
                im = cv2.imread(str(img_path))
                if im is not None:
                    img_h, img_w = im.shape[:2]

            uid = f"ped_{subfolder}_{stem}"
            caries_bboxes = []
            non_caries_bboxes = []

            for shape in data.get("shapes", []):
                raw_label = shape.get("label", "").strip()
                eng_label = CLASS_TRANSLATION.get(raw_label, raw_label)
                shape_type = shape.get("shape_type", "rectangle")
                points = shape.get("points", [])

                if len(points) < 2:
                    continue  # Malformed bounding box

                p0, p1 = points[0], points[1]
                xmin = float(min(p0[0], p1[0]))
                xmax = float(max(p0[0], p1[0]))
                ymin = float(min(p0[1], p1[1]))
                ymax = float(max(p0[1], p1[1]))

                # Clamp to image dimensions if available
                if img_w is not None and img_h is not None:
                    xmin = max(0.0, min(xmin, float(img_w)))
                    xmax = max(0.0, min(xmax, float(img_w)))
                    ymin = max(0.0, min(ymin, float(img_h)))
                    ymax = max(0.0, min(ymax, float(img_h)))

                bw = xmax - xmin
                bh = ymax - ymin
                area = bw * bh

                box_record = {
                    "raw_label": raw_label,
                    "standard_label": eng_label,
                    "shape_type": shape_type,
                    "bbox": [xmin, ymin, bw, bh],
                    "xmin": xmin, "ymin": ymin, "xmax": xmax, "ymax": ymax,
                    "width": bw, "height": bh,
                    "area_px": area
                }

                if "龋" in raw_label:
                    caries_bboxes.append(box_record)
                else:
                    non_caries_bboxes.append(box_record)

            rel_img_path = str(img_path.relative_to(dataset_root)).replace("\\", "/") if img_exists else ""
            rel_lbl_path = str(json_path.relative_to(dataset_root)).replace("\\", "/")

            records.append({
                "unique_id": uid,
                "source_dataset": "Pediatric dental disease detection dataset",
                "cohort": subfolder,
                "filename": img_filename,
                "relative_image_path": rel_img_path,
                "relative_annotation_path": rel_lbl_path,
                "image_width": img_w,
                "image_height": img_h,
                "image_exists": img_exists,
                "has_caries": len(caries_bboxes) > 0,
                "caries_bbox_count": len(caries_bboxes),
                "non_caries_bbox_count": len(non_caries_bboxes),
                "caries_annotations": caries_bboxes,
                "non_caries_annotations": non_caries_bboxes
            })

    return records


def parse_children_dataset_metadata(dataset_root: Path) -> List[Dict[str, Any]]:
    """
    Parse metadata and pseudo-mask records from the Children's Dental Caries Segmentation Dataset.
    Labels them clearly as pseudo-labels.
    """
    records = []
    child_dir = dataset_root / "Dental dataset" / "Children's dental caries segmentation dataset"
    if not child_dir.exists():
        return records

    for subfolder in ["Train", "Test", "Supplemental content-93"]:
        img_dir = child_dir / subfolder / "images"
        mask_dir = child_dir / subfolder / "mask"
        if not img_dir.exists():
            continue

        for img_p in sorted(img_dir.glob("*.*")):
            if img_p.suffix.lower() not in [".png", ".jpg", ".jpeg"]:
                continue
            stem = img_p.stem
            mask_p = mask_dir / f"{stem}_pseudo.png"
            uid = f"child_{subfolder.replace(' ', '_')}_{stem}"
            
            records.append({
                "unique_id": uid,
                "source_dataset": "Children's dental caries segmentation dataset",
                "cohort": subfolder,
                "filename": img_p.name,
                "relative_image_path": str(img_p.relative_to(dataset_root)).replace("\\", "/"),
                "relative_pseudo_mask_path": str(mask_p.relative_to(dataset_root)).replace("\\", "/") if mask_p.exists() else "",
                "pseudo_mask_exists": mask_p.exists(),
                "annotation_type": "automated_coronal_pseudo_label"
            })

    return records
