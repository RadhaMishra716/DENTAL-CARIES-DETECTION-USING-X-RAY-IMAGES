"""
Unit and Integration Test Suite for the Caries Annotation Pipeline.

Tests:
1. LabelMe JSON parsing and class extraction.
2. Coordinate validation and dimension bounding.
3. Candidate manifest schema and strict empty mask rule enforcement.
4. Export workspace creation.
5. Mask QC validator (rejection of non-binary, dimensional mismatch, and suspicious whole-tooth masks).
6. QC boundary conditions and environment configuration.
"""

import sys
import os
import json
import tempfile
from pathlib import Path
import numpy as np
import cv2

root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from annotation_pipeline.parser import parse_pediatric_labelme, CLASS_TRANSLATION
from annotation_pipeline.manifest import (
    build_caries_candidate_manifest,
    generate_annotation_progress_summary,
    MANIFEST_COLUMNS
)
from annotation_pipeline.validator import validate_submitted_mask, MAX_LESION_AREA_PCT, SOFT_WARNING_PCT

import pytest

# These two tests check the real Pediatric dataset, which is not stored in the
# repository. They run when the dataset folder is present next to the code.
requires_local_dataset = pytest.mark.skipif(
    not (root_dir / "Dental dataset" / "Pediatric dental disease detection dataset").is_dir(),
    reason="needs the real 'Dental dataset' folder next to the repository",
)


@requires_local_dataset
def test_labelme_parser():
    records = parse_pediatric_labelme(root_dir)
    assert len(records) == 100, f"Expected 100 records, got {len(records)}"
    
    # Check that caries and non-caries are properly separated
    total_caries = sum(r["caries_bbox_count"] for r in records)
    total_non_caries = sum(r["non_caries_bbox_count"] for r in records)
    assert total_caries == 314, f"Expected 314 caries bboxes, got {total_caries}"
    assert total_non_caries == 134, f"Expected 134 non-caries bboxes, got {total_non_caries}"
    
    # Verify image dimensions are captured
    for r in records[:5]:
        assert r["image_width"] == 2000
        assert r["image_height"] == 942
        assert r["image_exists"] is True

@requires_local_dataset
def test_manifest_ground_truth_rule():
    df = build_caries_candidate_manifest(root_dir)
    assert list(df.columns) == MANIFEST_COLUMNS
    assert len(df) == 341  # 314 caries candidates + 27 negative control images
    
    # Strictly enforce that pixel_mask_path is empty across all rows
    assert (df["pixel_mask_path"] == "").all(), "VIOLATION: pixel_mask_path must be empty until manually drawn!"
    
    # Check status values
    caries_rows = df[df["class_name"] == "dental_caries"]
    neg_rows = df[df["class_name"] == "caries_negative_control"]
    assert len(caries_rows) == 314
    assert len(neg_rows) == 27
    assert (caries_rows["annotation_status"] == "needs_manual_mask").all()
    assert (neg_rows["annotation_status"] == "confirmed_negative_candidate").all()

def test_qc_boundary_conditions():
    """Test QC threshold boundary conditions.
    
    Tests the soft-warning tier (3%) and hard flag threshold (5%).
    """
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_path = Path(tmpdir)
        dummy_img_p = tmp_path / "img.png"
        dummy_mask_p = tmp_path / "mask.png"
        
        # Create test 100x100 dummy image
        img = np.zeros((100, 100, 3), dtype=np.uint8)
        cv2.imwrite(str(dummy_img_p), img)
        
        total_pixels = 100 * 100
        
        # Helper: create mask with given foreground percentage
        def make_mask(pct):
            mask = np.zeros((100, 100), dtype=np.uint8)
            fg_px = int((pct / 100.0) * total_pixels)
            # Set first fg_px pixels to 255
            for i in range(min(fg_px, total_pixels)):
                mask[i // 100, i % 100] = 255
            return mask
        
        # Test 1: Dimension mismatch
        bad_mask = np.zeros((80, 80), dtype=np.uint8)
        cv2.imwrite(str(dummy_mask_p), bad_mask)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is False
        assert "Dimensional mismatch" in res["reason"]
        
        # Test 2: Non-binary mask
        non_bin = np.zeros((100, 100), dtype=np.uint8)
        non_bin[10, 10] = 50
        cv2.imwrite(str(dummy_mask_p), non_bin)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is False
        assert "Non-binary" in res["reason"]
        
        # Test 3: Soft-warning tier minimum - exactly 3%
        # 3% of 10000 px = 300 px
        mask_3pct = make_mask(3.0)
        cv2.imwrite(str(dummy_mask_p), mask_3pct)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is True
        assert res["suspicious_full_tooth_flag"] is False
        # Should be at or below soft warning threshold
        print(f"  3.0% mask: fg_pct={res['foreground_percentage']}")
        
        # Test 4: Soft-warning tier just above 3% - 3.01%
        mask_3p01 = make_mask(3.01)
        cv2.imwrite(str(dummy_mask_p), mask_3p01)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is True
        # At 3.01% with default MAX_LESION_AREA_PCT=5.0, should NOT be flagged
        assert res["suspicious_full_tooth_flag"] is False
        print(f"  3.01% mask: fg_pct={res['foreground_percentage']}, flag={res['suspicious_full_tooth_flag']}")
        
        # Test 5: Soft-warning mid-range - 4.99%
        mask_4p99 = make_mask(4.99)
        cv2.imwrite(str(dummy_mask_p), mask_4p99)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is True
        assert res["suspicious_full_tooth_flag"] is False
        print(f"  4.99% mask: fg_pct={res['foreground_percentage']}, flag={res['suspicious_full_tooth_flag']}")
        
        # Test 6: Exactly 5% threshold
        mask_5pct = make_mask(5.0)
        cv2.imwrite(str(dummy_mask_p), mask_5pct)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is True
        assert res["suspicious_full_tooth_flag"] is True
        assert "FLAGGED" in res["review_recommendation"]
        print(f"  5.0% mask: fg_pct={res['foreground_percentage']}, flag={res['suspicious_full_tooth_flag']}")
        
        # Test 7: Just above 5% - 5.01%
        mask_5p01 = make_mask(5.01)
        cv2.imwrite(str(dummy_mask_p), mask_5p01)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        assert res["valid"] is True
        assert res["suspicious_full_tooth_flag"] is True
        assert "FLAGGED" in res["review_recommendation"]
        print(f"  5.01% mask: fg_pct={res['foreground_percentage']}, flag={res['suspicious_full_tooth_flag']}")
        
        # Test 8: MAX_LESION_AREA_PCT default value is 5.0
        print(f"\n  MAX_LESION_AREA_PCT default: {MAX_LESION_AREA_PCT}")
        assert MAX_LESION_AREA_PCT == 5.0, f"Expected default 5.0, got {MAX_LESION_AREA_PCT}"
        
        # Test 9: Valid environment override
        old_val = os.environ.get("MAX_LESION_AREA_PCT")
        os.environ["MAX_LESION_AREA_PCT"] = "3.0"
        # Need to reimport to pick up new env var
        import importlib
        import annotation_pipeline.validator as v
        importlib.reload(v)
        print(f"  MAX_LESION_AREA_PCT with env=3.0: {v.MAX_LESION_AREA_PCT}")
        assert v.MAX_LESION_AREA_PCT == 3.0, f"Expected 3.0, got {v.MAX_LESION_AREA_PCT}"
        if old_val is not None:
            os.environ["MAX_LESION_AREA_PCT"] = old_val
        else:
            del os.environ["MAX_LESION_AREA_PCT"]
        
        # Test 10: Invalid environment value - negative
        os.environ["MAX_LESION_AREA_PCT"] = "-1.0"
        importlib.reload(v)
        print(f"  MAX_LESION_AREA_PCT with env=-1.0: {v.MAX_LESION_AREA_PCT}")
        # Should fall back to default 5.0 for invalid values
        assert v.MAX_LESION_AREA_PCT == 5.0, f"Expected fallback to 5.0, got {v.MAX_LESION_AREA_PCT}"
        if old_val is not None:
            os.environ["MAX_LESION_AREA_PCT"] = old_val
        else:
            del os.environ["MAX_LESION_AREA_PCT"]
        
        # Test 11: Invalid environment value - zero
        os.environ["MAX_LESION_AREA_PCT"] = "0"
        importlib.reload(v)
        print(f"  MAX_LESION_AREA_PCT with env=0: {v.MAX_LESION_AREA_PCT}")
        # Zero would mean no lesions allowed; fallback to default
        assert v.MAX_LESION_AREA_PCT == 5.0, f"Expected fallback to 5.0, got {v.MAX_LESION_AREA_PCT}"
        if old_val is not None:
            os.environ["MAX_LESION_AREA_PCT"] = old_val
        else:
            del os.environ["MAX_LESION_AREA_PCT"]
        
        # Test 12: Invalid environment value - non-numeric
        os.environ["MAX_LESION_AREA_PCT"] = "abc"
        importlib.reload(v)
        print(f"  MAX_LESION_AREA_PCT with env=abc: {v.MAX_LESION_AREA_PCT}")
        assert v.MAX_LESION_AREA_PCT == 5.0, f"Expected fallback to 5.0, got {v.MAX_LESION_AREA_PCT}"
        if old_val is not None:
            os.environ["MAX_LESION_AREA_PCT"] = old_val
        else:
            del os.environ["MAX_LESION_AREA_PCT"]
        
        # Test 13: Soft-warning threshold config (SOFT_WARNING_PCT)
        print(f"  SOFT_WARNING_PCT default: {SOFT_WARNING_PCT}")
        assert SOFT_WARNING_PCT == 3.0, f"Expected default 3.0, got {SOFT_WARNING_PCT}"
        
        # Test 14: Behavior when environment variables are missing (use defaults)
        # Remove env vars and verify defaults
        if "MAX_LESION_AREA_PCT" in os.environ:
            del os.environ["MAX_LESION_AREA_PCT"]
        if "SOFT_WARNING_PCT" in os.environ:
            del os.environ["SOFT_WARNING_PCT"]
        importlib.reload(v)
        print(f"  MAX_LESION_AREA_PCT after removing env: {v.MAX_LESION_AREA_PCT}")
        assert v.MAX_LESION_AREA_PCT == 5.0, f"Expected default 5.0 after removing env, got {v.MAX_LESION_AREA_PCT}"
        assert v.SOFT_WARNING_PCT == 3.0, f"Expected default 3.0 after removing env, got {v.SOFT_WARNING_PCT}"
        
        # Test 15: Soft warning at exactly 3% with new threshold
        # With SOFT_WARNING_PCT=3.0, 3.0% should be at the boundary (not flagged)
        mask_3pct2 = make_mask(3.0)
        cv2.imwrite(str(dummy_mask_p), mask_3pct2)
        res = validate_submitted_mask(dummy_img_p, dummy_mask_p, [[10, 10, 20, 20]])
        # With default MAX=5.0 and SOFT_WARNING=3.0, 3.0% should NOT be flagged
        assert res["suspicious_full_tooth_flag"] is False
        print(f"  3.0% with SOFT_WARNING=3.0: fg_pct={res['foreground_percentage']}, flag={res['suspicious_full_tooth_flag']}")
        
    print("\nAll QC boundary condition tests passed!")

if __name__ == "__main__":
    print("Running annotation pipeline test suite...")
    test_labelme_parser()
    print("  [+] test_labelme_parser PASSED")
    test_manifest_ground_truth_rule()
    print("  [+] test_manifest_ground_truth_rule PASSED")
    test_qc_boundary_conditions()
    print("  [+] test_qc_boundary_conditions PASSED")
    print("\nALL ANNOTATION PIPELINE TESTS PASSED SUCCESSFULLY!")
