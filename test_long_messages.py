#!/usr/bin/env python3
"""Test spread spectrum with various message lengths"""

import numpy as np
from image_utils import load_image
from watermark_generator import generate_watermark, apply_error_correction, extract_message
from embedding import embed_watermark
from extraction import extract_watermark
from crypto_utils import secure_hash

PUBLIC_KEY = "public_key_123"
IMAGE_PATH = "test_images/nature_1080p.jpg"

# Test messages of increasing length
test_messages = [
    "A",                                    # 1 char = 8 bits → 16 with EC
    "SECRET",                               # 6 chars = 48 bits → 96 with EC
    "Gibraltar-Stegano2025",                     # 16 chars = 128 bits → 256 with EC
    "The quick brown fox jumps over",       # 32 chars = 256 bits → 512 with EC
    "Lorem ipsum dolor sit amet, consectetur adipiscing elit. Sed do eiusmod tempor incididunt.",  # ~90 chars = 720 bits → 1440 with EC
]

print("Testing spread spectrum with various message lengths\n")
print("="*80)

image = load_image(IMAGE_PATH)
print(f"Test image: {IMAGE_PATH}")
print(f"Image shape: {image.shape}\n")

# Calculate available capacity
from wavelet_transform import apply_dwt
coeffs = apply_dwt(image)
_, (LH, _, _) = coeffs
total_positions = LH.shape[0] * LH.shape[1]
positions_per_bit = 150
max_bits = total_positions // positions_per_bit
max_chars = max_bits // (8 * 2)  # 8 bits per char, 2x for error correction

print(f"DWT LH subband shape: {LH.shape[:2]}")
print(f"Total available positions: {total_positions}")
print(f"Positions per bit: {positions_per_bit}")
print(f"Maximum capacity: {max_bits} bits ({max_chars} characters with error correction)")
print("="*80)

results = []

for msg in test_messages:
    seed = int(secure_hash(PUBLIC_KEY)[:8], 16)
    watermark_size = len(msg) * 8

    # Check if message fits
    encoded_size = watermark_size * 2  # Error correction doubles size
    required_positions = encoded_size * positions_per_bit

    if required_positions > total_positions:
        print(f"\n❌ SKIP | '{msg[:30]}...' ({len(msg)} chars)")
        print(f"   Required: {required_positions} positions, Available: {total_positions}")
        results.append({
            'message': msg,
            'length': len(msg),
            'status': 'TOO_LONG',
            'accuracy': 0
        })
        continue

    # Generate watermark
    watermark = generate_watermark(seed, msg, watermark_size)
    encoded_watermark = apply_error_correction(watermark)

    # Embed
    watermarked = embed_watermark(image, encoded_watermark, key=PUBLIC_KEY, use_spread_spectrum=True)

    # Extract
    extracted = extract_watermark(watermarked, len(encoded_watermark), key=PUBLIC_KEY, use_spread_spectrum=True)

    # Compare
    match_count = np.sum(extracted == encoded_watermark)
    accuracy = match_count / len(encoded_watermark) * 100

    # Decode
    decoded = extract_message(extracted, seed)
    success = decoded == msg

    results.append({
        'message': msg,
        'length': len(msg),
        'bits': len(encoded_watermark),
        'accuracy': accuracy,
        'match_count': match_count,
        'total': len(encoded_watermark),
        'decoded': decoded,
        'success': success
    })

    status = "✓ PASS" if success else "✗ FAIL"
    msg_display = msg if len(msg) <= 30 else msg[:27] + "..."
    print(f"\n{status} | '{msg_display}' ({len(msg)} chars = {len(encoded_watermark)} bits)")
    print(f"   Accuracy: {match_count}/{len(encoded_watermark)} ({accuracy:.1f}%)")
    print(f"   Decoded:  '{decoded[:50]}{'...' if len(decoded) > 50 else ''}'")

print("\n" + "="*80)
print("SUMMARY")
print("="*80)

successful = [r for r in results if r.get('success', False)]
failed = [r for r in results if 'success' in r and not r['success']]
skipped = [r for r in results if r.get('status') == 'TOO_LONG']

print(f"✓ Success: {len(successful)}/{len(results)}")
print(f"✗ Failed:  {len(failed)}/{len(results)}")
print(f"⊘ Skipped: {len(skipped)}/{len(results)} (message too long)")

if successful:
    print(f"\nLongest successful message: {max(successful, key=lambda x: x['length'])['length']} characters")
    avg_accuracy = np.mean([r['accuracy'] for r in successful])
    print(f"Average accuracy: {avg_accuracy:.1f}%")

if failed:
    print(f"\nFailed messages:")
    for r in failed:
        print(f"  - {r['length']} chars: {r['accuracy']:.1f}% accuracy")
