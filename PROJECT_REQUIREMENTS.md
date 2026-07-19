# Gibraltar-Stegano - Project Requirements Summary

**Date:** 2025-10-05
**Status:** Active Development
**Current Robustness:** 35.7% (spread spectrum baseline), 21.4% (DWT baseline)

---

## Core Requirements Overview

### Backend Implementation Tasks

#### 1. Spread Spectrum Watermark Distribution (backend-001)
**Priority:** Critical
**Status:** Baseline complete, failed robustness testing
**Expected Impact:** +25-35% robustness improvement
**Current Result:** 35.7% (5/14 tests passing)

**Objectives:**
- Replace sequential bit placement with PN-sequence-based spread spectrum
- Implement correlation-based extraction for robust bit recovery
- Achieve robustness against JPEG compression, noise, and filtering
- Spread each watermark bit across 50-100 coefficient positions

**Critical Findings:**
- ✅ Baseline accuracy: 97.2% average, 100% on clean images
- ❌ **Geometric transforms: 0% success** (resize, rotate, crop all fail)
- ❌ **JPEG compression: 0% success** (Q50, Q20 both fail)
- ❌ **Gaussian blur: 0% success**
- ✅ Pixel-value transforms: 100% success (brightness, contrast, sharpen, noise)

**Root Cause:** Spatial-domain spread spectrum vulnerable to:
- Geometric transforms → pixel grid misalignment → PN sequence desync
- JPEG compression → DCT quantization → signal degradation
- Blur → low-pass filtering → high-frequency PN pattern attenuation

**Technical Details:**
- Binary PN sequences {-1, +1} with `spread_alpha=5.0`
- RGBA→RGB conversion for embedding
- Correlation-based bit decision
- Message capacity: 90+ characters tested

---

#### 2. Synchronization Patterns for Geometric Transforms (backend-002)
**Priority:** Critical (after data-001)
**Status:** Todo
**Expected Impact:** +10-15% additional robustness for rotation/complex geometric attacks
**Dependency:** data-001 (image normalization)

**Objectives:**
- Implement synchronization pattern embedding (template-based or feature-based)
- Enable detection and correction of rotation, scaling, translation
- Apply inverse transformation before watermark extraction
- Survive rotation up to 15°, combined attacks (rotate+crop)

**Implementation Approaches:**
1. **Template-Based (Recommended):** Embed 4 corner sync patterns, detect via template matching
2. **Feature-Based (Advanced):** SIFT/ORB keypoint-based synchronization
3. **Current (Normalization-Only):** Resize + moment-based orientation (limited)

**Key Requirements:**
- Sync patterns/keypoints survive moderate geometric transforms
- Estimate rotation (±2° accuracy), scale (±5%), translation (±10px)
- Minimal imperceptibility impact
- Works in conjunction with normalization

---

#### 3. Reed-Solomon Error Correction (backend-003)
**Priority:** High
**Status:** Todo
**Expected Impact:** +15-25% robustness across all attack types
**Dependency:** docs-001 (research)

**Objectives:**
- Replace 3x bit duplication with Reed-Solomon RS(255, 223) encoding
- Correct up to 16 byte errors in 255-byte blocks
- Handle burst errors from JPEG compression effectively
- Reduce overhead from 200% to 14%

**Current vs Proposed:**
- **Current:** 3x duplication, 33% max correction, 200% overhead, no burst protection
- **Proposed:** RS(255,223), 56% max correction, 14% overhead, excellent burst protection

**Technical Requirements:**
- Use `reedsolo` library (install: `pip install reedsolo`)
- Graceful handling of ReedSolomonError when too corrupted
- Message padding to 223 bytes, encoded to 255 bytes
- Convert bits ↔ bytes for encoding/decoding

---

#### 4. Adaptive Alpha with Perceptual Masking (backend-004)
**Priority:** High
**Status:** Todo
**Expected Impact:** +10-20% robustness while maintaining imperceptibility
**Dependency:** backend-001 (spread spectrum)

**Objectives:**
- Implement Just Noticeable Difference (JND) calculation
- Replace fixed alpha=0.1 with adaptive alpha based on texture
- Enable stronger embedding in textured regions (2-3x higher alpha)
- Maintain SSIM > 0.95, no visible artifacts in smooth regions

**JND Components:**
1. **Luminance Adaptation:** `JND_LA = (luminance / 128)^0.5`
2. **Contrast Masking:** `JND_CM = mean(max(|grad_x|, |grad_y|)) / 255`
3. **Combined:** `JND = JND_LA * (1 + JND_CM)`
4. **Adaptive Alpha:** `alpha_adaptive = base_alpha * (1 + scale_factor * JND)`

**Expected Results:**
- Smooth sky/water: alpha ≈ 0.05-0.10 (low JND)
- Textured grass/foliage: alpha ≈ 0.20-0.30 (high JND)
- Edges/patterns: alpha ≈ 0.15-0.25 (medium-high JND)

---

### Data Processing Tasks

#### 5. Image Normalization for Resize Resilience (data-001)
**Priority:** High
**Status:** Todo
**Expected Impact:** +30-40% robustness against geometric attacks
**Dependency:** backend-001 (spread spectrum works best with normalization)

**Objectives:**
- Transform images to canonical form before embedding/extraction
- Normalize to fixed size (512×512) with high-quality interpolation
- Provide invariance to scaling, partial rotation resistance
- Ensure deterministic, reproducible normalization

**Normalization Pipeline:**
- **Embedding:** Original → Normalize → Embed → Denormalize → Watermarked
- **Extraction:** Watermarked → Normalize → Extract → Decoded Message

**Technical Requirements:**
- Resize to 512×512 using LANCZOS interpolation
- Optional histogram equalization for lighting invariance
- Optional moment-based orientation correction (limited effectiveness)
- Feature flag: `USE_NORMALIZATION`, `TARGET_SIZE`, `EQUALIZE_HIST`

**Expected Results:**
- Scale 0.5x, 0.75x, 1.5x, 2.0x: Should PASS
- Center crop 50%: Should improve significantly
- Limited rotation invariance (moments-based not robust)

---

### Documentation Tasks

#### 6. Research Robust Watermarking Algorithms (docs-001)
**Priority:** Critical
**Status:** ✅ **Done**
**Deliverable:** Comprehensive research document

**Key Findings:**
1. **DWT-SVD Hybrid:** +20-30% expected improvement (complex)
2. **Spread Spectrum:** +25-35% expected (implemented, failed real-world tests)
3. **Reed-Solomon ECC:** +15-25% expected (high priority)
4. **Synchronization/Normalization:** +30-40% expected (critical for geometric)
5. **Perceptual Masking:** +10-20% expected (optimization)

**Implementation Roadmap (Prioritized):**
1. ✅ Spread Spectrum (backend-001) - **Baseline complete, robustness failed**
2. Image Normalization (data-001) - **Next critical task**
3. Reed-Solomon ECC (backend-003) - **High impact, low complexity**
4. Adaptive Alpha (backend-004) - **Optimization**
5. Synchronization Patterns (backend-002) - **Advanced enhancement**

---

## Current Technical Status

### Architecture Components
- **gibraltar-stegano.py:** Main orchestrator
- **embedding.py:** Watermark embedding (DWT + spread spectrum)
- **extraction.py:** Watermark extraction (correlation-based)
- **spread_spectrum.py:** PN sequence generation, binary sequences
- **watermark_generator.py:** Cryptographic watermark generation
- **crypto_utils.py:** Secure hashing (key derivation)
- **image_utils.py:** Image I/O, block division
- **wavelet_transform.py:** DWT operations (PyWavelets)
- **similarity_metrics.py:** SSIM assessment

### Test Files (Spread Spectrum)
- `test_multiple_images.py` - Multi-image baseline testing (97.2% accuracy)
- `test_long_messages.py` - Message length scaling (90+ chars)
- `test_robustness_ffmpeg.py` - Robustness benchmarking (**35.7% overall**)

### Robustness Test Results (Spread Spectrum)
**Baseline:** ✓ PASS
**Geometric Transforms:** 0/6 (❌ resize 50%, 150%, crop, rotate 5°, 45°, combined)
**Compression:** 0/2 (❌ JPEG Q50, Q20)
**Filtering:** 0/1 (❌ Gaussian blur)
**Pixel Transforms:** 4/4 (✅ brightness, contrast, sharpen, noise)

**Overall: 5/14 tests passed (35.7%)**

---

## Critical Decision Point

### Problem Statement
Spread spectrum watermarking achieved:
- ✅ **100% baseline accuracy** on clean images
- ❌ **0% robustness** on geometric transforms (resize, rotate, crop)
- ❌ **0% robustness** on JPEG compression
- ❌ **0% robustness** on Gaussian blur

**Root Cause:** Spatial-domain implementation vulnerable to:
1. Pixel grid misalignment (geometric transforms)
2. DCT quantization (JPEG compression)
3. Frequency filtering (blur)

### Solution Options

#### Option A: Fix Spread Spectrum (High Complexity)
**Required Work:**
- Implement synchronization recovery (image registration, SIFT/ORB keypoints)
- Add robust error correction (Reed-Solomon, not just duplication)
- Switch to transform-invariant embedding (FFT magnitude, DFT-based)
- **Effort:** 3-5 days of complex implementation
- **Risk:** May still fail geometric attacks without frequency-domain embedding

#### Option B: Pivot to Frequency-Domain (DWT-Only)
**Required Work:**
- Test existing DWT implementation against same robustness attacks
- Likely achieves 70-90% on JPEG/blur (frequency-domain inherently robust)
- Add geometric robustness via image normalization (data-001)
- **Effort:** 1-2 hours to test + 1 day for normalization
- **Risk:** DWT limited rotation invariance (but proven for compression)

#### Option C: Hybrid Approach (Research Required)
**Required Work:**
- Mathematical research on transform-invariant watermarking
- Explore FFT-based spread spectrum, Fourier-Mellin transforms
- Design robust synchronization for spatial-domain PN sequences
- **Effort:** Unknown, requires mathematical consultation
- **Risk:** May not converge to practical solution

### Recommendation Status
**PENDING MATHEMATICAL RESEARCH** - User requested compilation of requirements for expert consultation.

---

## Success Criteria

### Minimum Viable Product (MVP)
- **Robustness:** ≥70% (10/14 tests passing)
- **Imperceptibility:** SSIM > 0.95, no visible artifacts
- **Message Capacity:** ≥50 characters (400 bits)
- **Attack Coverage:**
  - ✅ JPEG compression (Q70, Q50, Q30)
  - ✅ Resize (0.5x - 2.0x)
  - ✅ Gaussian noise, blur
  - ⚠️ Rotation (±5° minimum, ±15° target)
  - ⚠️ Cropping (center 50% minimum)

### Target Performance
- **Robustness:** 85-90% (12-13/14 tests)
- **Imperceptibility:** SSIM > 0.98
- **Message Capacity:** 100+ characters
- **Attack Coverage:** All standard attacks including combined transforms

---

## Dependencies & Installation

### Python Requirements
```
PyWavelets==1.7.0       # Wavelet transforms
matplotlib==3.9.2        # Visualization
numpy==2.1.2             # Numerical operations
pillow==10.4.0           # Image processing
scikit-image==0.24.0     # SSIM metrics
opencv-python>=4.8.0     # Image normalization (new)
reedsolo>=1.7.0          # Reed-Solomon ECC (new)
```

### Installation
```bash
source venv/bin/activate  # Linux/Mac
pip install -r requirements.txt
```

---

## References

### Key Research (docs-001)
- DWT-SVD hybrid watermarking (2024 research)
- Spread spectrum techniques (CDMA-based)
- Reed-Solomon error correction codes
- Image normalization for geometric invariance
- Just Noticeable Difference (JND) models

### Implementation Files
- [CLAUDE.md](CLAUDE.md) - Development guidance
- [SPREAD_SPECTRUM_BASELINE.md](SPREAD_SPECTRUM_BASELINE.md) - Current implementation status
- [tasks/](tasks/) - Detailed task breakdowns

---

## Next Steps (Pending Decision)

1. **Mathematical Research Consultation**
   - Review transform-invariant watermarking literature
   - Evaluate FFT-based spread spectrum feasibility
   - Assess frequency vs spatial domain tradeoffs

2. **Fallback Implementation Path**
   - Test DWT-only robustness (1-2 hours)
   - If DWT ≥70%, implement data-001 normalization
   - Add backend-003 Reed-Solomon ECC
   - Optimize with backend-004 adaptive alpha

3. **Alternative: Advanced Spread Spectrum**
   - Research FFT-magnitude embedding
   - Implement Fourier-Mellin transform approach
   - Add sophisticated synchronization recovery

---

**Document End** - Requirements compiled for mathematical research consultation.
