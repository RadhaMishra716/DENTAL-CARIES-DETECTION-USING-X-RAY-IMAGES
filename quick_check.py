import csv, os, json

manifest_path = 'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest_path, 'r', newline='', encoding='utf-8') as f:
    manifest_rows = list(csv.DictReader(f))

audit_dir = os.path.join('.', 'annotation_workspace', 'review_audit')

# Get unique base UIDs with verified_non_caries
verified_non_care_uids = set()
for r in manifest_rows:
    if r['reviewer_status'] == 'verified_non_caries':
        base = r['image_id'].split('_caries_')[0].split('_negative')[0]
        verified_non_care_uids.add(base)

print(f'Unique base UIDs with reviewer_status=verified_non_caries: {len(verified_non_care_uids)}')

# Check audit files
if os.path.exists(audit_dir):
    audit_files = os.listdir(audit_dir)
    uid_with_audit = set()
    for af in audit_files:
        uid = af.replace('_audit.jsonl', '')
        uid_with_audit.add(uid)
    
    verified_with_audit = verified_non_care_uids & uid_with_audit
    print(f'verified_non_caries UIDs with audit files: {len(verified_with_audit)}')
    
    for uid in list(verified_with_audit)[:1]:
        audit_file = os.path.join(audit_dir, f'{uid}_audit.jsonl')
        if os.path.exists(audit_file):
            with open(audit_file, 'r') as f:
                events = f.read().strip().split('\n')
            print(f'Audit events for {uid}: {len(events)} events')
            if events:
                first_event = json.loads(events[0])
                print(f'First event keys: {list(first_event.keys())}')
else:
    print('Audit directory does not exist')