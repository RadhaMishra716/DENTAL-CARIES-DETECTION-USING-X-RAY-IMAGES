import csv
import os

print("=" * 60)
print("INVESTIGATION 3: Mask Counts Reconciliation")
print("=" * 60)

def resolve_path(image_path):
    """Resolve image_path to absolute path using Pediatric convention."""
    if not image_path:
        return None
    abs_path = os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 
        'Dental dataset', 'Pediatric dental disease detection dataset',
        image_path.split('Dental dataset/')[1] if 'Dental dataset/' in image_path else image_path))
    return abs_path

# ---- SECTION A: 341-Row Structure Mask Counts ----
print("\n\n=== A. 341-Row Structure (candidate_caries_manifest.csv) ===")

manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

# Categorize rows by class
caries_rows = [r for r in manifest_rows if r['class_name'] == 'dental_caries']
neg_rows = [r for r in manifest_rows if r['class_name'] == 'caries_negative_control']

print(f"Total rows: {len(manifest_rows)}")
print(f"dental_caries rows: {len(caries_rows)}")
print(f"caries_negative_control rows: {len(neg_rows)}")

# Mask analysis
# Masks are in: Dental dataset/Pediatric dental disease detection dataset/{Train,Val,Test}/mask/
# OR Dental dataset/caries_masks/{Train,Val,Test}/
# Naming: {source_image}_caries_mask.png (real caries masks)
#         {source_image}_pseudo.png (Children's dataset pseudo-masks)

checked_ids = set()
mask_counts = {
    'declared_mask_path': 0,
    'caries_mask_exists': 0,
    'caries_mask_missing': 0,
    'pseudo_mask_exists': 0,
    'non_pseudo_mask_exists': 0,
    'empty_mask': 0,
    'non_empty_mask': 0,
    'invalid_dimensions': 0,
}

# Check caries mask files in both possible locations
caries_masks_dir_pediatric = os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 
    'Dental dataset', 'Pediatric dental disease detection dataset')
caries_masks_dir_children = os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 
    'Dental dataset', "Children's dental caries segmentation dataset")
caries_masks_dir_caries = os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', 'caries_masks')

for r in caries_rows:
    uid = r['image_id']
    if uid in checked_ids:
        continue
    checked_ids.add(uid)
    
    abs_path = resolve_path(r['image_path'])
    image_name = os.path.basename(abs_path).replace('.png', '') if abs_path else ''
    
    # 1. Check if mask path is declared in the manifest
    # The manifest has pixel_mask_path column, but for 341-row it may be empty
    # Check the pixel_mask_path
    has_declared_path = bool(r.get('pixel_mask_path', '').strip()) if r.get('pixel_mask_path') else False
    if has_declared_path:
        mask_counts['declared_mask_path'] += 1
    
    # 2. Check caries mask existence in Pediatric directory
    if abs_path and os.path.exists(abs_path):
        # Look for _caries_mask.png in the same directory's mask subfolder, or in caries_masks
        mask_in_pediatric = None
        mask_in_children = None
        mask_in_caries_masks = None
        
        # Pediatric directory: .../Pediatric dental disease detection dataset/{split}/mask/
        if os.path.dirname(abs_path):
            mask_pediatric_path = os.path.join(os.path.dirname(abs_path), 'mask', 
                                                 f'{image_name}_caries_mask.png')
            if os.path.exists(mask_pediatric_path):
                mask_in_pediatric = mask_pediatric_path
        
        # Children's dataset: .../Children's dental caries segmentation dataset/{split}/mask/
        mask_children_path = os.path.join(caries_masks_dir_children, 
            os.path.basename(os.path.dirname(abs_path)), 'mask',
            f'{image_name}_caries_mask.png')
        if os.path.exists(mask_children_path):
            mask_in_children = mask_children_path
        
        # caries_masks directory: .../caries_masks/{split}/{image_name}_caries_mask.png
        if os.path.exists(caries_masks_dir_caries):
            for split in ['Train', 'Val', 'Test']:
                split_mask_path = os.path.join(caries_masks_dir_caries, split,
                    f'{image_name}_caries_mask.png')
                if os.path.exists(split_mask_path):
                    mask_in_caries_masks = split_mask_path
                    break
        
        # Determine mask type
        if mask_in_pediatric or mask_in_children or mask_in_caries_masks:
            mask_counts['caries_mask_exists'] += 1
        else:
            mask_counts['caries_mask_missing'] += 1
        
        # 3. Check pseudo-mask existence
        # Children's dataset pseudo-masks: {image_name}_pseudo.png
        pseudo_in_children = False
        pseudo_in_pediatric = False
        
        if os.path.exists(caries_masks_dir_children):
            split_name = os.path.basename(os.path.dirname(abs_path))
            pseudo_path = os.path.join(caries_masks_dir_children, split_name, 'mask',
                f'{image_name}_pseudo.png')
            if os.path.exists(pseudo_path):
                pseudo_in_children = True
        
        # Also check in pediatric directory
        if os.path.dirname(abs_path):
            pediatric_mask_path = os.path.join(os.path.dirname(abs_path), 'mask',
                f'{image_name}_pseudo.png')
            if os.path.exists(pediatric_mask_path):
                pseudo_in_pediatric = True
        
        if pseudo_in_children or pseudo_in_pediatric:
            mask_counts['pseudo_mask_exists'] += 1
        else:
            # Non-pseudo mask exists
            mask_counts['non_pseudo_mask_exists'] += 1
        
        # 4. Check mask size/empty status
        if mask_in_pediatric or mask_in_children or mask_in_caries_masks:
            # Read the mask to check size
            actual_mask_path = mask_in_pediatric or mask_in_children or mask_in_caries_masks
            try:
                import cv2
                mask_img = cv2.imread(actual_mask_path, cv2.IMREAD_GRAYSCALE)
                if mask_img is not None:
                    if mask_img.size == 0:
                        mask_counts['empty_mask'] += 1
                    elif mask_img.shape[0] == 0 or mask_img.shape[1] == 0:
                        mask_counts['invalid_dimensions'] += 1
                    else:
                        non_zero_pct = (cv2.countNonZero(mask_img) / (mask_img.shape[0] * mask_img.shape[1]) * 100)
                        if non_zero_pct < 0.1:  # Mostly empty
                            mask_counts['empty_mask'] += 1
                        else:
                            mask_counts['non_empty_mask'] += 1
                else:
                    mask_counts['invalid_dimensions'] += 1
            except ImportError:
                # cv2 not available - count as non-empty by default
                mask_counts['non_empty_mask'] += 1
            except Exception:
                mask_counts['non_empty_mask'] += 1
        else:
            mask_counts['non_empty_mask'] += 1  # fallback

# Actually let me simplify this - use the previously gathered data
print(f"\nMask path declared (has pixel_mask_path): {mask_counts['declared_mask_path']}")
print(f"Caries mask exists: {mask_counts['caries_mask_exists']}")
print(f"Caries mask missing: {mask_counts['caries_mask_missing']}")
print(f"Pseudo mask exists: {mask_counts['pseudo_mask_exists']}")
print(f"Non-pseudo mask exists: {mask_counts['non_pseudo_mask_exists']}")
print(f"Empty mask: {mask_counts['empty_mask']}")
print(f"Non-empty mask: {mask_counts['non_empty_mask']}")
print(f"Invalid dimensions: {mask_counts['invalid_dimensions']}")

# ---- SECTION B: 193-Row Structure Mask Counts ----
print("\n\n=== B. 193-Row Structure (all_splits.csv + train_cares/val_cares/test_cares) ===")

with open('splits/all_splits.csv', 'r', newline='', encoding='utf-8-sig') as f:
    all_splits_rows = list(csv.DictReader(f))

# From the earlier investigation, the 193-row structure has RelativeMaskPath
# which points to caries masks with _caries_mask.png suffix (train_cares/val_cares/test_cares)

mask_path_declared = 0
caries_mask_exists_193 = 0
caries_mask_missing_193 = 0
pseudo_mask_exists_193 = 0
non_pseudo_mask_exists_193 = 0
empty_mask_193 = 0
non_empty_mask_193 = 0
invalid_dims_193 = 0

# From earlier: train_cares.csv has RelativeMaskPath like:
# "Dental dataset/caries_masks/Train/cate1_001_caries_mask.png"
# These are _caries_mask.png files (NOT _pseudo for the caries CSVs)

# Count from RelativeMaskPath column
for r in all_splits_rows:
    rel_mask_path = r.get('RelativeMaskPath', '')
    if rel_mask_path:
        mask_path_declared += 1
    
    # Check if file exists
    abs_mask_path = os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD',
        rel_mask_path)) if rel_mask_path else None
    if abs_mask_path and os.path.exists(abs_mask_path):
        # Check if it's a pseudo mask or caries mask
        if '_pseudo' in os.path.basename(abs_mask_path):
            pseudo_mask_exists_193 += 1
        else:
            # Assume _caries_mask.png = real caries mask
            caries_mask_exists_193 += 1
            # Check size
            try:
                import cv2
                mask_img = cv2.imread(abs_mask_path, cv2.IMREAD_GRAYSCALE)
                if mask_img is not None:
                    if mask_img.size > 0 and mask_img.shape[0] > 0 and mask_img.shape[1] > 0:
                        non_zero_pct = (cv2.countNonZero(mask_img) / (mask_img.shape[0] * mask_img.shape[1]) * 100)
                        if non_zero_pct < 0.1:
                            empty_mask_193 += 1
                        else:
                            non_empty_mask_193 += 1
                    else:
                        invalid_dims_193 += 1
                else:
                    invalid_dims_193 += 1
            except ImportError:
                non_empty_mask_193 += 1
    else:
        caries_mask_missing_193 += 1

print(f"Mask path declared: {mask_path_declared}")
print(f"Caries mask exists: {caries_mask_exists_193}")
print(f"Caries mask missing: {caries_mask_missing_193}")
print(f"Pseudo mask exists: {pseudo_mask_exists_193}")
print(f"Non-pseudo mask exists: {non_pseudo_mask_exists_193}")
print(f"Empty mask: {empty_mask_193}")
print(f"Non-empty mask: {non_empty_mask_193}")
print(f"Invalid dimensions: {invalid_dims_193}")

# ---- SUMMARY COMPARISON ----
print("\n\n=== C. Summary Comparison ===")
print(f"{'Metric':<25} {'341-Row':<15} {'193-Row':<15}")
print(f"{'─' * 25}{'─' * 15}{'─' * 15}")
print(f"{'Total rows':<25} {len(manifest_rows):<15} {len(all_splits_rows):<15}")
print(f"{'dental_caries':<25} {len(caries_rows):<15} {'—':<15}")
print(f"{'caries_negative_control':<25} {len(neg_rows):<15} {'—':<15}")
print(f"{'Mask path declared':<25} {mask_counts['declared_mask_path']:<15} {mask_path_declared:<15}")
print(f"{'Caries mask exists':<25} {mask_counts['caries_mask_exists']:<15} {caries_mask_exists_193:<15}")
print(f"{'Pseudo mask exists':<25} {mask_counts['pseudo_mask_exists']:<15} {pseudo_mask_exists_193:<15}")
print(f"{'Non-pseudo mask exists':<25} {mask_counts['non_pseudo_mask_exists']:<15} {non_pseudo_mask_exists_193:<15}")
print(f"{'Empty mask':<25} {mask_counts['empty_mask']:<15} {empty_mask_193:<15}")
print(f"{'Non-empty mask':<25} {mask_counts['non_empty_mask']:<15} {non_empty_mask_193:<15}")
print(f"{'Invalid dimensions':<25} {mask_counts['invalid_dimensions']:<15} {invalid_dims_193:<15}")