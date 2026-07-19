---
id: backend-002
title: Add synchronization patterns for geometric transforms
status: todo
priority: critical
tags:
- backend
dependencies:
- docs-001
assignee: developer
created: 2025-10-03T13:16:17.905748407Z
estimate: ~
complexity: 3
area: backend
---

# Add synchronization patterns for geometric transforms

## Context
After implementing image normalization (data-001), rotation attacks remain challenging. Synchronization patterns enable detection and correction of geometric transformations by embedding known reference patterns. This task implements advanced synchronization using template-based patterns or feature-based keypoints to recover from rotation, severe cropping, and combined geometric attacks.

**Current Status:** After data-001, expect ~50-60% robustness
**Expected Impact:** +10-15% additional robustness for rotation and complex geometric attacks
**Priority:** Lower than backend-001, backend-003, backend-004 - consider this an advanced enhancement

## Objectives
- Implement synchronization pattern embedding for geometric attack recovery
- Choose between template-based (simpler) or feature-based (more robust) approach
- Enable detection of rotation, scaling, and translation parameters
- Apply inverse transformation before watermark extraction
- Maintain backward compatibility with normalization-only approach

## Tasks
- [ ] Choose synchronization approach (template-based OR feature-based)
- [ ] Create `synchronization.py` module
- [ ] Implement sync pattern generation/embedding (template approach)
- [ ] OR implement SIFT/ORB keypoint-based synchronization (feature approach)
- [ ] Implement sync pattern detection in extraction
- [ ] Calculate geometric transformation parameters (rotation, scale, translation)
- [ ] Apply inverse transformation to align image before extraction
- [ ] Integrate with [gibraltar-stegano.py](../../../gibraltar-stegano.py)
- [ ] Test rotation attacks: 5°, 10°, 15°, 30°, 45°
- [ ] Test combined attacks: rotate + crop, rotate + resize

## Acceptance Criteria
✅ **Synchronization Pattern Embedding:**
- Known patterns embedded in image (4 corners or center regions)
- OR stable keypoints detected and used for watermark regions
- Patterns/keypoints survive moderate geometric transforms
- Minimal additional imperceptibility impact

✅ **Geometric Transform Recovery:**
- Detect embedded sync patterns in attacked image
- Estimate rotation angle (±2° accuracy)
- Estimate scale factor (±5% accuracy)
- Estimate translation (±10 pixels)
- Apply inverse transform before extraction

✅ **Robustness Improvement:**
- Rotation tests improve: 5°, 10°, 15° rotations pass
- Combined attacks improve: rotate+crop, rotate+resize
- Overall test pass rate increases by 10-15%
- Works in conjunction with normalization (data-001)

## Technical Notes

### Theory (from docs-001)
- Geometric attacks (rotation, cropping, scaling) break spatial alignment
- Synchronization patterns enable re-alignment before extraction
- Three main approaches:
  1. **Template/Sync Pattern Embedding** - Embed known patterns in corners/center
  2. **Feature-Based Synchronization** - Use SIFT/ORB keypoints for stable references
  3. **Image Normalization** - Transform to canonical form (data-001, already implemented)

### Approach Comparison

**Template-Based (Simpler, Recommended):**
- Embed 4 small known patterns in image corners
- Detect via template matching or correlation
- Calculate transformation from detected vs expected positions
- **Pros:** Simple, deterministic, well-studied
- **Cons:** Patterns may be lost in severe crops, adds slight imperceptibility cost

**Feature-Based (More Robust, Complex):**
- Detect SIFT/ORB keypoints in original image
- Embed watermark in regions around stable keypoints
- Re-detect keypoints in attacked image, match descriptors
- **Pros:** Very robust to geometric transforms, no explicit patterns
- **Cons:** Complex, non-deterministic, requires feature matching

**Current System (Normalization-Only):**
- Resize to fixed size eliminates scale variation
- Moment-based orientation provides limited rotation correction
- **Pros:** Simple, effective for scale
- **Cons:** Limited rotation invariance, fails on severe rotation

### Implementation Strategy (Template-Based - RECOMMENDED)

**1. Synchronization Module (synchronization.py):**
```python
import cv2
import numpy as np
from crypto_utils import secure_hash

def generate_sync_pattern(key, size=16):
    """
    Generate deterministic sync pattern from key

    Args:
        key: Secret key for pattern generation
        size: Pattern size (16x16 default)

    Returns:
        2D array: Binary sync pattern
    """
    seed_hash = secure_hash(f"{key}_sync_pattern")
    rng = np.random.RandomState(int(seed_hash[:8], 16))

    # Generate binary pattern (0 or 1)
    pattern = rng.randint(0, 2, size=(size, size))

    return pattern.astype(np.float32)

def embed_sync_patterns(image, key, alpha_sync=0.05):
    """
    Embed synchronization patterns in image corners

    Args:
        image: Input image (grayscale or single channel)
        key: Secret key
        alpha_sync: Embedding strength for sync patterns

    Returns:
        Image with embedded sync patterns
    """
    h, w = image.shape[:2]
    pattern = generate_sync_pattern(key, size=16)

    # Define corner positions (with margin)
    margin = 20
    positions = [
        (margin, margin),                      # Top-left
        (w - margin - 16, margin),            # Top-right
        (margin, h - margin - 16),            # Bottom-left
        (w - margin - 16, h - margin - 16)    # Bottom-right
    ]

    image_with_sync = image.copy()

    # Embed pattern at each corner
    for y, x in positions:
        if len(image.shape) == 2:  # Grayscale
            image_with_sync[y:y+16, x:x+16] += alpha_sync * pattern
        else:  # RGB: embed in all channels
            for c in range(image.shape[2]):
                image_with_sync[y:y+16, x:x+16, c] += alpha_sync * pattern

    return image_with_sync

def detect_sync_patterns(image, key, threshold=0.7):
    """
    Detect synchronization patterns using template matching

    Args:
        image: Potentially transformed image
        key: Secret key
        threshold: Correlation threshold for detection

    Returns:
        List of detected pattern centers, or None if not found
    """
    pattern = generate_sync_pattern(key, size=16)

    # Convert to grayscale if needed
    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
    else:
        gray = image.copy()

    # Template matching using normalized cross-correlation
    result = cv2.matchTemplate(gray.astype(np.float32), pattern, cv2.TM_CCOEFF_NORMED)

    # Find peaks above threshold
    locations = np.where(result >= threshold)
    detected_positions = list(zip(locations[1], locations[0]))  # (x, y) format

    if len(detected_positions) < 3:
        print(f"Warning: Only {len(detected_positions)} sync patterns detected")
        return None

    # Return top 4 detections
    correlations = [result[y, x] for x, y in detected_positions]
    top_indices = np.argsort(correlations)[-4:]
    top_positions = [detected_positions[i] for i in top_indices]

    return top_positions

def estimate_geometric_transform(detected_positions, original_positions):
    """
    Estimate rotation, scale, and translation from sync pattern positions

    Args:
        detected_positions: List of (x, y) tuples from attacked image
        original_positions: List of (x, y) tuples from original positions

    Returns:
        dict: {'rotation': angle_degrees, 'scale': factor, 'translation': (dx, dy)}
    """
    detected = np.array(detected_positions, dtype=np.float32)
    original = np.array(original_positions, dtype=np.float32)

    # Estimate affine transformation matrix
    # M = cv2.estimateAffine2D(detected, original)[0]
    # For simplicity, use partial affine (similarity transform)
    M = cv2.estimateAffinePartial2D(detected, original)[0]

    if M is None:
        return None

    # Extract rotation, scale, translation
    sx = np.sqrt(M[0, 0]**2 + M[1, 0]**2)
    rotation = np.degrees(np.arctan2(M[1, 0], M[0, 0]))
    translation = (M[0, 2], M[1, 2])

    return {
        'rotation': rotation,
        'scale': sx,
        'translation': translation,
        'matrix': M
    }

def apply_inverse_transform(image, transform):
    """
    Apply inverse geometric transform to align image

    Args:
        image: Transformed image
        transform: dict from estimate_geometric_transform

    Returns:
        Aligned image
    """
    M = transform['matrix']

    # Invert the transformation matrix
    M_inv = cv2.invertAffineTransform(M)

    # Apply inverse warp
    h, w = image.shape[:2]
    aligned = cv2.warpAffine(image, M_inv, (w, h),
                            flags=cv2.INTER_LANCZOS4)

    return aligned
```

**2. Modified Gibraltar-Stegano with Synchronization (gibraltar-stegano.py):**
```python
from synchronization import (embed_sync_patterns, detect_sync_patterns,
                             estimate_geometric_transform, apply_inverse_transform)

# Configuration
USE_SYNC_PATTERNS = True  # Feature flag

def embed_watermark(image_path, message, public_key, output_path, alpha=0.1):
    """Embed watermark with sync patterns"""
    # ... normalize image (from data-001) ...

    if USE_SYNC_PATTERNS:
        # Embed sync patterns before watermark embedding
        image_normalized = embed_sync_patterns(image_normalized, public_key, alpha_sync=0.05)

    # Embed watermark (spread spectrum from backend-001)
    watermarked_normalized = embed_watermark_internal(image_normalized, message,
                                                      public_key, alpha)

    # ... denormalize and save ...

def extract_watermark(image_path, public_key):
    """Extract watermark with geometric transform correction"""
    # Load and normalize watermarked image
    watermarked_image = load_image(image_path)
    watermarked_normalized = normalize_image(watermarked_image, target_size=TARGET_SIZE)

    if USE_SYNC_PATTERNS:
        # Detect sync patterns
        h, w = watermarked_normalized.shape[:2]
        margin = 20
        original_positions = [
            (margin, margin),
            (w - margin - 16, margin),
            (margin, h - margin - 16),
            (w - margin - 16, h - margin - 16)
        ]

        detected_positions = detect_sync_patterns(watermarked_normalized, public_key)

        if detected_positions is not None:
            # Estimate and apply inverse transform
            transform = estimate_geometric_transform(detected_positions, original_positions)

            if transform is not None:
                print(f"Detected geometric transform: "
                      f"rotation={transform['rotation']:.2f}°, "
                      f"scale={transform['scale']:.3f}")

                # Align image before extraction
                watermarked_normalized = apply_inverse_transform(watermarked_normalized, transform)
            else:
                print("Warning: Could not estimate geometric transform")
        else:
            print("Warning: Sync patterns not detected, proceeding without alignment")

    # Extract watermark from (potentially aligned) image
    extracted_message = extract_watermark_internal(watermarked_normalized, public_key)

    return extracted_message
```

### Files to Modify
- **New:** [synchronization.py](../../../synchronization.py) - Sync pattern generation and detection
- **Modify:** [gibraltar-stegano.py](../../../gibraltar-stegano.py) - Integrate sync pattern embedding/detection
- **Modify:** [embedding.py](../../../embedding.py) - May need helper for sync pattern embedding

### Dependencies
- cv2 (opencv-python, already in use)
- numpy (already in requirements.txt)

### Configuration Options
- `USE_SYNC_PATTERNS`: Feature flag (True/False)
- `alpha_sync`: Sync pattern embedding strength (0.05 default, very subtle)
- `pattern_size`: Sync pattern dimensions (16x16 default)
- `detection_threshold`: Correlation threshold for pattern detection (0.7 default)

### Expected Results
- **5° rotation:** Should PASS with sync patterns
- **10° rotation:** Should PASS
- **15° rotation:** Should PASS (maybe)
- **30° rotation:** May fail (DWT not rotation-invariant at large angles)
- **Rotate + Crop:** Should improve
- **Rotate + Resize:** Should improve (combined with normalization)

### Alternative: Feature-Based (SIFT/ORB) - Advanced
If template-based doesn't provide sufficient robustness, consider:
- Detect SIFT keypoints in original image
- Embed watermark in local regions around stable keypoints
- Re-detect and match keypoints in attacked image
- Extract watermark from matched regions
- **Complexity:** High, requires descriptor matching, RANSAC
- **Robustness:** Very high for geometric transforms

### Priority Note
This task is lower priority than backend-001, 003, 004 because:
1. Image normalization (data-001) already handles scale attacks well
2. Rotation attacks are less common in practice
3. DWT itself has limited rotation invariance
4. Implementation complexity is higher
5. Expected improvement is smaller (10-15% vs 25-35% for spread spectrum)

**Recommendation:** Implement backend-001, 003, 004, data-001 first. Only add this if:
- Rotation attacks are critical for your use case
- You've already achieved 70%+ robustness with other techniques
- You have time for advanced enhancements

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