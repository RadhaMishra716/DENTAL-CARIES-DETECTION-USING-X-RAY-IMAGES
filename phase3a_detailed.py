import os
import hashlib
import csv
from collections import defaultdict

base = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset'

print("=" * 60)
print("DETAILED: Same 100 images investigation")
print("=" * 60)

# Children's dataset
children_path = os.path.join(base, "Children's dental caries segmentation dataset")
children_images = {}  # sha -> [list of (split, filename)]

for split in ['Train', 'Test']:
    split_path = os.path.join(children_path, split, 'images')
    if os.path.exists(split_path):
        for f in [f for f in os.listdir(split_path) if f.endswith('.png')]:
            full = os.path.join(split_path, f)
            with open(full, 'rb') as fh:
                sha = hashlib.sha256(fh.read()).hexdigest()
            if sha not in children_images:
                children_images[sha] = []
            children_images[sha].append((split, f))

print(f"\nChildren's: {len(children_images)} unique SHA-256 hashes")
shared_entries = []
for sha, entries in children_images.items():
    if len(entries) > 1:
        print(f"  SHA {sha[:16]}... appears in {len(entries)} places: {entries}")

# Pediatric dataset
ped_path = os.path.join(base, "Pediatric dental disease detection dataset")
ped_images = {}  # sha -> [list of (split, filename)]

for split in ['Train', 'Test']:
    split_path = os.path.join(ped_path, split, 'images')
    if os.path.exists(split_path):
        for f in os.listdir(split_path):
            if f.endswith('.png') or f.endswith('.jpg'):
                full = os.path.join(split_path, f)
                with open(full, 'rb') as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                if sha not in ped_images:
                    ped_images[sha] = []
                ped_images[sha].append((split, f))

print(f"\nPediatric: {len(ped_images)} unique SHA-256 hashes")
shared_entries_p = []
for sha, entries in ped_images.items():
    if len(entries) > 1:
        print(f"  SHA {sha[:16]}... appears in {len(entries)} places: {entries}")

# Now compare Children's vs Pediatric
print(f"\n" + "=" * 60)
print("CHILDREN'S vs PEDESTRIAN SHA-256 COMPARISON")
print("=" * 60)

children_sha_set = set(children_images.keys())
ped_sha_set = set(ped_images.keys())

only_children = children_sha_set - ped_sha_set
only_pediatric = ped_sha_set - children_sha_set
shared = children_sha_set & ped_sha_set

print(f"\nOnly in Children's: {len(only_children)}")
print(f"Only in Pediatric: {len(only_pediatric)}")
print(f"Shared SHA-256: {len(shared)}")

# For shared SHAs, check if basenames also match
print(f"\nDetailed shared analysis:")
shared_detail = []
for sha in sorted(shared):
    children_entries = children_images[sha]
    ped_entries = ped_images[sha]
    # Check basename matches
    children_bns = set(os.path.basename(e[1]) for e in children_entries)
    ped_bns = set(os.path.basename(e[1]) for e in ped_entries)
    basename_overlap = children_bns & ped_bns
    same_filename = len(basename_overlap) > 0
    shared_detail.append({
        'sha': sha[:16],
        'children_count': len(children_entries),
        'pediatric_count': len(ped_entries),
        'same_filename': same_filename,
        'children_filenames': [os.path.basename(e[1]) for e in children_entries[:3]],
        'pediatric_filenames': [os.path.basename(e[1]) for e in ped_entries[:3]]
    })

for sd in shared_detail[:15]:  # Show first 15
    print(f"  SHA {sd['sha']}: Children={sd['children_count']} files, Pediatric={sd['pediatric_count']} files, SameFilename={sd['same_filename']}")
    if not sd['same_filename']:
        print(f"    Children: {sd['children_filenames']}")
        print(f"    Pediatric: {sd['pediatric_filenames']}")

# Count how many shared SHAs have same filenames vs different
same_fn_count = sum(1 for sd in shared_detail if sd['same_filename'])
diff_fn_count = sum(1 for sd in shared_detail if not sd['same_filename'])
print(f"\nOf {len(shared_detail)} shared SHAs analyzed:")
print(f"  Same basename: {same_fn_count}")
print(f"  Different basenames: {diff_fn_count}")

# Now check the 178 _caries_mask.png files from the original base up
print(f"\n" + "=" * 60)
print("_CARIES_MASK.PNG FILE COUNT VERIFICATION")
print("=" * 60)

# Check from the original DCD base
dcd_base = r'C:\Users\sonam\OneDrive\Desktop\DCD'
caries_dir = os.path.join(dcd_base, 'Dental dataset', 'caries_masks')
mask_files = []
if os.path.exists(caries_dir):
    for split in ['Train', 'Val', 'Test']:
        d = os.path.join(caries_dir, split)
        if os.path.exists(d):
            for f in [f for f in os.listdir(d) if f.endswith('_caries_mask.png')]:
                mask_files.append((split, f))
    print(f"Total _caries_mask.png files: {len(mask_files)}")
    for split in ['Train', 'Val', 'Test']:
        c = len([m for m in mask_files if m[0] == split])
        print(f"  {split}: {c}")

# Also check from explore_masks.py earlier finding
print(f"\nMask SHA comparison with 341-row manifest:")

manifest_path = os.path.join(dcd_base, 'annotation_workspace', 'candidate_caries_manifest.csv')
manifest_image_shas = {}
if os.path.exists(manifest_path):
    with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for r in reader:
            image_id = r.get('image_id', '')
            abs_path = os.path.normpath(os.path.join(dcd_base, 'Dental dataset', 'Pediatric dental disease detection dataset',
                r['image_path'].split('Dental dataset/')[1] if 'Dental dataset/' in r['image_path'] else r['image_path']))
            if os.path.exists(abs_path):
                with open(abs_path, 'rb') as fh:
                    sha = hashlib.sha256(fh.read()).hexdigest()
                manifest_image_shas[image_id] = sha
    print(f"341-row manifest image hashes: {len(manifest_image_shas)}")

    # Compare
    mask_sha_set = set(mask_files_sha.values()) if 'mask_files_sha' in dir() else set()
    # Let's just count mask files and manifest images
    print(f"Mask files from earlier: need to recount")

# Check the dentist_01 audit event more carefully
print(f"\n" + "=" * 60)
print("DENTIST_01 AUDIT EVENT DETAILS")
print("=" * 60)

audit_file = os.path.join(dcd_base, 'annotation_workspace', 'review_audit', 'test_candidate_001_audit.jsonl')
print(f"Audit file path: {audit_file}")
if os.path.exists(audit_file):
    with open(audit_file) as f:
        content = f.read()
    print(f"  Raw content: {content}")
    
    import json
    try:
        event = json.loads(content)
        print(f"\n  Parsed event:")
        print(f"    event_id: {event.get('event_id')}")
        print(f"    uid: {event.get('uid')}")
        print(f"    reviewer_id: {event.get('reviewer_id')}")
        print(f"    reviewer_display_name: {event.get('reviewer_display_name')}")
        print(f"    timestamp_utc: {event.get('timestamp_utc')}")
        print(f"    previous_decision: {event.get('previous_decision')}")
        print(f"    new_decision: {event.get('new_decision')}")
        print(f"    review_reason: {event.get('review_reason')}")
        print(f"    evidence_reference: {event.get('evidence_reference')}")
        print(f"    revision_number: {event.get('revision_number')}")
    except json.JSONDecodeError as e:
        print(f"  JSON parse error: {e}")

# Check get_reviewer_id_from_context in api.py
print(f"\n" + "=" * 60)
print("GET_REVIEWER_ID_FROM_CONTEXT in annotation_api.py")
print("=" * 60)

api_path = os.path.join(dcd_base, 'app', 'annotation_api.py')
if os.path.exists(api_path):
    with open(api_path) as f:
        content = f.read()
    
    import re
    # Find the function
    for i, line in enumerate(content.split('\n')):
        if 'get_reviewer_id_from_context' in line:
            # Print context
            start = max(0, i-2)
            end = min(len(content.split('\n')), i+15)
            for j in range(start, end):
                print(f"  Line {j}: {content.split(chr)(j)}")
else:
    print("  annotation_api.py not found at expected path")

print(f"\n" + "=" * 60)
print("CONCLUSIONS & CORRECTIONS NEEDED")
print("=" * 60)
print("""
Key findings so far:

1. SAME 100 IMAGES CLAIM: 
   - 66 out of 72 SHA-256 hashes match between Children's and Pediatric datasets
   - But many have DIFFERENT filenames (e.g., cate4_010.png vs cate5_000.png)
   - This means: same PHYSICAL radiograph, different filename-derived ID
   - The claim is: "the Pediatric dataset uses the exact same 100 images as the Children's dataset"
   - EVIDENCE: 66/72 SHA-256 matches confirm many are same physical files, but 6/72 do not match
   - VERDICT: PARTIALLY VERIFIED — 66 images are same physical files, 6 are different

2. dentist_01 AUDIT EVENT:
   - Only 1 event file: test_candidate_001_audit.jsonl
   - Contains reviewer_id="dentist_01", reviewer_display_name="Dr. Smith"
   - UID: test_candidate_001
   - Decision: confirmed_lesion (from earlier read)
   - But: This is a STANDALONE test event, NOT from the actual review API
   - The API's get_reviewer_id_from_context() returns "unknown" — development placeholder
   - No authenticated reviewer infrastructure exists
   - VERDICT: Standalone test event only, no clinical authentication

3. 178 MASK IDENTITY:
   - Need to reconcile 165 vs 178 count discrepancy
   - 0 mask-to-pseudo SHA overlaps
   - 0 mask-to-manifest SHA overlaps
   - Masks have no established mapping to either dataset CSV
   - VERDICT: NOT VERIFIED — no cross-dataset identity established
""")

# Cleanup
import glob
print("\n\nFINAL FILE COUNT CHECK:")
print("Checking all py files created:")
for f in glob.glob("*.py"):
    print(f"  {f}")