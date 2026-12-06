import csv
import os

manifest = r'annotation_workspace/candidate_caries_manifest.csv'
with open(manifest, 'r', newline='', encoding='utf-8') as f:
    rows = list(csv.DictReader(f))

# Check mask directories
train_mask_dir = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset\Train\mask'
test_mask_dir = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset\Test\mask'
val_mask_dir = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset\Pediatric dental disease detection dataset\Val\mask'

print('=== Mask file analysis ===')

for dname, dpath in [('Train', train_mask_dir), ('Test', test_mask_dir), ('Val', val_mask_dir)]:
    print(f'\n{dname} mask directory:')
    if os.path.exists(dpath):
        mask_files = os.listdir(dpath)
        print(f'  Total mask files: {len(mask_files)}')
        # Check patterns
        uncertain = [m for m in mask_files if 'uncertain' in m.lower()]
        verified = [m for m in mask_files if 'verified' in m.lower()]
        pseudo = [m for m in mask_files if 'pseudo' in m.lower()]
        print(f'  uncertain: {len(uncertain)}')
        print(f'  verified: {len(verified)}')
        print(f'  pseudo: {len(pseudo)}')
        # Show samples
        if uncertain:
            print(f'  uncertain samples: {sorted(uncertain)[:5]}')
        if verified:
            print(f'  verified samples: {sorted(verified)[:5]}')
        if pseudo:
            print(f'  pseudo samples: {sorted(pseudo)[:5]}')
        # Show all unique base patterns
        import re
        patterns = set()
        for mf in mask_files:
            # Extract pattern like cate1_001 or cate5_010
            m = re.match(r'(.+?)_mask\.\w+', mf)
            if m:
                patterns.add(mf)
        print(f'  Sample patterns: {sorted(patterns)[:10]}')
    else:
        print(f'  Directory does not exist')

# Check specific unique IDs for mask existence
print('\n=== Specific mask checks ===')
# Check a few UIDs
check_uids = [
    'ped_Train_cate1_001_caries_01',
    'ped_Train_cate2_003_caries_01', 
    'ped_Train_cate1_001_negative',
    'ped_Test_cate1_001_caries_01',
]

for uid in check_uids:
    # Try to extract the base image name
    # uid format: ped_Train_cate1_001_caries_01 or ped_Train_cate1_001_negative
    parts = uid.replace('ped_', '').split('_')
    # parts could be: ['Train', 'cate1', '001', 'caries', '01'] or ['Train', 'cate1', '001', 'negative']
    
    if 'caries' in uid:
        # caries record: ped_Train_cate1_001_caries_01
        # base image: cate1_001.png
        # mask patterns: cate1_001_uncertain_mask.png, cate1_001_verified_mask.png, cate1_001_pseudo_mask.png
        base_parts = parts[1:]  # ['Train', 'cate1', '001', 'caries', '01']
        # The image filename is cate1_001.png
        # The unique_id for manifest might be different
        
        # Try: the image_id's last two parts before caries/negative
        # Actually, let's use a simpler approach: extract the source image name from image_path
        row = [r for r in rows if r['image_id'] == uid][0] if any(r['image_id'] == uid for r in rows) else None
        if row:
            abs_path = row['image_path']
            # Resolve to get source image name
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
            # Full absolute path
            full_abs = os.path.join('C:\\', 'Users', 'sonam', 'OneDrive', 'Desktop', 'DCD', 'Dental dataset', rel)
            image_name = os.path.basename(full_abs).replace('.png', '')
            
            # Check mask variations
            for mask_suffix in ['_uncertain_mask.png', '_verified_mask.png', '_pseudo_mask.png']:
                mask_path = full_abs.replace('images', 'labels' if '_mask' in mask_suffix else 'mask').replace('.png', mask_suffix)
                # Actually, masks are in a mask directory, not labels
                mask_alt = os.path.join(os.path.dirname(full_abs).replace('images', 'mask'), image_name + mask_suffix)
                exists = os.path.exists(mask_alt)
                if exists:
                    print(f'  {uid}: {mask_suffix} EXISTS')
                else:
                    # Try alternative mask path
                    mask_alt2 = os.path.join(os.path.dirname(full_abs).replace('images', 'mask'), image_name + '_uncertain_mask.png' if '_uncertain' in mask_suffix else image_name + '_verified_mask.png' if '_verified' in mask_suffix else image_name + '_pseudo_mask.png')
                    exists2 = os.path.exists(mask_alt2)
                    if exists2:
                        print(f'  {uid}: {mask_suffix} EXISTS (alt path)')
                    else:
                        pass
                    #print(f'  {uid}: {mask_suffix} NOT FOUND')
    elif 'negative' in uid:
        # negative control record
        row = [r for r in rows if r['image_id'] == uid][0] if any(r['image_id'] == uid for r in rows) else None
        if row:
            abs_path = row['image_path']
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
            image_name = os.path.basename(full_abs).replace('.png', '')
            
            for mask_suffix in ['_uncertain_mask.png', '_verified_mask.png', '_pseudo_mask.png']:
                mask_alt = os.path.join(os.path.dirname(full_abs).replace('images', 'mask'), image_name + mask_suffix)
                exists = os.path.exists(mask_alt)
                if exists:
                    print(f'  {uid}: {mask_suffix} EXISTS')