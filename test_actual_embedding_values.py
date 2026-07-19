#!/usr/bin/env python3
"""Check actual embedded values with alpha=60"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction
from wavelet_transform import apply_dwt
from spread_spectrum import generate_pn_sequence, select_spread_positions
from crypto_utils import secure_hash

# Configuration
IMAGE_PATH = "AlgoMachineLearningIsrael.png"
MESSAGE = "SECRET"
PUBLIC_KEY = "public_key_123"
ALPHA = 0.1

# Load image
image = load_image(IMAGE_PATH)
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark = generate_watermark(seed, MESSAGE, len(MESSAGE) * 8)
encoded_watermark = apply_error_correction(watermark)

# Get original DWT
orig_coeffs = apply_dwt(image)
orig_LL, (orig_LH, orig_HL, orig_HH) = orig_coeffs

# Manually embed with new alpha
LH = orig_LH.copy()
num_positions = 150
spread_alpha = ALPHA * 60  # New value

print(f"Spread alpha: {spread_alpha}")
print(f"Encoded watermark length: {len(encoded_watermark)}")

for bit_idx, bit in enumerate(encoded_watermark[:5]):  # First 5 bits
    pn_seq = generate_pn_sequence(PUBLIC_KEY, bit_idx, num_positions, bit)
    positions = select_spread_positions(LH.shape, num_positions, PUBLIC_KEY, bit_idx, len(encoded_watermark))

    print(f"\n=== Bit {bit_idx} (value={bit}) ===")
    print(f"PN range: [{pn_seq.min():.3f}, {pn_seq.max():.3f}]")
    print(f"Signal range: [{(spread_alpha*pn_seq).min():.3f}, {(spread_alpha*pn_seq).max():.3f}]")

    # Show first 5 positions
    for i in range(5):
        row, col = positions[i]
        signal = spread_alpha * pn_seq[i]
        print(f"  Pos {i}: ({row:3d},{col:3d}) signal={signal:7.3f}")

        # Check if this signal will survive quantization
        if abs(signal) < 1.0:
            print(f"    WARNING: |signal| < 1.0, will be quantized!")
