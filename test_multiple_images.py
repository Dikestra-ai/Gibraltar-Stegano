#!/usr/bin/env python3
"""Test spread spectrum on multiple diverse images"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction
from embedding import embed_watermark
from extraction import extract_watermark
from crypto_utils import secure_hash
import os
import glob

# Test configuration
MESSAGE = "SECRET"
PUBLIC_KEY = "public_key_123"

# Find all test images in both directories
image_paths = (glob.glob("test_images/*.jpg") +
               glob.glob("test_images/test_images/*.jpg") +
               glob.glob("test_images/*.png") +
               ["AlgoMachineLearningIsrael.png"])

print(f"Testing spread spectrum on {len(image_paths)} images")
print(f"Message: '{MESSAGE}'\n")

# Generate watermark once
seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
watermark = generate_watermark(seed, MESSAGE, len(MESSAGE) * 8)
encoded_watermark = apply_error_correction(watermark)

print(f"Encoded watermark: {len(encoded_watermark)} bits\n")
print("="*80)

results = []

for img_path in image_paths:
    img_name = os.path.basename(img_path)

    try:
        # Load image
        image = load_image(img_path)

        # Embed
        watermarked = embed_watermark(image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=True)

        # Extract
        extracted = extract_watermark(watermarked, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)

        # Compare
        match_count = np.sum(extracted == encoded_watermark)
        accuracy = match_count / len(encoded_watermark) * 100

        results.append({
            'image': img_name,
            'shape': image.shape,
            'accuracy': accuracy,
            'matches': match_count,
            'total': len(encoded_watermark)
        })

        status = "✓ PASS" if accuracy == 100.0 else "✗ FAIL"
        print(f"{status} | {img_name:30s} | {str(image.shape):20s} | {match_count:3d}/{len(encoded_watermark)} ({accuracy:5.1f}%)")

    except Exception as e:
        print(f"✗ ERROR | {img_name:30s} | {str(e)}")
        results.append({
            'image': img_name,
            'error': str(e)
        })

print("="*80)
print(f"\nSummary:")
successful = [r for r in results if 'accuracy' in r and r['accuracy'] == 100.0]
failed = [r for r in results if 'accuracy' in r and r['accuracy'] < 100.0]
errors = [r for r in results if 'error' in r]

print(f"  100% accuracy: {len(successful)}/{len(results)}")
print(f"  < 100% accuracy: {len(failed)}/{len(results)}")
print(f"  Errors: {len(errors)}/{len(results)}")

if failed:
    print(f"\nFailed images:")
    for r in failed:
        print(f"  - {r['image']}: {r['accuracy']:.1f}% ({r['matches']}/{r['total']} bits)")

avg_accuracy = np.mean([r['accuracy'] for r in results if 'accuracy' in r])
print(f"\nAverage accuracy: {avg_accuracy:.1f}%")
