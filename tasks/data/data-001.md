---
id: data-001
title: Add image normalization for resize resilience
status: todo
priority: high
tags:
- data
dependencies:
- backend-001
assignee: developer
created: 2025-10-03T13:16:27.914929147Z
estimate: ~
complexity: 3
area: data
---

# Add image normalization for resize resilience

## Context
Geometric attacks (resize, rotation, cropping) break spatial alignment between embedding and extraction, causing watermark recovery to fail. Image normalization transforms images to a canonical form before both embedding and extraction, providing invariance to scaling and partial rotation resistance. This is critical for surviving resize and crop attacks.

**Current Status:** 21.4% robustness (3/14 tests passing), fails all resize/crop/rotation tests
**Expected Impact:** +30-40% robustness against geometric attacks
**Dependency:** Works best with backend-001 (spread spectrum) for distributed watermark

## Objectives
- Add image normalization preprocessing to embedding and extraction pipelines
- Normalize images to fixed size (512x512) before processing
- Implement optional histogram equalization for lighting invariance
- Add orientation normalization using image moments (optional)
- Ensure backward compatibility with existing watermarked images

## Tasks
- [ ] Create `image_normalization.py` module
- [ ] Implement `normalize_image(image, target_size)` function
- [ ] Add resize with high-quality interpolation (LANCZOS)
- [ ] Implement histogram equalization (optional feature flag)
- [ ] Add orientation correction using moments (optional)
- [ ] Modify [gibraltar-stegano.py](../../../gibraltar-stegano.py) to normalize before embed
- [ ] Modify [gibraltar-stegano.py](../../../gibraltar-stegano.py) to normalize before extract
- [ ] Test with `python test_robustness_ffmpeg.py`
- [ ] Verify resize tests pass (scale 0.5x, 0.75x, 1.5x, 2.0x)

## Acceptance Criteria
✅ **Normalization Implementation:**
- Images resized to fixed target_size (512x512 default)
- High-quality interpolation (cv2.INTER_LANCZOS4)
- Normalization applied before embedding AND extraction
- Optional histogram equalization for lighting invariance

✅ **Backward Compatibility:**
- Feature flag to enable/disable normalization
- Works with spread spectrum distribution (backend-001)
- Existing test images can be re-watermarked

✅ **Robustness Improvement:**
- Resize tests pass (0.5x, 0.75x, 1.5x, 2.0x scaling)
- Crop tests improve (center crop, random crop)
- Rotation tests may improve slightly (limited by DWT)
- Overall test pass rate increases by at least 25%

## Technical Notes

### Theory (from docs-001)
- Geometric attacks (rotation, cropping, scaling) break spatial alignment
- Normalization to canonical coordinate system provides invariance
- Scale-invariant approaches transform images to fixed size before processing
- Resize to fixed dimensions eliminates scale variation
- Histogram equalization can provide lighting invariance
- Moment-based orientation normalization can help with rotation (limited effectiveness)

### Normalization Strategy

**Key Insight:** If both embedding and extraction work on normalized images, scale becomes irrelevant.

**Embedding Pipeline:**
```
Original Image → Normalize → Embed Watermark → Denormalize → Watermarked Image
```

**Extraction Pipeline:**
```
Watermarked Image → Normalize → Extract Watermark → Decode Message
```

**Critical:** The normalization must be deterministic and reversible (at least approximately).

### Implementation Strategy

**1. Image Normalization Module (image_normalization.py):**
```python
import cv2
import numpy as np

def normalize_image(image, target_size=(512, 512), equalize_hist=False, orient_correction=False):
    """
    Normalize image to canonical form

    Args:
        image: Input image (grayscale or RGB)
        target_size: Target dimensions (width, height)
        equalize_hist: Apply histogram equalization for lighting invariance
        orient_correction: Apply orientation normalization using moments

    Returns:
        Normalized image
    """
    # 1. Resize to fixed size with high-quality interpolation
    normalized = cv2.resize(image, target_size, interpolation=cv2.INTER_LANCZOS4)

    # 2. Optional: Histogram equalization for lighting invariance
    if equalize_hist:
        if len(normalized.shape) == 2:  # Grayscale
            normalized = cv2.equalizeHist(normalized)
        else:  # RGB: equalize in YCrCb space
            ycrcb = cv2.cvtColor(normalized, cv2.COLOR_RGB2YCrCb)
            ycrcb[:,:,0] = cv2.equalizeHist(ycrcb[:,:,0])
            normalized = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2RGB)

    # 3. Optional: Orientation normalization using image moments
    if orient_correction:
        normalized = normalize_orientation(normalized)

    return normalized

def normalize_orientation(image):
    """
    Normalize image orientation using image moments

    Note: This provides limited rotation invariance. For strong rotation
    attacks, more sophisticated synchronization is needed (backend-002).
    """
    # Convert to grayscale if needed
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    else:
        gray = image.copy()

    # Calculate image moments
    moments = cv2.moments(gray)

    # Calculate orientation angle
    if moments['mu20'] != moments['mu02']:
        angle = 0.5 * np.arctan2(2 * moments['mu11'],
                                  moments['mu20'] - moments['mu02'])
        angle_deg = np.degrees(angle)
    else:
        angle_deg = 0

    # Rotate to canonical orientation
    h, w = image.shape[:2]
    center = (w / 2, h / 2)
    rotation_matrix = cv2.getRotationMatrix2D(center, angle_deg, 1.0)

    if len(image.shape) == 3:
        rotated = cv2.warpAffine(image, rotation_matrix, (w, h))
    else:
        rotated = cv2.warpAffine(image, rotation_matrix, (w, h))

    return rotated

def denormalize_image(normalized_image, original_size):
    """
    Resize back to original dimensions

    Args:
        normalized_image: Watermarked normalized image
        original_size: Original (width, height)

    Returns:
        Image resized to original dimensions
    """
    return cv2.resize(normalized_image, original_size, interpolation=cv2.INTER_LANCZOS4)
```

**2. Modified Gibraltar-Stegano Main (gibraltar-stegano.py):**
```python
from image_normalization import normalize_image, denormalize_image

# Configuration
USE_NORMALIZATION = True
TARGET_SIZE = (512, 512)

def embed_watermark(image_path, message, public_key, output_path, alpha=0.1):
    """Embed watermark with optional normalization"""
    # Load image
    image = load_image(image_path)
    original_size = (image.shape[1], image.shape[0])  # (width, height)

    if USE_NORMALIZATION:
        # Normalize before embedding
        image_normalized = normalize_image(image, target_size=TARGET_SIZE,
                                          equalize_hist=False,
                                          orient_correction=False)

        # Embed watermark in normalized image
        watermarked_normalized = embed_watermark_internal(image_normalized, message,
                                                          public_key, alpha)

        # Denormalize to original size
        watermarked_image = denormalize_image(watermarked_normalized, original_size)
    else:
        # Original behavior: embed directly
        watermarked_image = embed_watermark_internal(image, message, public_key, alpha)

    # Save watermarked image
    save_image(output_path, watermarked_image)

def extract_watermark(image_path, public_key):
    """Extract watermark with optional normalization"""
    # Load watermarked image
    watermarked_image = load_image(image_path)

    if USE_NORMALIZATION:
        # Normalize before extraction (same as embedding)
        watermarked_normalized = normalize_image(watermarked_image,
                                                 target_size=TARGET_SIZE,
                                                 equalize_hist=False,
                                                 orient_correction=False)

        # Extract from normalized image
        extracted_message = extract_watermark_internal(watermarked_normalized, public_key)
    else:
        # Original behavior: extract directly
        extracted_message = extract_watermark_internal(watermarked_image, public_key)

    return extracted_message
```

### Files to Modify
- **New:** [image_normalization.py](../../../image_normalization.py) - Normalization utilities
- **Modify:** [gibraltar-stegano.py](../../../gibraltar-stegano.py) - Add normalization to embed/extract pipelines
- **Modify:** [image_utils.py](../../../image_utils.py) - May need to update load/save functions

### Dependencies
- cv2 (opencv-python, already in use for some operations)
- numpy (already in requirements.txt)

### Configuration Options
- `USE_NORMALIZATION`: Feature flag (True/False)
- `TARGET_SIZE`: Fixed dimensions for normalization (512x512 default)
- `EQUALIZE_HIST`: Enable histogram equalization (False default)
- `ORIENT_CORRECTION`: Enable orientation normalization (False default, experimental)

### Expected Results (Resize Tests)
- **Scale 0.5x** (downsize): Should PASS (normalized to same size)
- **Scale 0.75x**: Should PASS
- **Scale 1.5x** (upsize): Should PASS
- **Scale 2.0x**: Should PASS
- **Center crop 50%**: Should improve significantly
- **Random crop:** May still fail if watermark too localized (spread spectrum helps)

### Trade-offs
**Pros:**
- Simple and effective for scale invariance
- Works well with spread spectrum distribution
- Deterministic and reproducible

**Cons:**
- Quality loss from double resize (original → normalized → back)
- Fixed target size may not suit all applications
- Limited rotation invariance (moments-based correction not robust)
- Extreme crops may still fail if watermark not well-distributed

### Future Enhancements (backend-002)
For stronger geometric robustness, consider:
- SIFT/ORB keypoint-based synchronization
- Embedded synchronization patterns
- Fourier-Mellin transform for rotation/scale invariance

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