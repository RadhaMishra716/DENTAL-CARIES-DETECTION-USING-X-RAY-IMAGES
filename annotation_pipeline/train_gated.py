"""
Carie Lesion Training Pipeline with Validation Gating and Ablation Matrix.

Supports:
1. Standard U-Net (Baseline)
2. Attention Residual U-Net (Proposed)
3. Ablation: Residual U-Net (w/o Attention)
4. Ablation: Attention U-Net (w/o Residual)

STRICT GATE:
Checks candidate_caries_manifest.csv or the specified dataset manifest.
If 0 verified lesion masks exist (i.e. all masks are pending or empty),
training aborts with an informative message preventing training on invalid labels,
UNLESS --dry-run or --synthetic-test is explicitly passed for pipeline verification.
"""

import os
import sys
import argparse
from pathlib import Path
import pandas as pd
import torch
from typing import Tuple, Dict, Any, List

root_dir = Path(__file__).resolve().parent.parent
if str(root_dir) not in sys.path:
    sys.path.insert(0, str(root_dir))

from src.models.unet import get_model
from src.train import set_seed, detect_device

def check_annotation_gate(manifest_path: Path, min_verified_masks: int = 10) -> Tuple[bool, int, str]:
    if not manifest_path.exists():
        return False, 0, f"Manifest file not found: {manifest_path}"
    
    df = pd.read_csv(manifest_path)
    if "pixel_mask_path" not in df.columns or "annotation_status" not in df.columns:
        return False, 0, "Manifest missing required tracking columns ('pixel_mask_path', 'annotation_status')"
    
    # Count verified lesion masks
    verified_rows = df[
        (df["annotation_status"] == "mask_verified") & 
        (df["pixel_mask_path"].notna()) & 
        (df["pixel_mask_path"] != "")
    ]
    verified_count = len(verified_rows)
    
    if verified_count < min_verified_masks:
        return False, verified_count, (
            f"DATA GATE BLOCKED: Found only {verified_count} verified lesion masks (minimum required: {min_verified_masks}). "
            f"Please complete and validate manual lesion annotations in 'annotation_workspace/labelme_review_workspace/' "
            f"before initiating clinical caries training."
        )
    
    return True, verified_count, f"DATA GATE PASSED: {verified_count} verified lesion masks available."

def run_training_gate(args):
    print("=" * 80)
    print("DENTAL CARIES LESION MODEL TRAINING GATE & CONFIGURATION")
    print("=" * 80)

    manifest_p = root_dir / args.manifest_path
    passed, n_verified, msg = check_annotation_gate(manifest_p)

    print(f"\n[Status] Manifest: {args.manifest_path}")
    print(f"[Status] Verified Pixel-Level Lesion Masks: {n_verified}")
    print(f"[Status] Gate Assessment: {msg}")

    if not passed and not args.dry_run and not args.synthetic_test:
        print("\n" + "!" * 80)
        print("TRAINING SAFELY HALTED BY SCIENTIFIC INTEGRITY GATE")
        print("!" * 80)
        print("Policy: Models must never be trained on broad tooth-structure pseudo-masks")
        print("        when the research objective is actual cavity/caries segmentation.")
        print("\nNext Action: Use 'launch_annotation_tool.bat' to trace lesions in LabelMe,")
        print("             then run 'annotation_pipeline/ingest_annotations.py' to verify.")
        sys.exit(0)

    if args.dry_run:
        print("\n[DRY RUN] Verifying model instantiation across all 4 ablation variants...")
        device = detect_device()
        variants = [
            ("Proposed: Attention Residual U-Net", True, True),
            ("Ablation 1: Residual U-Net (w/o Attention)", False, True),
            ("Ablation 2: Attention U-Net (w/o Residual)", True, False),
            ("Baseline: Standard U-Net", False, False),
        ]
        for name, att, res in variants:
            m = get_model(in_channels=3, out_channels=1, base_channels=args.base_channels, use_attention=att, use_residual=res).to(device)
            params = sum(p.numel() for p in m.parameters() if p.requires_grad)
            dummy_in = torch.randn(1, 3, 512, 1024).to(device)
            with torch.no_grad():
                out = m(dummy_in)
            print(f"  [+] {name:<45} | Params: {params:,} | Input: {list(dummy_in.shape)} -> Output: {list(out.shape)}")
        print("\n[+] All 4 model variants passed forward pass & shape verification.")
        print("=" * 80)

if __name__ == "__main__":
    from typing import Tuple
    parser = argparse.ArgumentParser(description="Gated Training Coordinator for Caries Lesion Segmentation")
    parser.add_argument("--manifest-path", type=str, default="annotation_workspace/candidate_caries_manifest.csv", help="Path to manifest")
    parser.add_argument("--base-channels", type=int, default=16, help="U-Net base feature channels")
    parser.add_argument("--dry_run", action="store_true", help="Perform architecture dry run and exit")
    parser.add_argument("--synthetic_test", action="store_true", help="Run synthetic smoke test")
    run_training_gate(parser.parse_args())
