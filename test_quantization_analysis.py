#!/usr/bin/env python3
"""Analyze quantization effects on DWT coefficients"""

import numpy as np
from image_utils import load_image
from wavelet_transform import apply_dwt, apply_idwt

# Load image
IMAGE_PATH = "AlgoMachineLearningIsrael.png"
image = load_image(IMAGE_PATH)
print(f"Image shape: {image.shape}, dtype: {image.dtype}")
print(f"Image range: [{image.min()}, {image.max()}]")

# Apply DWT
coeffs = apply_dwt(image)
LL, (LH, HL, HH) = coeffs

print(f"\nDWT coefficient ranges:")
print(f"  LL: [{LL.min():.3f}, {LL.max():.3f}]")
print(f"  LH: [{LH.min():.3f}, {LH.max():.3f}]")
print(f"  HL: [{HL.min():.3f}, {HL.max():.3f}]")
print(f"  HH: [{HH.min():.3f}, {HH.max():.3f}]")

# Test: modify LH by small amount and see what happens after uint8 conversion
LH_modified = LH.copy()
test_position = (50, 100)
original_value = LH[test_position[0], test_position[1], 0]
small_change = 0.5
LH_modified[test_position[0], test_position[1], :] += small_change

print(f"\n=== Testing quantization at position {test_position} ===")
print(f"Original LH value (channel 0): {original_value:.6f}")
print(f"Modified LH value (channel 0): {LH_modified[test_position[0], test_position[1], 0]:.6f}")
print(f"Change: {small_change:.6f}")

# Apply IDWT
image_modified = apply_idwt((LL, (LH_modified, HL, HH)))
image_modified = image_modified[:image.shape[0], :image.shape[1]]

print(f"\nIDWT result dtype: {image_modified.dtype}")
print(f"IDWT result range: [{image_modified.min():.3f}, {image_modified.max():.3f}]")

# Convert to uint8 (what currently happens)
image_uint8 = image_modified.astype(np.uint8)
print(f"\nuint8 conversion range: [{image_uint8.min()}, {image_uint8.max()}]")

# Apply DWT again to see quantization effect
coeffs_recovered = apply_dwt(image_uint8)
_, (LH_recovered, _, _) = coeffs_recovered

recovered_value = LH_recovered[test_position[0], test_position[1], 0]
print(f"\nRecovered LH value (channel 0): {recovered_value:.6f}")
print(f"Original: {original_value:.6f}")
print(f"Modified: {LH_modified[test_position[0], test_position[1], 0]:.6f}")
print(f"Recovered: {recovered_value:.6f}")
print(f"Actual change after quantization: {recovered_value - original_value:.6f}")
print(f"Expected change: {small_change:.6f}")
print(f"Quantization error: {(recovered_value - original_value) - small_change:.6f}")

# Test different modification amounts
print(f"\n=== Testing Different Modification Amounts ===")
for test_change in [0.1, 0.5, 1.0, 2.0, 5.0, 10.0]:
    LH_test = LH.copy()
    LH_test[test_position[0], test_position[1], :] += test_change

    img_test = apply_idwt((LL, (LH_test, HL, HH)))
    img_test = img_test[:image.shape[0], :image.shape[1]].astype(np.uint8)

    coeffs_test = apply_dwt(img_test)
    _, (LH_test_recovered, _, _) = coeffs_test

    recovered_change = LH_test_recovered[test_position[0], test_position[1], 0] - original_value
    print(f"Expected: {test_change:6.2f} → Recovered: {recovered_change:6.2f} (error: {recovered_change - test_change:6.2f})")

# Analyze minimum detectable change
print(f"\n=== Finding Minimum Detectable Change ===")
for test_change in np.arange(0.0, 2.0, 0.1):
    LH_test = LH.copy()
    LH_test[test_position[0], test_position[1], :] += test_change

    img_test = apply_idwt((LL, (LH_test, HL, HH)))
    img_test = img_test[:image.shape[0], :image.shape[1]].astype(np.uint8)

    coeffs_test = apply_dwt(img_test)
    _, (LH_test_recovered, _, _) = coeffs_test

    recovered_change = LH_test_recovered[test_position[0], test_position[1], 0] - original_value
    if abs(recovered_change) > 0.01:  # Detectable threshold
        print(f"Minimum detectable change: ~{test_change:.2f}")
        print(f"  Actual recovered change: {recovered_change:.2f}")
        break
