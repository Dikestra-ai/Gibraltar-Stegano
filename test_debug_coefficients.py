#!/usr/bin/env python3
"""Debug actual coefficient values after embedding"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction
from embedding import embed_watermark
from wavelet_transform import apply_dwt
from spread_spectrum import generate_pn_sequence, select_spread_positions
from crypto_utils import secure_hash

# Config
IMAGE_PATH = "AlgoMachineLearningIsrael.png"
MESSAGE = "A"  # Simple message
PUBLIC_KEY = "test_key"

# Load
image = load_image(IMAGE_PATH)
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark = generate_watermark(seed, MESSAGE, len(MESSAGE) * 8)
encoded_watermark = apply_error_correction(watermark)

print(f"Encoded watermark: {encoded_watermark}")
print(f"Testing bit 0: value={encoded_watermark[0]}")

# Embed
watermarked = embed_watermark(image, encoded_watermark, alpha=0.1, key=PUBLIC_KEY, use_spread_spectrum=True)

# Check DWT coefficients
coeffs = apply_dwt(watermarked)
_, (LH, _, _) = coeffs

# Get PN and positions for bit 0
bit_idx = 0
bit_value = encoded_watermark[bit_idx]
num_positions = 150
spread_alpha = 0.1 * 150  # From current code

pn_embedded = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, bit_value)
pn_1 = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, 1)
pn_0 = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, 0)

positions = select_spread_positions(LH.shape, num_positions, PUBLIC_KEY, bit_idx, len(encoded_watermark))

print(f"\nSpread alpha: {spread_alpha}")
print(f"Bit value: {bit_value}")
print(f"PN embedded (first 5): {pn_embedded[:5]}")
print(f"PN for bit=1 (first 5): {pn_1[:5]}")
print(f"PN for bit=0 (first 5): {pn_0[:5]}")

# Extract coefficients
extracted = []
for i, (row, col) in enumerate(positions):
    if LH.ndim == 3:
        val = np.mean(LH[row, col, :])
    else:
        val = LH[row, col]
    extracted.append(val)

print(f"\nExtracted coefficients (first 10): {extracted[:10]}")
print(f"Mean extracted: {np.mean(extracted):.3f}")
print(f"Std extracted: {np.std(extracted):.3f}")

# Compute correlations
corr_1 = np.dot(extracted, pn_1)
corr_0 = np.dot(extracted, pn_0)

print(f"\nCorrelation with PN(1): {corr_1:.3f}")
print(f"Correlation with PN(0): {corr_0:.3f}")
print(f"Difference: {corr_1 - corr_0:.3f}")
print(f"Decision: {'1' if corr_1 > corr_0 else '0'}")
print(f"Correct: {(corr_1 > corr_0) == (bit_value == 1)}")

# Check what the expected correlation should be
expected_signal = spread_alpha * pn_embedded
print(f"\nExpected signal (first 10): {expected_signal[:10]}")
print(f"Expected correlation with PN(1): {np.dot(expected_signal, pn_1):.3f}")
print(f"Expected correlation with PN(0): {np.dot(expected_signal, pn_0):.3f}")

# Check if signs are consistent
print(f"\n=== Sign Analysis ===")
for i in range(10):
    expected = spread_alpha * pn_embedded[i]
    actual = extracted[i]
    match = "✓" if np.sign(expected) == np.sign(actual) or abs(actual) < 0.5 else "✗"
    print(f"Pos {i:2d}: expected={expected:7.2f}, actual={actual:7.2f} {match}")
