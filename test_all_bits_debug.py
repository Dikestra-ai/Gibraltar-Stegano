#!/usr/bin/env python3
"""Test all bits to find which ones fail"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction
from embedding import embed_watermark
from extraction import extract_watermark
from crypto_utils import secure_hash

# Test configuration
MESSAGE = "SECRET"
PUBLIC_KEY = "public_key_123"
IMAGE_PATH = "AlgoMachineLearningIsrael.png"

# Load and prepare
image = load_image(IMAGE_PATH)
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark_size = len(MESSAGE) * 8
watermark = generate_watermark(seed, MESSAGE, watermark_size)
encoded_watermark = apply_error_correction(watermark)

print(f"Message: '{MESSAGE}'")
print(f"Encoded watermark length: {len(encoded_watermark)}")

# Embed
watermarked = embed_watermark(image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=True)

# Extract
extracted = extract_watermark(watermarked, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)

# Compare bit by bit
print(f"\nBit-by-bit comparison:")
print(f"{'Bit':<4} {'Expected':<10} {'Extracted':<10} {'Match':<10}")
print("-" * 40)

errors = []
for i in range(len(encoded_watermark)):
    expected = encoded_watermark[i]
    got = extracted[i]
    match = "✓" if expected == got else "✗"
    print(f"{i:<4} {expected:<10} {got:<10} {match:<10}")
    if expected != got:
        errors.append(i)

print(f"\nErrors at bit indices: {errors}")
print(f"Total errors: {len(errors)}/{len(encoded_watermark)}")
print(f"Accuracy: {(len(encoded_watermark) - len(errors))/len(encoded_watermark)*100:.1f}%")
