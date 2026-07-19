---
id: backend-001
title: Implement spread spectrum watermark distribution
status: todo
priority: critical
tags:
- backend
dependencies:
- docs-001
assignee: developer
created: 2025-10-03T13:16:14.596844652Z
estimate: ~
complexity: 3
area: backend
---

# Implement spread spectrum watermark distribution

## Context
Current watermark embedding uses sequential bit placement, making it vulnerable to localized damage from compression, noise, and filtering. Spread spectrum distributes each watermark bit across multiple pseudorandom positions using PN sequences, similar to CDMA communication systems. This provides high robustness against compression (JPEG), additive noise, filtering, and requantization.

**Current Status:** 21.4% robustness (3/14 tests passing)
**Expected Impact:** +25-35% robustness improvement

## Objectives
- Replace sequential watermark embedding with spread spectrum distribution
- Implement PN (pseudorandom noise) sequence generator using cryptographic key
- Modify embedding to spread each bit across multiple DWT coefficient positions
- Implement correlation-based extraction for robust bit recovery
- Maintain imperceptibility while improving robustness

## Tasks
- [ ] Create `spread_spectrum.py` module with PN sequence generation
- [ ] Implement `generate_pn_sequence(seed, length, bit_value)` function
- [ ] Modify [embedding.py](../../../embedding.py) to use spread spectrum distribution
- [ ] Update coefficient selection from sequential to PN-sequence-based
- [ ] Implement correlation-based extraction in [extraction.py](../../../extraction.py)
- [ ] Add threshold-based bit decision (correlation > threshold → bit=1)
- [ ] Test with `python test_robustness_ffmpeg.py`
- [ ] Verify JPEG compression robustness improves significantly

## Acceptance Criteria
✅ **Spread Spectrum Embedding:**
- Each watermark bit is spread across multiple (50-100) coefficient positions
- PN sequences are deterministic based on key + bit_index
- Embedding uses additive spread: `coeff[pos] += alpha * bit_value * pn[pos]`

✅ **Correlation-Based Extraction:**
- Extraction computes correlation between coefficients and PN sequence
- Bit decision uses threshold: `bit = 1 if correlation > threshold else 0`
- Works without requiring original image (blind extraction)

✅ **Robustness Improvement:**
- JPEG compression tests show significant improvement (Q70, Q50)
- Gaussian noise robustness improves
- Gaussian blur robustness improves
- Overall test pass rate increases by at least 20%

## Technical Notes

### Theory (from docs-001)
- Embeds watermark as Gaussian random sequence spread across frequency spectrum
- Each watermark bit represented by pseudorandom pattern (PN sequence)
- Detection uses correlation between extracted coefficients and PN sequences
- Similar to CDMA communication systems
- Extremely robust to compression, additive noise, filtering, requantization

### Implementation Strategy

**1. PN Sequence Generation:**
```python
import numpy as np
from crypto_utils import secure_hash

def generate_pn_sequence(key, bit_index, length, bit_value):
    """Generate pseudorandom sequence for spread spectrum"""
    seed_string = f"{key}_{bit_index}"
    seed_hash = secure_hash(seed_string)
    rng = np.random.RandomState(int(seed_hash[:8], 16))

    # Generate Gaussian PN sequence
    pn_sequence = rng.randn(length)
    # Normalize
    pn_sequence = pn_sequence / np.linalg.norm(pn_sequence)

    return pn_sequence * (2 * bit_value - 1)  # Map 0,1 to -1,1
```

**2. Position Selection:**
```python
def select_spread_positions(subband_shape, num_positions, key, bit_index):
    """Select pseudorandom positions for embedding"""
    seed_string = f"{key}_pos_{bit_index}"
    seed_hash = secure_hash(seed_string)
    rng = np.random.RandomState(int(seed_hash[:8], 16))

    # Generate random positions
    positions = []
    for _ in range(num_positions):
        row = rng.randint(0, subband_shape[0])
        col = rng.randint(0, subband_shape[1])
        positions.append((row, col))

    return positions
```

**3. Modified Embedding (embedding.py):**
```python
def embed_spread_spectrum(coeffs_LH, coeffs_HL, watermark_bits, alpha, key):
    """Embed using spread spectrum distribution"""
    num_positions_per_bit = 50  # Spread each bit across 50 positions

    for bit_idx, bit in enumerate(watermark_bits):
        # Generate PN sequence
        pn_length = num_positions_per_bit
        pn_seq = generate_pn_sequence(key, bit_idx, pn_length, bit)

        # Select positions
        positions = select_spread_positions(coeffs_LH.shape, num_positions_per_bit, key, bit_idx)

        # Embed by adding PN sequence at selected positions
        for i, pos in enumerate(positions):
            coeffs_LH[pos] += alpha * pn_seq[i]
            coeffs_HL[pos] += alpha * pn_seq[i]

    return coeffs_LH, coeffs_HL
```

**4. Correlation-Based Extraction (extraction.py):**
```python
def extract_spread_spectrum(coeffs_LH, coeffs_HL, num_bits, key):
    """Extract using correlation detection"""
    extracted_bits = []
    num_positions_per_bit = 50

    for bit_idx in range(num_bits):
        # Generate PN sequences for bit=1 and bit=0
        pn_1 = generate_pn_sequence(key, bit_idx, num_positions_per_bit, 1)
        pn_0 = generate_pn_sequence(key, bit_idx, num_positions_per_bit, 0)

        # Get positions
        positions = select_spread_positions(coeffs_LH.shape, num_positions_per_bit, key, bit_idx)

        # Extract coefficients
        extracted_coeffs = []
        for pos in positions:
            extracted_coeffs.append((coeffs_LH[pos] + coeffs_HL[pos]) / 2)

        # Compute correlations
        correlation_1 = np.dot(extracted_coeffs, pn_1)
        correlation_0 = np.dot(extracted_coeffs, pn_0)

        # Decide bit based on higher correlation
        bit = 1 if correlation_1 > correlation_0 else 0
        extracted_bits.append(bit)

    return extracted_bits
```

### Files to Modify
- **New:** [spread_spectrum.py](../../../spread_spectrum.py) - PN sequence generation and position selection
- **Modify:** [embedding.py](../../../embedding.py) - Replace sequential embedding with spread spectrum
- **Modify:** [extraction.py](../../../extraction.py) - Replace sequential extraction with correlation-based detection

### Dependencies
- numpy (already in requirements.txt)
- crypto_utils.py (already exists for secure_hash)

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