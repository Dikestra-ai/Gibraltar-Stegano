#!/usr/bin/env python3
"""Debug correlation-based extraction"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction
from embedding import embed_watermark
from wavelet_transform import apply_dwt
from spread_spectrum import generate_pn_sequence, select_spread_positions
from crypto_utils import secure_hash

# Test configuration
MESSAGE = "A"  # Single character for simpler debugging
PUBLIC_KEY = "test_key"
IMAGE_PATH = "AlgoMachineLearningIsrael.png"
ALPHA = 0.1

# Load and prepare
image = load_image(IMAGE_PATH)
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark_size = len(MESSAGE) * 8
watermark = generate_watermark(seed, MESSAGE, watermark_size)
encoded_watermark = apply_error_correction(watermark)

print(f"Message: '{MESSAGE}'")
print(f"Encoded watermark: {encoded_watermark}")
print(f"Encoded length: {len(encoded_watermark)}")

# Embed
watermarked = embed_watermark(image, encoded_watermark, alpha=ALPHA, key=PUBLIC_KEY, use_spread_spectrum=True)

# Extract manually to debug
coeffs = apply_dwt(watermarked)
_, (LH, HL, _) = coeffs

# Test first bit in detail
bit_idx = 0
actual_bit = encoded_watermark[bit_idx]
print(f"\n--- Debugging bit {bit_idx} (actual value: {actual_bit}) ---")

num_positions = 50

# Generate PN sequences
pn_1 = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, 1)
pn_0 = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, 0)

print(f"PN for bit=1 (first 5): {pn_1[:5]}")
print(f"PN for bit=0 (first 5): {pn_0[:5]}")
print(f"Are opposite?: {np.allclose(pn_0, -pn_1)}")

# Get positions
positions = select_spread_positions(LH.shape, num_positions, PUBLIC_KEY, bit_idx)
print(f"\nFirst 5 positions: {positions[:5]}")

# Extract coefficients
extracted_coeffs = []
for pos in positions:
    row, col = pos
    if LH.ndim == 3:
        lh_value = np.mean(LH[row, col, :])
        hl_value = np.mean(HL[row, col, :])
    else:
        lh_value = LH[row, col]
        hl_value = HL[row, col]
    extracted_coeffs.append((lh_value + hl_value) / 2)

print(f"\nExtracted coeffs (first 5): {extracted_coeffs[:5]}")
print(f"Mean extracted coeff: {np.mean(extracted_coeffs):.6f}")
print(f"Std extracted coeff: {np.std(extracted_coeffs):.6f}")

# Compute correlations
correlation_1 = np.dot(extracted_coeffs, pn_1)
correlation_0 = np.dot(extracted_coeffs, pn_0)

print(f"\nCorrelation with PN(bit=1): {correlation_1:.6f}")
print(f"Correlation with PN(bit=0): {correlation_0:.6f}")
print(f"Difference: {correlation_1 - correlation_0:.6f}")

# Decision
decided_bit = 1 if correlation_1 > correlation_0 else 0
print(f"\nDecided bit: {decided_bit}")
print(f"Correct?: {decided_bit == actual_bit}")

# Now test what we SHOULD see if we embedded the actual bit correctly
spread_alpha = ALPHA * 10
expected_signal = spread_alpha * (pn_1 if actual_bit == 1 else pn_0)
print(f"\nExpected signal strength (first 5): {expected_signal[:5]}")
print(f"Expected correlation: {np.dot(expected_signal, pn_1):.6f}")
