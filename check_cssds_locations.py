import os

cssds = os.path.join('Dental dataset', "Children's dental caries segmentation dataset")
if os.path.exists(cssds):
    for split in ['Train', 'Val', 'Test']:
        split_dir = os.path.join(cssds, split)
        if os.path.exists(split_dir):
            img_dir = os.path.join(split_dir, 'images')
            mask_dir = os.path.join(split_dir, 'mask')
            if os.path.exists(img_dir):
                img_files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
                print(f'{split} images: {len(img_files)} samples, first 3: {sorted(img_files)[:3]}')
            if os.path.exists(mask_dir):
                mask_files = [f for f in os.listdir(mask_dir) if f.endswith('.png')]
                print(f'{split} masks: {len(mask_files)} samples, first 3: {sorted(mask_files)[:3]}')
    
    # Also check supplemental
    supplemental = os.path.join(cssds, 'Supplemental content-93')
    if os.path.exists(supplemental):
        for sub in os.listdir(supplemental):
            sub_path = os.path.join(supplemental, sub)
            if os.path.isdir(sub_path):
                for split in ['Train', 'Test']:
                    split_dir = os.path.join(sub_path, split)
                    if os.path.exists(split_dir):
                        img_dir = os.path.join(split_dir, 'images')
                        mask_dir = os.path.join(split_dir, 'mask')
                        if os.path.exists(img_dir):
                            img_files = [f for f in os.listdir(img_dir) if f.endswith('.png')]
                            print(f'Supplemental {split} images: {len(img_files)} samples, first 3: {sorted(img_files)[:3]}')
                        if os.path.exists(mask_dir):
                            mask_files = [f for f in os.listdir(mask_dir) if f.endswith('.png')]
                            print(f'Supplemental {split} masks: {len(mask_files)} samples, first 3: {sorted(mask_files)[:3]}')
else:
    print('Children dental caries segmentation dataset does not exist')