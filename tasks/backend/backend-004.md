---
id: backend-004
title: Implement adaptive alpha with perceptual masking
status: todo
priority: high
tags:
- backend
dependencies:
- backend-001
assignee: developer
created: 2025-10-03T13:16:25.175032142Z
estimate: ~
complexity: 3
area: backend
---

# Implement adaptive alpha with perceptual masking

## Context
Current implementation uses fixed alpha=0.1 across all image regions. This is suboptimal - smooth areas show visible artifacts while textured areas could support stronger watermarks. Just Noticeable Difference (JND) models enable adaptive alpha based on human visual perception, allowing stronger embedding in high-texture regions and weaker in smooth regions. This optimizes the robustness-imperceptibility tradeoff.

**Current Status:** 21.4% robustness (3/14 tests passing)
**Expected Impact:** +10-20% robustness improvement while maintaining imperceptibility
**Dependency:** Requires backend-001 (spread spectrum) for maximum effectiveness

## Objectives
- Implement JND (Just Noticeable Difference) calculation for image blocks
- Replace fixed alpha with adaptive alpha based on local image characteristics
- Consider Luminance Adaptation (LA) and Contrast Masking (CM) factors
- Enable stronger watermark embedding in textured regions
- Maintain imperceptibility in smooth regions

## Tasks
- [ ] Create `perceptual_masking.py` module with JND calculation
- [ ] Implement `calculate_jnd_map(image_block)` function
- [ ] Add luminance adaptation factor calculation
- [ ] Add contrast masking (edge detection) factor calculation
- [ ] Modify [embedding.py](../../../embedding.py) to use adaptive alpha
- [ ] Update alpha calculation: `alpha_adaptive = base_alpha * (1 + scale * jnd)`
- [ ] Test imperceptibility with SSIM metrics
- [ ] Test robustness improvement with `python test_robustness_ffmpeg.py`

## Acceptance Criteria
✅ **JND Calculation:**
- Luminance adaptation: `jnd_la = (luminance / 128)^0.5`
- Contrast masking: `jnd_cm = mean(max(|grad_x|, |grad_y|)) / 255`
- Combined JND: `jnd = jnd_la * (1 + jnd_cm)`
- Per-block or per-coefficient calculation

✅ **Adaptive Alpha Embedding:**
- Alpha varies by image region based on JND
- Textured regions use 2-3x higher alpha than smooth regions
- Overall SSIM remains > 0.95
- No visible artifacts in smooth regions

✅ **Robustness Improvement:**
- Tests show improvement on compression attacks (JPEG)
- Tests show improvement on noise attacks (Gaussian, S&P)
- Overall test pass rate increases by at least 10%
- Imperceptibility maintained (visual quality unchanged)

## Technical Notes

### Theory (from docs-001)
- Just Noticeable Difference (JND): Minimum distortion detectable by human vision
- JND varies by image region based on texture, edges, luminance
- Adaptive alpha: Embed stronger watermarks in high-texture areas, weaker in smooth areas
- Key factors: Contrast Sensitivity (CS), Luminance Adaptation (LA), Contrast Masking (CM)
- Fixed alpha (current: 0.1) is suboptimal
- JND models enable optimal robustness-imperceptibility tradeoff
- Block-based JND calculation allows per-block alpha adaptation
- Wavelet domain JND models are particularly effective

### JND Components

**1. Luminance Adaptation (LA):**
- Darker/brighter regions mask distortions better than mid-tones
- Formula: `JND_LA = (luminance / 128.0) ** 0.5`
- Range: ~0.0 (black) to ~1.41 (white)

**2. Contrast Masking (CM):**
- High-contrast edges/textures mask distortions better
- Formula: `JND_CM = mean(max(|grad_x|, |grad_y|)) / 255.0`
- Uses gradient magnitude as proxy for texture complexity

**3. Combined JND:**
- Multiplicative combination: `JND = JND_LA * (1 + JND_CM)`
- Higher JND → can use higher alpha
- Lower JND → must use lower alpha

### Implementation Strategy

**1. Perceptual Masking Module (perceptual_masking.py):**
```python
import numpy as np

def calculate_jnd_map(image_block):
    """
    Calculate Just Noticeable Difference for image block

    Args:
        image_block: 2D numpy array of image pixels (grayscale or single channel)

    Returns:
        float: JND value indicating masking capability (higher = more masking)
    """
    # Luminance adaptation
    luminance = np.mean(image_block)
    jnd_la = (luminance / 128.0) ** 0.5

    # Contrast masking (edge detection via gradient)
    grad_y, grad_x = np.gradient(image_block.astype(float))
    contrast = np.mean(np.maximum(np.abs(grad_x), np.abs(grad_y)))
    jnd_cm = contrast / 255.0

    # Combined JND
    jnd = jnd_la * (1 + jnd_cm)

    return jnd

def calculate_jnd_for_coefficients(coeffs, block_size=8):
    """
    Calculate JND map for DWT coefficients

    Args:
        coeffs: 2D array of DWT coefficients
        block_size: Size of blocks for local JND calculation

    Returns:
        2D array: JND values for each coefficient position
    """
    h, w = coeffs.shape
    jnd_map = np.zeros_like(coeffs)

    # Process in blocks
    for i in range(0, h, block_size):
        for j in range(0, w, block_size):
            block = coeffs[i:i+block_size, j:j+block_size]
            jnd_value = calculate_jnd_map(block)
            jnd_map[i:i+block_size, j:j+block_size] = jnd_value

    return jnd_map

def adaptive_alpha(base_alpha, jnd_value, scale_factor=2.0):
    """
    Calculate adaptive alpha based on JND

    Args:
        base_alpha: Base embedding strength (e.g., 0.1)
        jnd_value: JND masking value
        scale_factor: How much to scale alpha by JND (default 2.0)

    Returns:
        float: Adapted alpha value
    """
    return base_alpha * (1 + scale_factor * jnd_value)
```

**2. Modified Embedding (embedding.py):**
```python
from perceptual_masking import calculate_jnd_for_coefficients, adaptive_alpha

def embed_watermark_adaptive(image, watermark_bits, public_key, base_alpha=0.1):
    """Embed watermark with adaptive alpha based on JND"""

    # Apply DWT
    coeffs = pywt.dwt2(image, 'haar')
    cA, (cH, cV, cD) = coeffs

    # Calculate JND maps for LH and HL subbands
    jnd_map_LH = calculate_jnd_for_coefficients(cH, block_size=8)
    jnd_map_HL = calculate_jnd_for_coefficients(cV, block_size=8)

    # Embed with spread spectrum (from backend-001)
    num_positions_per_bit = 50

    for bit_idx, bit in enumerate(watermark_bits):
        # Generate PN sequence
        pn_seq = generate_pn_sequence(public_key, bit_idx, num_positions_per_bit, bit)

        # Select positions
        positions = select_spread_positions(cH.shape, num_positions_per_bit, public_key, bit_idx)

        # Embed with adaptive alpha at each position
        for i, pos in enumerate(positions):
            # Get local JND value
            jnd_LH = jnd_map_LH[pos]
            jnd_HL = jnd_map_HL[pos]

            # Calculate adaptive alpha
            alpha_LH = adaptive_alpha(base_alpha, jnd_LH, scale_factor=2.0)
            alpha_HL = adaptive_alpha(base_alpha, jnd_HL, scale_factor=2.0)

            # Embed with adaptive strength
            cH[pos] += alpha_LH * pn_seq[i]
            cV[pos] += alpha_HL * pn_seq[i]

    # Reconstruct image
    watermarked_image = pywt.idwt2((cA, (cH, cV, cD)), 'haar')

    return watermarked_image
```

**3. Visualization Helper:**
```python
import matplotlib.pyplot as plt

def visualize_jnd_map(image, jnd_map):
    """Visualize JND map overlaid on image"""
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))

    axes[0].imshow(image, cmap='gray')
    axes[0].set_title('Original Image')
    axes[0].axis('off')

    axes[1].imshow(jnd_map, cmap='hot')
    axes[1].set_title('JND Map (Red = High Masking)')
    axes[1].axis('off')

    # Show where strong watermarking will occur
    alpha_map = 0.1 * (1 + 2.0 * jnd_map)
    axes[2].imshow(alpha_map, cmap='hot')
    axes[2].set_title('Adaptive Alpha Map')
    axes[2].axis('off')

    plt.tight_layout()
    plt.show()
```

### Files to Modify
- **New:** [perceptual_masking.py](../../../perceptual_masking.py) - JND calculation and adaptive alpha
- **Modify:** [embedding.py](../../../embedding.py) - Use adaptive alpha instead of fixed alpha
- **Optional:** Add JND visualization to [stegnoguard_test.ipynb](../../../stegnoguard_test.ipynb)

### Dependencies
- numpy (already in requirements.txt)
- scipy (optional, for more advanced gradient calculations)

### Tuning Parameters
- `base_alpha`: Base embedding strength (start with 0.1)
- `scale_factor`: How much to amplify by JND (try 1.0-3.0)
- `block_size`: Size of blocks for JND calculation (8x8 or 16x16)

### Expected Results
- **Smooth sky/water:** alpha ≈ 0.05-0.10 (low JND)
- **Textured grass/foliage:** alpha ≈ 0.20-0.30 (high JND)
- **Edges/patterns:** alpha ≈ 0.15-0.25 (medium-high JND)
- **Overall SSIM:** Should remain > 0.95
- **Robustness:** Should improve by 10-20% due to stronger embedding where perceptually masked

## Testing
- [ ] Write unit tests for new functionality
- [ ] Write integration tests if applicable
- [ ] Ensure all tests pass before marking task complete
- [ ] Consider edge cases and error conditions

## Version Control
- [ ] Commit changes incrementally with clear messages
- [ ] Use descriptive commit messages that explain the "why"
- [ ] Consider creating a feature branch for complex changes
- [ ] Review changes before committing

## Updates
- 2025-10-03: Task created