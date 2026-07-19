#!/usr/bin/env python3
"""Analyze channel-level embedding/extraction"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction
from embedding import embed_watermark
from wavelet_transform import apply_dwt
from spread_spectrum import generate_pn_sequence, select_spread_positions
from crypto_utils import secure_hash

# Load image
IMAGE_PATH = "AlgoMachineLearningIsrael.png"
image = load_image(IMAGE_PATH)
print(f"Original image shape: {image.shape}, dtype: {image.dtype}")

# Get original DWT coefficients
orig_coeffs = apply_dwt(image)
orig_LL, (orig_LH, orig_HL, orig_HH) = orig_coeffs
print(f"Original LH shape: {orig_LH.shape}, dtype: {orig_LH.dtype}")

# Create simple watermark
MESSAGE = "A"
PUBLIC_KEY = "test_key"
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark = generate_watermark(seed, MESSAGE, len(MESSAGE) * 8)
encoded_watermark = apply_error_correction(watermark)
print(f"\nEncoded watermark: {encoded_watermark}")

# Embed
watermarked = embed_watermark(image, encoded_watermark, alpha=0.1, key=PUBLIC_KEY, use_spread_spectrum=True)
print(f"Watermarked image shape: {watermarked.shape}, dtype: {watermarked.dtype}")

# Get watermarked DWT coefficients
wat_coeffs = apply_dwt(watermarked)
wat_LL, (wat_LH, wat_HL, wat_HH) = wat_coeffs
print(f"Watermarked LH shape: {wat_LH.shape}, dtype: {wat_LH.dtype}")

# Analyze first bit
bit_idx = 0
actual_bit = encoded_watermark[bit_idx]
print(f"\n=== Analyzing Bit {bit_idx} (value={actual_bit}) ===")

# Get PN sequence and positions
num_positions = 150
spread_alpha = 0.1 * 30  # From embedding.py
pn_seq = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, actual_bit)
positions = select_spread_positions(wat_LH.shape, num_positions, PUBLIC_KEY, bit_idx, len(encoded_watermark))

print(f"Spread alpha: {spread_alpha}")
print(f"First PN values: {pn_seq[:5]}")
print(f"First 3 positions: {positions[:3]}")

# Check what happened at first position
row, col = positions[0]
print(f"\n--- Position 0: ({row}, {col}) ---")
print(f"PN value for this position: {pn_seq[0]:.6f}")
print(f"Expected change per channel: {spread_alpha * pn_seq[0]:.6f}")

print(f"\nOriginal LH coeffs [row={row}, col={col}, all channels]:")
for ch in range(orig_LH.shape[2]):
    print(f"  Channel {ch}: {orig_LH[row, col, ch]:.6f}")

print(f"\nWatermarked LH coeffs [row={row}, col={col}, all channels]:")
for ch in range(wat_LH.shape[2]):
    print(f"  Channel {ch}: {wat_LH[row, col, ch]:.6f}")

print(f"\nActual change per channel:")
for ch in range(wat_LH.shape[2]):
    change = wat_LH[row, col, ch] - orig_LH[row, col, ch]
    print(f"  Channel {ch}: {change:.6f} (expected: {spread_alpha * pn_seq[0]:.6f})")

print(f"\nMean of original: {np.mean(orig_LH[row, col, :]):.6f}")
print(f"Mean of watermarked: {np.mean(wat_LH[row, col, :]):.6f}")
print(f"Mean change: {np.mean(wat_LH[row, col, :]) - np.mean(orig_LH[row, col, :]):.6f}")
print(f"Expected mean change: {spread_alpha * pn_seq[0]:.6f}")

# Check first 10 positions
print(f"\n=== Checking First 10 Positions ===")
for i in range(min(10, num_positions)):
    row, col = positions[i]
    mean_change = np.mean(wat_LH[row, col, :]) - np.mean(orig_LH[row, col, :])
    expected = spread_alpha * pn_seq[i]
    match = "✓" if np.isclose(mean_change, expected, atol=0.1) else "✗"
    print(f"Pos {i:2d}: mean_change={mean_change:8.3f}, expected={expected:8.3f} {match}")
