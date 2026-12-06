import os
import hashlib
import cv2

base = r'C:\Users\sonam\OneDrive\Desktop\DCD\Dental dataset'
print('Base exists:', os.path.exists(base))
if os.path.exists(base):
    print('Contents:', os.listdir(base))
    for item in os.listdir(base):
        full = os.path.join(base, item)
        print(f'  {item}:', end=' ')
        if os.path.isdir(full):
            files = [f for f in os.listdir(full) if f.endswith('_caries_mask.png')]
            print(f'dir, {len(files)} caries_mask files')
        else:
            print(f'file')
    
    # Now list the caries_masks subdirectory
    caries_dir = os.path.join(base, 'caries_masks')
    print(f'\ncaries_masks directory exists: {os.path.exists(caries_dir)}')
    if os.path.exists(caries_dir):
        all_masks = []
        for split in ['Train', 'Val', 'Test']:
            d = os.path.join(caries_dir, split)
            if os.path.exists(d):
                files = [f for f in os.listdir(d) if f.endswith('_caries_mask.png')]
                print(f'{split}: {len(files)} files')
                for f in sorted(files):
                    full_path = os.path.join(d, f)
                    with open(full_path, 'rb') as fh:
                        sha = hashlib.sha256(fh.read()).hexdigest()
                    img = cv2.imread(full_path, cv2.IMREAD_GRAYSCALE)
                    h, w = img.shape[:2] if img is not None else (0, 0)
                    nz = int(cv2.countNonZero(img)) if img is not None else 0
                    pct = (nz / (h * w) * 100) if h > 0 and w > 0 else 0
                    empty = 'YES' if pct < 0.1 else 'NO'
                    all_masks.append({
                        'split': split,
                        'filename': f,
                        'sha': sha,
                        'dimensions': (w, h),
                        'nz': nz,
                        'pct': pct,
                        'empty': empty
                    })
                    # Print first 5 per split, then summary
                    if len([m for m in all_masks if m['split'] == split]) <= 5:
                        print(f'  {f}: sha={sha[:16]}..., dim={w}x{h}, nz={nz}, {empty} empty')
        
        # Summary
        print(f'\nTotal: {len(all_masks)} _caries_mask.png files')
        print(f'Train: {len([m for m in all_masks if m["split"]=="Train"])}')
        print(f'Val: {len([m for m in all_masks if m["split"]=="Val"])}')
        print(f'Test: {len([m for m in all_masks if m["split"]=="Test"])}')
        print(f'Empty: {len([m for m in all_masks if m["empty"]=="YES"])}')
        print(f'Non-empty: {len([m for m in all_masks if m["empty"]=="NO"])}')
        # Dimensions
        dims = set()
        for m in all_masks:
            dims.add(m['dimensions'])
        print(f'Unique dimensions: {len(dims)}')
        for d in sorted(dims):
            print(f'  {d[0]}x{d[1]}: {sum(1 for m in all_masks if m["dimensions"]==d)} files')
else:
    print('Base directory not found')