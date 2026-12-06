import os

cssds_dir = os.path.join('Dental dataset', "Children's dental caries segmentation dataset", 'Train')
if os.path.exists(cssds_dir):
    print('Train images:')
    img_dir = os.path.join(cssds_dir, 'images')
    if os.path.exists(img_dir):
        print(os.listdir(img_dir)[:20])
    print('\nTrain mask:')
    mask_dir = os.path.join(cssds_dir, 'mask')
    if os.path.exists(mask_dir):
        print(os.listdir(mask_dir)[:20])
else:
    print('Train directory does not exist')