#!/usr/bin/env python3
"""Analyze PN sequence distribution"""

import numpy as np
from spread_spectrum import generate_pn_sequence

# Generate a PN sequence
KEY = "test_key"
LENGTH = 150

pn = generate_pn_sequence(KEY, bit_index=0, length=LENGTH, bit_value=1)

print(f"PN sequence length: {len(pn)}")
print(f"PN norm (should be 1.0): {np.linalg.norm(pn):.6f}")
print(f"PN mean: {np.mean(pn):.6f}")
print(f"PN std: {np.std(pn):.6f}")
print(f"PN min: {np.min(pn):.6f}")
print(f"PN max: {np.max(pn):.6f}")

print(f"\nFirst 10 values: {pn[:10]}")
print(f"Last 10 values: {pn[-10:]}")

# Check distribution
hist, bins = np.histogram(pn, bins=20)
print(f"\nDistribution histogram:")
for i in range(len(hist)):
    bar = '#' * (hist[i] // 2)
    print(f"  [{bins[i]:6.3f}, {bins[i+1]:6.3f}): {hist[i]:3d} {bar}")

# Test minimum signal strength
print(f"\n=== Signal Strength Analysis ===")
for alpha in [1.0, 2.0, 3.0, 5.0, 10.0, 20.0, 30.0]:
    signal = alpha * pn
    print(f"Alpha={alpha:4.1f}: min={np.min(signal):7.3f}, max={np.max(signal):7.3f}, mean_abs={np.mean(np.abs(signal)):7.3f}")

print(f"\n=== Required Alpha for Min Signal ≥ 1.0 ===")
# Since PN is normalized, the minimum absolute value might be very small
min_pn_abs = np.min(np.abs(pn))
max_pn_abs = np.max(np.abs(pn))
mean_pn_abs = np.mean(np.abs(pn))

print(f"Min |PN|: {min_pn_abs:.6f}")
print(f"Max |PN|: {max_pn_abs:.6f}")
print(f"Mean |PN|: {mean_pn_abs:.6f}")

# For reliable detection, we want most signals to be > 1.0
alpha_for_mean_1 = 1.0 / mean_pn_abs
alpha_for_max_1 = 1.0 / max_pn_abs

print(f"\nAlpha for mean(|signal|) = 1.0: {alpha_for_mean_1:.2f}")
print(f"Alpha for max(|signal|) = 1.0: {alpha_for_max_1:.2f}")

# Recommended alpha: 2-3x the mean threshold for robustness
recommended_alpha = 3.0 * alpha_for_mean_1
print(f"Recommended alpha (3x safety margin): {recommended_alpha:.2f}")
