"""Data preprocessing and augmentation transforms for Dental Caries Segmentation.

This module provides:
1. Contrast Limited Adaptive Histogram Equalization (CLAHE) for dental radiographs.
2. Synchronized geometric augmentations preserving pixel-level mask alignment.
3. Consistent dual resizing (bilinear for images, nearest-neighbor for binary masks).
4. ImageNet normalization for model training.
5. Strict separation between training (augmented) and validation/testing (deterministic).
"""

from typing import Tuple, Optional, Dict, Any
import numpy as np
import cv2
import torch


def apply_clahe(
    image: np.ndarray,
    clip_limit: float = 2.0,
    tile_grid_size: Tuple[int, int] = (8, 8),
) -> np.ndarray:
    """Apply CLAHE to enhance local radiographic contrast.
    
    CLAHE is applied exclusively to the image (never to the mask).
    For multi-channel images, CLAHE is applied to the lightness channel in LAB color space.

    Args:
        image: Input image (H, W) or (H, W, 3) in uint8 range [0, 255].
        clip_limit: Threshold for contrast limiting.
        tile_grid_size: Size of grid for histogram equalization.

    Returns:
        Contrast-enhanced image in uint8 format.
    """
    clahe = cv2.createCLAHE(clipLimit=clip_limit, tileGridSize=tile_grid_size)
    if image.ndim == 2:
        return clahe.apply(image)
    elif image.ndim == 3 and image.shape[2] == 1:
        return clahe.apply(image[:, :, 0])[:, :, np.newaxis]
    elif image.ndim == 3 and image.shape[2] == 3:
        lab = cv2.cvtColor(image, cv2.COLOR_RGB2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        l_enhanced = clahe.apply(l_channel)
        lab_enhanced = cv2.merge([l_enhanced, a_channel, b_channel])
        return cv2.cvtColor(lab_enhanced, cv2.COLOR_LAB2RGB)
    else:
        raise ValueError(f"Unsupported image shape for CLAHE: {image.shape}")


def resize_pair(
    image: np.ndarray,
    mask: np.ndarray,
    target_size: Tuple[int, int] = (512, 1024),
) -> Tuple[np.ndarray, np.ndarray]:
    """Resize image and mask consistently.

    Uses bilinear interpolation for the image to preserve smooth gradients,
    and nearest-neighbor interpolation for the mask to strictly preserve binary labels.

    Args:
        image: Image array of shape (H, W) or (H, W, 3).
        mask: Mask array of shape (H, W).
        target_size: (height, width) tuple.

    Returns:
        Tuple of (resized_image, resized_mask).
    """
    target_h, target_w = target_size
    resized_img = cv2.resize(image, (target_w, target_h), interpolation=cv2.INTER_LINEAR)
    resized_mask = cv2.resize(mask, (target_w, target_h), interpolation=cv2.INTER_NEAREST)
    # Ensure binary mask {0, 1}
    resized_mask = (resized_mask > 0).astype(np.uint8)
    return resized_img, resized_mask


def normalize_image(
    image: np.ndarray,
    mean: Tuple[float, float, float] = (0.485, 0.456, 0.406),
    std: Tuple[float, float, float] = (0.229, 0.224, 0.225),
) -> np.ndarray:
    """Normalize image to standard ImageNet distribution.

    Args:
        image: Image array in range [0, 255], shape (H, W, 3) or (H, W).
        mean: Channel means.
        std: Channel standard deviations.

    Returns:
        Normalized float32 array in range roughly [-2.5, 2.5].
    """
    img_float = image.astype(np.float32) / 255.0
    if img_float.ndim == 2:
        img_float = np.repeat(img_float[:, :, np.newaxis], 3, axis=2)
    elif img_float.shape[2] == 1:
        img_float = np.repeat(img_float, 3, axis=2)

    mean_arr = np.array(mean, dtype=np.float32).reshape(1, 1, 3)
    std_arr = np.array(std, dtype=np.float32).reshape(1, 1, 3)
    normalized = (img_float - mean_arr) / std_arr
    return normalized


class DentalPreprocessTransform:
    """Deterministic preprocessing transform (used for Validation and Testing).

    Pipeline:
    1. Consistent resizing (bilinear for image, nearest for mask).
    2. CLAHE contrast enhancement applied exclusively to image.
    3. Normalization and PyTorch tensor conversion.
    No stochastic data augmentation is applied.
    """

    def __init__(
        self,
        target_size: Tuple[int, int] = (512, 1024),
        apply_clahe_flag: bool = True,
        clahe_clip_limit: float = 2.0,
        clahe_tile_grid: Tuple[int, int] = (8, 8),
        mean: Tuple[float, float, float] = (0.485, 0.456, 0.406),
        std: Tuple[float, float, float] = (0.229, 0.224, 0.225),
    ):
        self.target_size = target_size
        self.apply_clahe_flag = apply_clahe_flag
        self.clahe_clip_limit = clahe_clip_limit
        self.clahe_tile_grid = clahe_tile_grid
        self.mean = mean
        self.std = std

    def __call__(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        valid: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Apply deterministic preprocessing.

        ``valid`` (optional, HxW, 1 = pixel may supervise) is resized with
        nearest-neighbour exactly like the mask so it stays aligned.

        Args:
            image: uint8 numpy array (H, W, 3) or (H, W).
            mask: uint8 numpy array (H, W).

        Returns:
            Dictionary containing:
                - 'image': torch.FloatTensor of shape (3, H, W) normalized.
                - 'mask': torch.FloatTensor of shape (1, H, W) binary {0.0, 1.0}.
                - 'processed_image_uint8': uint8 array (H, W, 3) after CLAHE and resize.
                - 'original_mask_resized': uint8 array (H, W) after resize.
        """
        # Ensure 3-channel image for consistency
        if image.ndim == 2:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        elif image.shape[2] == 1:
            image_rgb = cv2.cvtColor(image[:, :, 0], cv2.COLOR_GRAY2RGB)
        else:
            image_rgb = image.copy()

        # 1. Consistent resizing
        img_resized, mask_resized = resize_pair(image_rgb, mask, self.target_size)

        # 2. CLAHE (ONLY applied to image)
        if self.apply_clahe_flag:
            img_processed = apply_clahe(
                img_resized,
                clip_limit=self.clahe_clip_limit,
                tile_grid_size=self.clahe_tile_grid,
            )
        else:
            img_processed = img_resized.copy()

        # 3. Normalization
        img_norm = normalize_image(img_processed, mean=self.mean, std=self.std)

        # 4. Conversion to PyTorch tensors (C, H, W)
        img_tensor = torch.from_numpy(img_norm.transpose(2, 0, 1)).float()
        mask_tensor = torch.from_numpy(mask_resized[np.newaxis, :, :]).float()

        out = {
            "image": img_tensor,
            "mask": mask_tensor,
            "processed_image_uint8": img_processed,
            "mask_uint8": mask_resized,
        }
        if valid is not None:
            _, valid_resized = resize_pair(image_rgb, valid, self.target_size)
            out["valid"] = torch.from_numpy(valid_resized[np.newaxis, :, :]).float()
        return out


class DentalTrainAugmentTransform:
    """Stochastic training augmentation pipeline preserving mask alignment.

    Pipeline:
    1. Consistent resizing (bilinear for image, nearest for mask).
    2. CLAHE contrast enhancement applied exclusively to image.
    3. Synchronized geometric transformations applied to BOTH image and mask:
       - Random Horizontal Flip (p=0.5).
       - Random Affine: slight rotation (-7° to +7°), translation (-3% to +3%), scale (0.97 to 1.03).
         (Uses cv2.INTER_LINEAR for image, cv2.INTER_NEAREST for mask).
    4. Photometric transformations applied EXCLUSIVELY to image:
       - Random brightness offset (-15 to +15 grey levels).
       - Random contrast factor (0.88 to 1.12).
       - Optional subtle Gaussian blur (p=0.3).
    5. Normalization and PyTorch tensor conversion.
    """

    def __init__(
        self,
        target_size: Tuple[int, int] = (512, 1024),
        apply_clahe_flag: bool = True,
        clahe_clip_limit: float = 2.0,
        clahe_tile_grid: Tuple[int, int] = (8, 8),
        hflip_prob: float = 0.5,
        affine_prob: float = 0.5,
        max_rotation_deg: float = 7.0,
        max_translation_ratio: float = 0.03,
        scale_range: Tuple[float, float] = (0.97, 1.03),
        photometric_prob: float = 0.5,
        mean: Tuple[float, float, float] = (0.485, 0.456, 0.406),
        std: Tuple[float, float, float] = (0.229, 0.224, 0.225),
        random_state: Optional[np.random.RandomState] = None,
        seed: Optional[int] = None,
    ):
        self.target_size = target_size
        self.apply_clahe_flag = apply_clahe_flag
        self.clahe_clip_limit = clahe_clip_limit
        self.clahe_tile_grid = clahe_tile_grid
        self.hflip_prob = hflip_prob
        self.affine_prob = affine_prob
        self.max_rotation_deg = max_rotation_deg
        self.max_translation_ratio = max_translation_ratio
        self.scale_range = scale_range
        self.photometric_prob = photometric_prob
        self.mean = mean
        self.std = std
        # The RNG is derived from the global NumPy seed (or an explicit seed) so
        # that set_seed() makes augmentation reproducible. DataLoader workers
        # re-seed it through `seed_worker` in src/data/dataset.py.
        if random_state is not None:
            self.rng = random_state
        else:
            if seed is None:
                seed = int(np.random.randint(0, 2**31 - 1))
            self.rng = np.random.RandomState(seed)

    def reseed(self, seed: int) -> None:
        """Re-seed the augmentation RNG (used per DataLoader worker)."""
        self.rng = np.random.RandomState(seed % (2**31 - 1))

    def __call__(
        self,
        image: np.ndarray,
        mask: np.ndarray,
        valid: Optional[np.ndarray] = None,
    ) -> Dict[str, Any]:
        """Apply synchronized training preprocessing & augmentation.

        ``valid`` (optional) receives exactly the same geometric transforms as
        the mask. Pixels moved in from outside the image become invalid (0).
        """
        if image.ndim == 2:
            image_rgb = cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
        elif image.shape[2] == 1:
            image_rgb = cv2.cvtColor(image[:, :, 0], cv2.COLOR_GRAY2RGB)
        else:
            image_rgb = image.copy()

        # 1. Consistent resizing
        img_resized, mask_resized = resize_pair(image_rgb, mask, self.target_size)

        # 2. CLAHE (ONLY on image)
        if self.apply_clahe_flag:
            img_curr = apply_clahe(
                img_resized,
                clip_limit=self.clahe_clip_limit,
                tile_grid_size=self.clahe_tile_grid,
            )
        else:
            img_curr = img_resized.copy()

        mask_curr = mask_resized.copy()
        valid_curr = None
        if valid is not None:
            _, valid_curr = resize_pair(image_rgb, valid, self.target_size)
        h, w = self.target_size

        # 3. Synchronized Geometric Augmentations
        # A. Horizontal Flip
        if self.rng.rand() < self.hflip_prob:
            img_curr = cv2.flip(img_curr, 1)
            mask_curr = cv2.flip(mask_curr, 1)
            if valid_curr is not None:
                valid_curr = cv2.flip(valid_curr, 1)

        # B. Random Affine (Rotation, Translation, Scale)
        if self.rng.rand() < self.affine_prob:
            angle = self.rng.uniform(-self.max_rotation_deg, self.max_rotation_deg)
            scale = self.rng.uniform(self.scale_range[0], self.scale_range[1])
            tx = self.rng.uniform(-self.max_translation_ratio * w, self.max_translation_ratio * w)
            ty = self.rng.uniform(-self.max_translation_ratio * h, self.max_translation_ratio * h)

            center = (w / 2.0, h / 2.0)
            rot_mat = cv2.getRotationMatrix2D(center, angle, scale)
            rot_mat[0, 2] += tx
            rot_mat[1, 2] += ty

            # Image uses bilinear interpolation
            img_curr = cv2.warpAffine(
                img_curr, rot_mat, (w, h),
                flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT_101
            )
            # Mask uses NEAREST neighbor to preserve binary values
            mask_curr = cv2.warpAffine(
                mask_curr, rot_mat, (w, h),
                flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0
            )
            mask_curr = (mask_curr > 0).astype(np.uint8)
            if valid_curr is not None:
                valid_curr = cv2.warpAffine(
                    valid_curr, rot_mat, (w, h),
                    flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=0
                )
                valid_curr = (valid_curr > 0).astype(np.uint8)

        # 4. Photometric Augmentations (ONLY on image, NEVER on mask)
        if self.rng.rand() < self.photometric_prob:
            alpha = self.rng.uniform(0.88, 1.12)  # Contrast factor
            beta = self.rng.uniform(-15, 15)      # Brightness offset
            img_photometric = cv2.convertScaleAbs(img_curr, alpha=alpha, beta=beta)
            # Subtle Gaussian blur (p=0.3)
            if self.rng.rand() < 0.3:
                img_photometric = cv2.GaussianBlur(img_photometric, (3, 3), 0)
            img_curr = img_photometric

        # 5. Normalization & PyTorch conversion
        img_norm = normalize_image(img_curr, mean=self.mean, std=self.std)
        img_tensor = torch.from_numpy(img_norm.transpose(2, 0, 1)).float()
        mask_tensor = torch.from_numpy(mask_curr[np.newaxis, :, :]).float()

        out = {
            "image": img_tensor,
            "mask": mask_tensor,
            "processed_image_uint8": img_curr,
            "mask_uint8": mask_curr,
        }
        if valid_curr is not None:
            out["valid"] = torch.from_numpy(valid_curr[np.newaxis, :, :]).float()
        return out
