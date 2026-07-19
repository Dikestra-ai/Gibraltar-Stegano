#!/usr/bin/env python3
"""
Robustness Test Script for Gibraltar-Stegano
Tests watermark resilience "like a scratched disk" - still readable after damage
Uses ffmpeg for realistic image transformations: resize, crop, rotate, compression
"""

import os
import subprocess
from image_utils import load_image, save_image
from watermark_generator import generate_watermark, apply_error_correction, extract_message
from embedding import embed_watermark
from extraction import extract_watermark
from crypto_utils import secure_hash


def embed_watermark_to_file(input_path, output_path, message, public_key):
    """Embed watermark into image file"""
    print(f"Embedding watermark into {input_path}...")

    # Load image
    original_image = load_image(input_path)

    # Generate watermark
    seed = int(secure_hash(public_key)[:8], 16)
    watermark_size = len(message) * 8
    watermark = generate_watermark(seed, message, watermark_size)
    encoded_watermark = apply_error_correction(watermark)

    # Embed watermark with spread spectrum
    watermarked_image = embed_watermark(original_image, encoded_watermark, key=public_key)

    # Save watermarked image
    save_image(watermarked_image, output_path)
    print(f"✓ Watermarked image saved to {output_path}")

    return seed, len(encoded_watermark), public_key  # Return public_key for extraction


def extract_watermark_from_file(image_path, seed, watermark_length, message, public_key):
    """Extract and decode watermark from image file"""
    # Load image
    image = load_image(image_path)

    # Extract watermark with spread spectrum
    extracted_watermark = extract_watermark(image, watermark_length, key=public_key)

    # Decode message
    decoded_message = extract_message(extracted_watermark, seed)

    return decoded_message


def test_ffmpeg_transform(watermarked_path, output_path, transform_name, ffmpeg_args):
    """Apply ffmpeg transformation and test watermark extraction"""
    print(f"\n{'='*60}")
    print(f"Testing: {transform_name}")
    print(f"{'='*60}")

    # Build ffmpeg command
    cmd = [
        'ffmpeg', '-y', '-i', watermarked_path
    ] + ffmpeg_args + [output_path]

    print(f"Running: {' '.join(cmd)}")

    try:
        # Run ffmpeg
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            print(f"✗ FFmpeg error: {result.stderr}")
            return False

        print(f"✓ Transformed image saved to {output_path}")
        return True

    except subprocess.TimeoutExpired:
        print(f"✗ FFmpeg command timed out")
        return False
    except Exception as e:
        print(f"✗ Error running ffmpeg: {e}")
        return False


def run_robustness_tests(input_image, message, public_key):
    """Run comprehensive robustness tests"""

    # Embed watermark
    watermarked_path = "test_watermarked.png"
    seed, watermark_length, key = embed_watermark_to_file(input_image, watermarked_path, message, public_key)

    print(f"\nOriginal message: '{message}'")
    print(f"Watermark seed: {seed}")
    print(f"Encoded watermark length: {watermark_length}")

    # Test 1: Baseline (no transformation)
    print(f"\n{'='*60}")
    print("Test 1: Baseline (no transformation)")
    print(f"{'='*60}")
    decoded = extract_watermark_from_file(watermarked_path, seed, watermark_length, message, key)
    success = decoded == message
    print(f"Decoded: '{decoded}'")
    print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")

    # Define test transformations
    tests = [
        # Test 2: Resize to 50%
        {
            'name': 'Resize to 50%',
            'output': 'test_resized_50.png',
            'args': ['-vf', 'scale=iw*0.5:ih*0.5']
        },

        # Test 3: Resize to 150%
        {
            'name': 'Resize to 150%',
            'output': 'test_resized_150.png',
            'args': ['-vf', 'scale=iw*1.5:ih*1.5']
        },

        # Test 4: Crop 10% from all sides
        {
            'name': 'Crop 10% from all sides',
            'output': 'test_cropped.png',
            'args': ['-vf', 'crop=iw*0.8:ih*0.8']
        },

        # Test 5: Rotate 5 degrees
        {
            'name': 'Rotate 5 degrees',
            'output': 'test_rotated_5.png',
            'args': ['-vf', 'rotate=5*PI/180:fillcolor=white']
        },

        # Test 6: Rotate 45 degrees
        {
            'name': 'Rotate 45 degrees',
            'output': 'test_rotated_45.png',
            'args': ['-vf', 'rotate=45*PI/180:fillcolor=white']
        },

        # Test 7: JPEG compression (quality 50)
        {
            'name': 'JPEG compression (quality 50)',
            'output': 'test_jpeg_q50.jpg',
            'args': ['-q:v', '10']  # Lower is better in ffmpeg, 2-31 range
        },

        # Test 8: JPEG compression (quality 20)
        {
            'name': 'JPEG compression (quality 20)',
            'output': 'test_jpeg_q20.jpg',
            'args': ['-q:v', '20']
        },

        # Test 9: Gaussian blur
        {
            'name': 'Gaussian blur (sigma=2)',
            'output': 'test_blurred.png',
            'args': ['-vf', 'gblur=sigma=2']
        },

        # Test 10: Brightness adjustment
        {
            'name': 'Brightness +20%',
            'output': 'test_brightness.png',
            'args': ['-vf', 'eq=brightness=0.2']
        },

        # Test 11: Contrast adjustment
        {
            'name': 'Contrast +50%',
            'output': 'test_contrast.png',
            'args': ['-vf', 'eq=contrast=1.5']
        },

        # Test 12: Combined: resize + crop + JPEG
        {
            'name': 'Combined: resize 75% + crop + JPEG',
            'output': 'test_combined.jpg',
            'args': ['-vf', 'scale=iw*0.75:ih*0.75,crop=iw*0.9:ih*0.9', '-q:v', '15']
        },

        # Test 13: Sharpening
        {
            'name': 'Sharpen',
            'output': 'test_sharpened.png',
            'args': ['-vf', 'unsharp=5:5:1.0:5:5:0.0']
        },

        # Test 14: Noise addition
        {
            'name': 'Add noise',
            'output': 'test_noisy.png',
            'args': ['-vf', 'noise=alls=20:allf=t+u']
        },
    ]

    # Run all tests
    results = []
    for i, test in enumerate(tests, 2):
        if test_ffmpeg_transform(watermarked_path, test['output'], test['name'], test['args']):
            try:
                decoded = extract_watermark_from_file(test['output'], seed, watermark_length, message, key)
                success = decoded == message
                print(f"Decoded: '{decoded}'")
                print(f"Result: {'✓ PASS' if success else '✗ FAIL'}")
                results.append({'test': test['name'], 'passed': success, 'decoded': decoded})
            except Exception as e:
                print(f"✗ FAIL - Extraction error: {e}")
                results.append({'test': test['name'], 'passed': False, 'decoded': 'ERROR'})
        else:
            results.append({'test': test['name'], 'passed': False, 'decoded': 'N/A'})

    # Summary
    print(f"\n{'='*60}")
    print("SUMMARY")
    print(f"{'='*60}")
    passed = sum(1 for r in results if r['passed'])
    total = len(results) + 1  # +1 for baseline
    baseline_passed = decoded == message

    print(f"\nBaseline: {'✓ PASS' if baseline_passed else '✗ FAIL'}")
    print(f"\nTransformation Tests: {passed}/{len(results)} passed\n")

    for i, result in enumerate(results, 1):
        status = '✓' if result['passed'] else '✗'
        print(f"{status} {result['test']}: '{result['decoded']}'")

    overall_passed = passed + (1 if baseline_passed else 0)
    print(f"\n{'='*60}")
    print(f"OVERALL: {overall_passed}/{total} tests passed ({overall_passed/total*100:.1f}%)")
    print(f"{'='*60}")

    # Cleanup watermarked test file
    if os.path.exists(watermarked_path):
        os.remove(watermarked_path)


if __name__ == "__main__":
    # Test configuration
    INPUT_IMAGE = "AlgoMachineLearningIsrael.png"
    MESSAGE = "SECRET"
    PUBLIC_KEY = "public_key_123"

    print("Gibraltar-Stegano Robustness Test Suite")
    print("Testing 'scratched disk' resilience with ffmpeg transformations\n")

    if not os.path.exists(INPUT_IMAGE):
        print(f"Error: Input image '{INPUT_IMAGE}' not found")
        exit(1)

    run_robustness_tests(INPUT_IMAGE, MESSAGE, PUBLIC_KEY)
