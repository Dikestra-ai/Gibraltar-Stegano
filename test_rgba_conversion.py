#!/usr/bin/env python3
"""Test RGBA→RGB→RGBA conversion for watermarking"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction, extract_message
from embedding import embed_watermark
from extraction import extract_watermark
from crypto_utils import secure_hash

# Test configuration
MESSAGE = "SECRET"
PUBLIC_KEY = "public_key_123"
IMAGE_PATH = "AlgoMachineLearningIsrael.png"

# Load RGBA image
image = load_image(IMAGE_PATH)
print(f"Original image shape: {image.shape}, dtype: {image.dtype}")

# Generate watermark
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark = generate_watermark(seed, MESSAGE, len(MESSAGE) * 8)
encoded_watermark = apply_error_correction(watermark)
print(f"Encoded watermark: {len(encoded_watermark)} bits")

# Convert RGBA to RGB (drop alpha channel)
has_alpha = image.shape[2] == 4
if has_alpha:
    print("\nConverting RGBA → RGB (dropping alpha channel)")
    rgb_image = image[:, :, :3].copy()
    alpha_channel = image[:, :, 3].copy()
    print(f"RGB image shape: {rgb_image.shape}")
    print(f"Alpha channel shape: {alpha_channel.shape}")
else:
    rgb_image = image

# Embed watermark on RGB
print("\n--- Embedding on RGB ---")
watermarked_rgb = embed_watermark(rgb_image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=True)
print(f"Watermarked RGB shape: {watermarked_rgb.shape}")

# Restore alpha channel if needed
if has_alpha:
    print("\nRestoring alpha channel → RGBA")
    watermarked_rgba = np.dstack([watermarked_rgb, alpha_channel])
    print(f"Watermarked RGBA shape: {watermarked_rgba.shape}")

    # Extract from RGBA with RGB conversion
    print("\n--- Extracting from RGBA (using RGB channels) ---")
    extract_rgb = watermarked_rgba[:, :, :3]
    extracted = extract_watermark(extract_rgb, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)
else:
    watermarked_rgba = watermarked_rgb
    extracted = extract_watermark(watermarked_rgba, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)

# Compare
match_count = np.sum(extracted == encoded_watermark)
accuracy = match_count / len(encoded_watermark) * 100

print(f"\nBit match: {match_count}/{len(encoded_watermark)} ({accuracy:.1f}%)")

# Decode message
decoded_message = extract_message(extracted, seed)
print(f"Original message: '{MESSAGE}'")
print(f"Decoded message:  '{decoded_message}'")
print(f"Success: {MESSAGE == decoded_message}")

# Test on original RGB image for comparison
print("\n" + "="*60)
print("COMPARISON: Direct RGB embedding")
print("="*60)

rgb_test = embed_watermark(rgb_image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=True)
extracted_test = extract_watermark(rgb_test, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)
match_test = np.sum(extracted_test == encoded_watermark)
print(f"Direct RGB: {match_test}/{len(encoded_watermark)} ({match_test/len(encoded_watermark)*100:.1f}%)")
