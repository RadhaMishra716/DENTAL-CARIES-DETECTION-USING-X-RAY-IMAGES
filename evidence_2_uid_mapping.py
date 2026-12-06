import csv
import os

print("=" * 60)
print("INVESTIGATION 2: Canonical Review UID Mapping")
print("=" * 60)

def strip_suffix(image_id):
    """Canonical review UID: strip _caries_N or _negative suffix."""
    if '_caries_' in image_id:
        return image_id.split('_caries_')[0]
    elif '_negative' in image_id:
        return image_id.split('_negative')[0]
    return image_id

# Read manifest
manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

# Investigate the three example UIDs
example_uids = [
    'ped_Train_cate2_003',
    'ped_Train_cate5_010',
]

# Also find a negative singleton
neg_singletons = [r for r in manifest_rows if r['class_name'] == 'caries_negative_control']
neg_example = neg_singletons[0] if neg_singletons else None

print("\n\n=== Example UID: ped_Train_cate2_003 ===")
base = strip_suffix('ped_Train_cate2_003')
print(f"  Canonical review UID (stripped): '{base}'")
matches = [r for r in manifest_rows if strip_suffix(r['image_id']) == base]
print(f"  Candidate IDs mapping to this UID: {len(matches)}")
for m in matches:
    # Resolve source image path
    abs_path = os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 
        'Dental dataset', 'Pediatric dental disease detection dataset',
        m['image_path'].split('Dental dataset/')[1] if 'Dental dataset/' in m['image_path'] else m['image_path']))
    # Simpler: just use the image_path directly
    print(f"  {m['image_id']} | class={m['class_name']} | path={m['image_path']}")
    # Check if all resolve to same source image
paths_for_uid = set()
for m in matches:
    ip = m['image_path']
    # Extract source image name from path
    if ip.startswith('Dental dataset/'):
        rest = ip[len('Dental dataset/'):]
    else:
        rest = ip
    dp = 'Pediatric dental disease detection dataset'
    if rest.startswith(dp + '/'):
        rel = rest[len(dp)+1:]
    elif rest == dp:
        rel = ''
    else:
        rel = rest
    source_name = os.path.basename(os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)))
    paths_for_uid.add(source_name)
all_same = len(paths_for_uid) == 1
print(f"  All resolve to one source image: {all_same}")
if paths_for_uid:
    print(f"  Source image names: {paths_for_uid}")

print("\n=== Example UID: ped_Train_cate5_010 ===")
base2 = strip_suffix('ped_Train_cate5_010')
print(f"  Canonical review UID (stripped): '{base2}'")
matches2 = [r for r in manifest_rows if strip_suffix(r['image_id']) == base2]
print(f"  Candidate IDs mapping to this UID: {len(matches2)}")
for m in matches2:
    print(f"  {m['image_id']} | class={m['class_name']} | path={m['image_path']}")
paths_for_uid2 = set()
for m in matches2:
    ip = m['image_path']
    if ip.startswith('Dental dataset/'):
        rest = ip[len('Dental dataset/'):]
    else:
        rest = ip
    dp = 'Pediatric dental disease detection dataset'
    if rest.startswith(dp + '/'):
        rel = rest[len(dp)+1:]
    elif rest == dp:
        rel = ''
    else:
        rel = rest
    source_name = os.path.basename(os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)))
    paths_for_uid2.add(source_name)
all_same2 = len(paths_for_uid2) == 1
print(f"  All resolve to one source image: {all_same2}")
if paths_for_uid2:
    print(f"  Source image names: {paths_for_uid2}")

print("\n=== Negative singleton example ===")
if neg_example:
    base_neg = strip_suffix(neg_example['image_id'])
    print(f"  image_id: {neg_example['image_id']}")
    print(f"  Canonical review UID (stripped): '{base_neg}'")
    print(f"  class_name: {neg_example['class_name']}")
    print(f"  reviewer_status: {neg_example['reviewer_status']}")
    print(f"  annotation_status: {neg_example['annotation_status']}")
    
    # Find all candidates mapping to this base UID
    all_matches_neg = [r for r in manifest_rows if strip_suffix(r['image_id']) == base_neg]
    print(f"  All candidate IDs mapping to this UID: {len(all_matches_neg)}")
    for m in all_matches_neg:
        print(f"    {m['image_id']} | class={m['class_name']} | reviewer_status={m['reviewer_status']}")
    
    # Check source image paths
    paths_neg = set()
    for m in all_matches_neg:
        ip = m['image_path']
        if ip.startswith('Dental dataset/'):
            rest = ip[len('Dental dataset/'):]
        else:
            rest = ip
        dp = 'Pediatric dental disease detection dataset'
        if rest.startswith(dp + '/'):
            rel = rest[len(dp)+1:]
        elif rest == dp:
            rel = ''
        else:
            rel = rest
        source_name = os.path.basename(os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)))
        paths_neg.add(source_name)
    print(f"  Source image names for all candidates: {paths_neg}")
    print(f"  All resolve to one source image: {len(paths_neg) == 1}")
else:
    print("  No negative singleton found")

# ---- Now analyze ALL image_ids ----
print("\n\n=== Full Analysis: All image_ids ===")

# Build mapping: review_uid -> candidate image_ids
uid_to_candidates = {}
uid_to_paths = {}
for r in manifest_rows:
    uid = strip_suffix(r['image_id'])
    if uid not in uid_to_candidates:
        uid_to_candidates[uid] = []
        uid_to_paths[uid] = set()
    uid_to_candidates[uid].append(r['image_id'])
    
    # Get source image name
    ip = r['image_path']
    if ip.startswith('Dental dataset/'):
        rest = ip[len('Dental dataset/'):]
    else:
        rest = ip
    dp = 'Pediatric dental disease detection dataset'
    if rest.startswith(dp + '/'):
        rel = rest[len(dp)+1:]
    elif rest == dp:
        rel = ''
    else:
        rel = rest
    source_name = os.path.basename(os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)))
    uid_to_paths[uid].add(source_name)

# Detect collisions: one review UID maps to multiple paths
uid_multi_path = {uid: paths for uid, paths in uid_to_paths.items() if len(paths) > 1}
print(f"\nReview UIDs mapping to multiple source images: {len(uid_multi_path)}")
for uid, paths in sorted(uid_multi_path.items())[:5]:
    print(f"  {uid}: {paths}")

# Detect: one source image maps to multiple review UIDs
# (inverse: source_image_name -> set of review UIDs)
source_to_uids = {}
for uid, paths in uid_to_paths.items():
    for path in paths:
        if path not in source_to_uids:
            source_to_uids[path] = set()
        source_to_uids[path].add(uid)

uid_multi_source = {path: uids for path, uids in source_to_uids.items() if len(uids) > 1}
print(f"\nSource images mapping to multiple review UIDs: {len(uid_multi_source)}")
for path, uids in sorted(uid_multi_source.items())[:5]:
    print(f"  {path}: {uids}")

# Summary statistics
total_uids = len(uid_to_candidates)
uid_with_single_candidate = sum(1 for uid, cands in uid_to_candidates.items() if len(cands) == 1)
uid_with_multiple_candidates = sum(1 for uid, cands in uid_to_candidates.items() if len(cands) > 1)

print(f"\nTotal canonical review UIDs: {total_uids}")
print(f"UIDs with exactly 1 candidate: {uid_with_single_candidate}")
print(f"UIDs with multiple candidates: {uid_with_multiple_candidates}")

# UIDs with multiple source images (collisions)
print(f"\nUIDs with multiple source images: {len(uid_multi_path)}")
# UIDs with single source image but multiple candidates (expected - multi-row groups)
uid_single_path_multi_cand = {uid: cands for uid, cands in uid_to_candidates.items() 
                              if len(uid_to_paths[uid]) == 1 and len(cands) > 1}
print(f"UIDs with single source image but multiple candidates: {len(uid_single_path_multi_cand)}")
for uid, cands in sorted(uid_single_path_multi_cand.items())[:5]:
    print(f"  {uid}: {len(cands)} candidates ({cands[:3]}...)")

# Malformed/unrecognized IDs
print(f"\n=== Malformed/Unrecognized IDs ===")
all_manifest_ids = set(r['image_id'] for r in manifest_rows)
recognized = 0
unrecognized = 0
for image_id in all_manifest_ids:
    base = strip_suffix(image_id)
    # A recognized ID should have the base UID format: ped_Train_XXX or ped_Test_XXX
    # or ped_Val_XXX (though Val may not exist in image_ids)
    if base.startswith('ped_') and '_' in base[4:]:
        recognized += 1
    else:
        unrecognized += 1
print(f"Recognized ID format: {recognized}")
print(f"Unrecognized ID format: {unrecognized}")