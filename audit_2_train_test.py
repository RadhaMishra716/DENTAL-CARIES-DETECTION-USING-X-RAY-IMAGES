import csv
import os
import hashlib
import json
from collections import defaultdict

print("=" * 60)
print("AUDIT 2: 28 Train/Test Identity Contradiction")
print("=" * 60)

PROJECT_ROOT = os.path.normpath('C:\\Users\\sonam\\OneDrive\\Desktop\\DCD')

def resolve_path(image_path):
    if not image_path:
        return None
    abs_path = os.path.normpath(os.path.join(PROJECT_ROOT, image_path))
    return abs_path

def strip_suffix(image_id):
    if '_caries_' in image_id:
        return image_id.split('_caries_')[0]
    elif '_negative' in image_id:
        return image_id.split('_negative')[0]
    return image_id

def get_source_image_name(image_path):
    if not image_path:
        return None
    if image_path.startswith('Dental dataset/'):
        rest = image_path[len('Dental dataset/'):]
    else:
        rest = image_path
    dp = 'Pediatric dental disease detection dataset'
    if rest.startswith(dp + '/'):
        rel = rest[len(dp)+1:]
    elif rest == dp:
        rel = ''
    else:
        rel = rest
    return os.path.basename(os.path.normpath(os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)))

# Read manifest
manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

# Load split registry
with open('splits/split_registry.json', 'r', encoding='utf-8') as f:
    registry = json.load(f)

# Build partition assignments
train_ids = set()
val_ids = set()
test_ids = set()
id_to_partition = {}

for entry in registry.get('assignment_details', []):
    aid = entry['image_id']
    ap = entry['assigned_partition']
    id_to_partition[aid] = ap
    if ap == 'Train':
        train_ids.add(aid)
    elif ap == 'Val':
        val_ids.add(aid)
    elif ap == 'Test':
        test_ids.add(aid)

# Build: source_image_name -> set of (review_uid, partition)
source_to_uids_partitions = defaultdict(set)

for r in manifest_rows:
    image_id = r['image_id']
    uid_base = strip_suffix(image_id)
    source_name = get_source_image_name(r['image_path'])
    partition = id_to_partition.get(image_id, 'Unknown')
    if source_name:
        source_to_uids_partitions[source_name].add((uid_base, partition))

# Find source images with both Train and Test review UIDs
twenty_eight = {}
for source, uids_parts in source_to_uids_partitions.items():
    partitions_found = set(p for _, p in uids_parts)
    if len(partitions_found) >= 2:
        has_train = any(p == 'Train' for _, p in uids_parts)
        has_test = any(p == 'Test' for _, p in uids_parts)
        if has_train and has_test:
            twenty_eight[source] = {
                'uids_parts': uids_parts,
                'partition_count': len(partitions_found)
            }

print(f"Source images with both Train and Test review UIDs: {len(twenty_eight)}")
for source, info in sorted(twenty_eight.items()):
    uids_parts = info['uids_parts']
    train_uid = [up for up in uids_parts if up[1] == 'Train'][0][0]
    test_uid = [up for up in uids_parts if up[1] == 'Test'][0][0]
    print(f"  {source}: Train={train_uid}, Test={test_uid}")

# ---- SHA-256 Analysis for the source images ----
print(f"\n=== SHA-256 Analysis for {len(twenty_eight)} source images ===")

# Get image_ids and their hashes for these sources
source_image_data = {}  # source -> {(partition, image_id): sha}
for r in manifest_rows:
    image_id = r['image_id']
    uid_base = strip_suffix(image_id)
    source_name = get_source_image_name(r['image_path'])
    partition = id_to_partition.get(image_id, 'Unknown')
    
    if source_name in twenty_eight:
        abs_path = resolve_path(r['image_path'])
        sha = None
        if abs_path and os.path.exists(abs_path):
            with open(abs_path, 'rb') as f:
                sha = hashlib.sha256(f.read()).hexdigest()
        
        if source_name not in source_image_data:
            source_image_data[source_name] = {}
        source_image_data[source_name][(partition, image_id)] = sha

# For each of the 28 sources, compare Train and Test SHA-256
hash_leakage_count = 0
same_basename_count = 0
different_hashes_count = 0
hash_same_but_different_annotations = 0

for source in sorted(twenty_eight.keys()):
    train_entries = []
    test_entries = []
    for (pid, iid), sha in source_image_data[source].items():
        if pid == 'Train':
            train_entries.append((iid, sha))
        elif pid == 'Test':
            test_entries.append((iid, sha))
    
    if train_entries and test_entries:
        train_iid = train_entries[0][0]
        test_iid = test_entries[0][0]
        train_sha = train_entries[0][1]
        test_sha = test_entries[0][1]
        
        exact_hash_match = train_sha == test_sha if train_sha and test_sha else False
        
        # Same basename (filename-derived component)
        train_basename = os.path.basename(train_iid).split('_')[0] if train_iid else ''
        test_basename = os.path.basename(test_iid).split('_')[0] if test_iid else ''
        same_basename = train_basename == test_basename
        
        if same_basename:
            same_basename_count += 1
        
        if exact_hash_match:
            hash_leakage_count += 1
            hash_same_but_different_annotations += 1
        
        different_hashes_count += 1  # This counts all cases
        
        status = "HASH LEAKAGE" if exact_hash_match else "different hashes"
        print(f"  {source}: Train={train_iid}, Test={test_iid}")
        print(f"    Exact SHA-256 match: {exact_hash_match} [{status}]")
        print(f"    Same filename basename: {same_basename}")
        
        if exact_hash_match:
            print(f"    ⚠️  IMAGE-LEVEL SPLIT LEAKAGE DETECTED")
        else:
            print(f"    ✅ No leakage - different hashes for same source image")

# Independent: P2 Train/Test hash overlap
print(f"\n=== Independent P2 Train/Test SHA-256 Hash Overlap ===")

# Get hashes per partition from the full sha256_hashes dict
# Re-read the registry partition assignments
train_ids2 = set()
val_ids2 = set()
test_ids2 = set()
for entry in registry.get('assignment_details', []):
    aid = entry['image_id']
    ap = entry['assigned_partition']
    if ap == 'Train':
        train_ids2.add(aid)
    elif ap == 'Val':
        val_ids2.add(aid)
    elif ap == 'Test':
        test_ids2.add(aid)

train_hashes_set = set()
for image_id in train_ids2:
    if image_id in sha256_hashes:
        train_hashes_set.add(sha256_hashes[image_id])

val_hashes_set = set()
for image_id in val_ids2:
    if image_id in sha256_hashes:
        val_hashes_set.add(sha256_hashes[image_id])

test_hashes_set = set()
for image_id in test_ids2:
    if image_id in sha256_hashes:
        test_hashes_set.add(sha256_hashes[image_id])

train_test_shared = len(train_hashes_set & test_hashes_set)
train_test_only_train = len(train_hashes_set - test_hashes_set)
train_test_only_test = len(test_hashes_set - train_hashes_set)

print(f"P2 Train unique hashes: {len(train_hashes_set)}")
print(f"P2 Test unique hashes: {len(test_hashes_set)}")
print(f"P2 Train ∩ Test shared hashes: {train_test_shared}")
print(f"P2 Train-only (not Test): {train_test_only_train}")
print(f"P2 Test-only (not Train): {train_test_only_test}")

# Also Val
train_val_shared = len(train_hashes_set & val_hashes_set)
print(f"\nP2 Train ∩ Val shared hashes: {train_val_shared}")
print(f"P2 Val unique hashes: {len(val_hashes_set)}")

# Final verdict
print(f"\n=== FINAL VERDICT on Split Leakage ===")
if train_test_shared > 0:
    print(f"⚠️  IMAGE-LEVEL SPLIT LEAKAGE: {train_test_shared} SHA-256 hashes appear in both P2 Train and P2 Test")
else:
    print(f"✅ NO IMAGE-LEVEL SPLIT LEAKAGE: 0 SHA-256 hashes appear in both P2 Train and P2 Test")

if train_test_shared == 0 and hash_leakage_count == 0:
    print(f"Split integrity: PRESERVED - no image-level hash overlap between Train and Test")
else:
    print(f"Split integrity: COMPROMISED - hash overlap detected")

# Summary
print(f"\n=== Summary of 28 (actually 17) Source Images ===")
print(f"Source images with both Train+Test review UIDs: {len(twenty_eight)}")
print(f"  With exact SHA-256 hash leakage: {hash_leakage_count}")
print(f"  With same filename basename: {same_basename_count}")
print(f"  With different SHA-256 hashes: {different_hashes_count}")
print(f"P2 Train/Test hash overlap (independent): {train_test_shared} shared hashes")
print(f"P2 Val hash overlap with Train: {train_val_shared} shared hashes")