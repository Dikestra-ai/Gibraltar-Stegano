#!/usr/bin/env python3
"""Debug script for spread spectrum implementation"""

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

# Load image
print("Loading image...")
image = load_image(IMAGE_PATH)
print(f"Image shape: {image.shape}, dtype: {image.dtype}")

# Generate watermark
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark_size = len(MESSAGE) * 8
print(f"\nMessage: '{MESSAGE}'")
print(f"Seed: {seed}")
print(f"Watermark size: {watermark_size} bits")

watermark = generate_watermark(seed, MESSAGE, watermark_size)
print(f"Watermark (first 20 bits): {watermark[:20]}")

encoded_watermark = apply_error_correction(watermark)
print(f"Encoded watermark length: {len(encoded_watermark)} bits")
print(f"Encoded watermark (first 20 bits): {encoded_watermark[:20]}")

# Embed watermark
print("\n--- Embedding with Spread Spectrum ---")
watermarked_image = embed_watermark(image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=True)
print(f"Watermarked image shape: {watermarked_image.shape}")

# Extract watermark
print("\n--- Extracting with Spread Spectrum ---")
extracted_watermark = extract_watermark(watermarked_image, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)
print(f"Extracted watermark (first 20 bits): {extracted_watermark[:20]}")

# Compare
match_count = np.sum(extracted_watermark == encoded_watermark)
print(f"\nBit match: {match_count}/{len(encoded_watermark)} ({match_count/len(encoded_watermark)*100:.1f}%)")

# Decode message
decoded_message = extract_message(extracted_watermark, seed)
print(f"\nOriginal message: '{MESSAGE}'")
print(f"Decoded message:  '{decoded_message}'")
print(f"Success: {MESSAGE == decoded_message}")

# Test with legacy method for comparison
print("\n" + "="*60)
print("COMPARISON: Legacy Sequential Method")
print("="*60)

watermarked_legacy = embed_watermark(image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=False)
extracted_legacy = extract_watermark(watermarked_legacy, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=False)
match_count_legacy = np.sum(extracted_legacy == encoded_watermark)
print(f"Legacy bit match: {match_count_legacy}/{len(encoded_watermark)} ({match_count_legacy/len(encoded_watermark)*100:.1f}%)")

decoded_legacy = extract_message(extracted_legacy, seed)
print(f"Legacy decoded: '{decoded_legacy}'")
print(f"Legacy success: {MESSAGE == decoded_legacy}")
