import os

caries_masks_dir = os.path.join('Dental dataset', 'caries_masks')
if os.path.exists(caries_masks_dir):
    print('caries_masks contents:')
    print(os.listdir(caries_masks_dir))
else:
    print('caries_masks directory does not exist')

# Also check the Children's dental caries segmentation dataset
cssds_dir = os.path.join('Dental dataset', "Children's dental caries segmentation dataset")
if os.path.exists(cssds_dir):
    print('\nChildren dental caries segmentation dataset contents:')
    print(os.listdir(cssds_dir))
else:
    print('\nChildren dental caries segmentation dataset directory does not exist')