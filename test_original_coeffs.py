#!/usr/bin/env python3
"""Check original coefficient values before embedding"""

import numpy as np
from image_utils import load_image
from wavelet_transform import apply_dwt
from spread_spectrum import select_spread_positions
from watermark_generator import generate_watermark, apply_error_correction
from crypto_utils import secure_hash

# Config
IMAGE_PATH = "AlgoMachineLearningIsrael.png"
MESSAGE = "A"
PUBLIC_KEY = "test_key"

# Load
image = load_image(IMAGE_PATH)
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark = generate_watermark(seed, MESSAGE, len(MESSAGE) * 8)
encoded_watermark = apply_error_correction(watermark)

# Get original DWT
coeffs = apply_dwt(image)
_, (LH_orig, _, _) = coeffs

# Get positions for bit 0
bit_idx = 0
num_positions = 150
positions = select_spread_positions(LH_orig.shape, num_positions, PUBLIC_KEY, bit_idx, len(encoded_watermark))

print(f"LH original shape: {LH_orig.shape}")
print(f"LH original range: [{LH_orig.min():.1f}, {LH_orig.max():.1f}]")

# Check original values at the problematic positions
print(f"\n=== Original Coefficient Values ===")
for i in range(20):
    row, col = positions[i]
    if LH_orig.ndim == 3:
        val = np.mean(LH_orig[row, col, :])
        vals_per_channel = LH_orig[row, col, :]
    else:
        val = LH_orig[row, col]
        vals_per_channel = [val]

    print(f"Pos {i:2d}: ({row:3d},{col:3d}) mean={val:7.2f}, channels={vals_per_channel}")

# Check distribution of original values
all_orig_vals = []
for row, col in positions:
    if LH_orig.ndim == 3:
        all_orig_vals.append(np.mean(LH_orig[row, col, :]))
    else:
        all_orig_vals.append(LH_orig[row, col])

print(f"\nDistribution of original values at selected positions:")
print(f"  Min: {np.min(all_orig_vals):.2f}")
print(f"  Max: {np.max(all_orig_vals):.2f}")
print(f"  Mean: {np.mean(all_orig_vals):.2f}")
print(f"  Median: {np.median(all_orig_vals):.2f}")
print(f"  Std: {np.std(all_orig_vals):.2f}")

# Count how many are close to zero
near_zero = np.sum(np.abs(all_orig_vals) < 1.0)
print(f"  Near zero (|val| < 1.0): {near_zero}/{len(all_orig_vals)}")

# Find outliers
outliers = [(i, val) for i, val in enumerate(all_orig_vals) if abs(val) > 10]
print(f"\nOutliers (|val| > 10): {len(outliers)}")
for i, val in outliers[:10]:
    row, col = positions[i]
    print(f"  Pos {i}: ({row},{col}) val={val:.2f}")
