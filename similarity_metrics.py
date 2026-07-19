# similarity_metrics.py

import numpy as np
from skimage.metrics import structural_similarity as ssim

def calculate_ssim(image1, image2):
    # Convert images to same data type if necessary
    if image1.dtype != image2.dtype:
        image2 = image2.astype(image1.dtype)
    
    # Calculate SSIM on the overlapping region
    min_shape = tuple(min(s1, s2) for s1, s2 in zip(image1.shape, image2.shape))
    image1_crop = image1[:min_shape[0], :min_shape[1]]
    image2_crop = image2[:min_shape[0], :min_shape[1]]
    
    # Determine the appropriate window size
    win_size = min(7, min(min_shape[:2]) - 1)
    if win_size % 2 == 0:
        win_size -= 1  # Ensure window size is odd
    
    # Specify channel_axis if images are multichannel
    channel_axis = 2 if image1_crop.ndim == 3 else None
    
    return ssim(image1_crop, image2_crop, 
                win_size=win_size, 
                channel_axis=channel_axis, 
                data_range=image1_crop.max() - image1_crop.min())

def is_perceptually_similar(image1, image2, threshold=0.95):
    similarity = calculate_ssim(image1, image2)
    print(f"SSIM: {similarity}")  # Debug output
    return similarity >= threshold
