import csv
import os

print("=" * 60)
print("INVESTIGATION 2: UID MAPPING CONTRACT")
print("=" * 60)

# Read manifest
manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

print(f"\nManifest: {len(manifest_rows)} rows, {len(set(r['image_id'] for r in manifest_rows))} unique image_ids")

# Define the three UIDs to investigate
test_uids = [
    'ped_Train_cate2_003',
    'ped_Train_cate5_010',
]

# For ped_Train_cate2_003, we need to find the base UID without _caries suffix
# The manifest image_ids have format: ped_Train_cate2_003_caries_01, etc.

def get_base_uid(image_id):
    """Strip the _caries_N or _negative suffix to get the review UID"""
    # Format: ped_Train_cate2_003_caries_01 or ped_Train_cate1_001_negative
    # Review UID format: ped_Train_cate2_003 or ped_Train_cate1_001
    if '_caries_' in image_id:
        return image_id.split('_caries_')[0]
    elif '_negative' in image_id:
        return image_id.split('_negative')[0]
    return image_id

# Investigate each test UID
for test_uid in test_uids:
    print(f"\n\n--- UID: {test_uid} ---")
    
    # Approach 1: image_id == review_uid (exact match)
    exact_matches = [r for r in manifest_rows if r['image_id'] == test_uid]
    print(f"  1. Exact match image_id == '{test_uid}': {len(exact_matches)} records")
    for m in exact_matches:
        print(f"    {m['image_id']} | class={m['class_name']} | status={m['annotation_status']}")
    
    # Approach 2: image_id.startswith(review_uid) 
    startswith_matches = [r for r in manifest_rows if r['image_id'].startswith(test_uid)]
    print(f"  2. startswith image_id.startswith('{test_uid}'): {len(startswith_matches)} records")
    for m in startswith_matches[:5]:  # Show first 5
        print(f"    {m['image_id']} | class={m['class_name']}")
    
    # Approach 3: Get base UID by stripping suffix
    base_uid = get_base_uid(test_uid)
    print(f"  3. Base UID (stripped): '{base_uid}'")
    
    # Find all records with this base UID
    base_matches = [r for r in manifest_rows if get_base_uid(r['image_id']) == base_uid]
    print(f"     Records matching base UID: {len(base_matches)}")
    for m in base_matches:
        print(f"       {m['image_id']} | class={m['class_name']} | path={m['image_path']}")
    
    # Resolve source image path
    if base_matches:
        row = base_matches[0]
        abs_path = row['image_path']
        # Resolve to actual path
        if abs_path.startswith('Dental dataset/'):
            rest = abs_path[len('Dental dataset/'):]
        else:
            rest = abs_path
        dp = 'Pediatric dental disease detection dataset'
        if rest.startswith(dp + '/'):
            rel = rest[len(dp)+1:]
        elif rest == dp:
            rel = ''
        else:
            rel = rest
        full_abs = os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)
        source_image_name = os.path.basename(full_abs).replace('.png', '')
        print(f"     Resolved source image: {source_image_name}.png")
        print(f"     Full resolved path: {full_abs}")
        
        # Check if all base_matches resolve to the same source image
        paths = set()
        for m in base_matches:
            p = m['image_path']
            if p.startswith('Dental dataset/'):
                r = p[len('Dental dataset/'):]
            else:
                r = p
            if r.startswith(dp + '/'):
                rp = r[len(dp)+1:]
            elif r == dp:
                rp = ''
            else:
                rp = r
            full = os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rp)
            paths.add(os.path.basename(full))
        print(f"     Source image paths for all matches: {paths}")
        print(f"     All resolve to one source image: {len(paths) == 1}")
    
    # Check audit log
    audit_dir = os.path.join('.', 'annotation_workspace', 'review_audit')
    safe_uid = test_uid  # In real code, _safe_uid would be called
    audit_file = os.path.join(audit_dir, f'{safe_uid}_audit.jsonl') if os.path.exists(audit_dir) else None
    if audit_file and os.path.exists(audit_file):
        with open(audit_file, 'r') as af:
            events = af.read().strip().split('\n')
        print(f"     Audit file exists: {audit_file}")
        print(f"     Events: {len(events)}")
        if events:
            import json
            first = json.loads(events[0])
            print(f"     First event keys: {list(first.keys())}")
            if 'uid' in first:
                print(f"     First event uid: {first['uid']}")
    else:
        print(f"     Audit directory: {audit_dir}")
        print(f"     Audit file does not exist for UID: {test_uid}")

# Now investigate negative singleton
print(f"\n\n--- Negative singleton investigation ---")
neg_uids_in_manifest = [r['image_id'] for r in manifest_rows if r['class_name'] == 'caries_negative_control']
print(f"Negative control image_ids in manifest: {len(neg_uids_in_manifest)} unique")

# Show first few negative control records
print("First 5 negative control records:")
for r in manifest_rows[:5]:
    if r['class_name'] == 'caries_negative_control':
        base = get_base_uid(r['image_id'])
        print(f"  {r['image_id']} | base_uid={base} | reviewer_status={r['reviewer_status']} | annot_status={r['annotation_status']}")
        # Check audit
        audit_file = os.path.join(audit_dir, f'{base}_audit.jsonl') if os.path.exists(audit_dir) else None
        if audit_file and os.path.exists(audit_file):
            with open(audit_file, 'r') as af:
                events = af.read().strip().split('\n')
            print(f"       Audit events: {len(events)}")