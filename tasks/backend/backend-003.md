---
id: backend-003
title: Upgrade error correction to BCH/Reed-Solomon
status: todo
priority: high
tags:
- backend
dependencies:
- docs-001
assignee: developer
created: 2025-10-03T13:16:22.443162183Z
estimate: ~
complexity: 3
area: backend
---

# Upgrade error correction to BCH/Reed-Solomon

## Context
Current error correction uses simple 3x bit duplication, providing only 33% error correction capability with no protection against burst errors. Reed-Solomon codes are specifically designed for burst error correction (common in JPEG compression) and can correct up to 16 byte errors in a 255-byte block. This is critical for surviving compression and noise attacks.

**Current Status:** 21.4% robustness (3/14 tests passing)
**Expected Impact:** +15-25% robustness improvement across all attack types

## Objectives
- Replace 3x bit duplication with Reed-Solomon error correction
- Implement RS(255, 223) encoding/decoding using reedsolo library
- Handle burst errors from JPEG compression effectively
- Maintain backward compatibility during transition
- Reduce watermark size overhead while improving correction capability

## Tasks
- [ ] Install `reedsolo` library: `pip install reedsolo`
- [ ] Update [requirements.txt](../../../requirements.txt) with reedsolo dependency
- [ ] Create `error_correction.py` module with RS encoder/decoder
- [ ] Modify [watermark_generator.py](../../../watermark_generator.py) to use RS encoding
- [ ] Remove old 3x bit duplication code
- [ ] Update [extraction.py](../../../extraction.py) to use RS decoding
- [ ] Handle ReedSolomonError exceptions gracefully
- [ ] Test with `python test_robustness_ffmpeg.py`
- [ ] Verify improved robustness on JPEG compression and noise tests

## Acceptance Criteria
✅ **Reed-Solomon Implementation:**
- RS(255, 223) codec implemented using reedsolo library
- Can correct up to 16 byte errors (32 error correction bytes)
- Encoding applied to watermark before embedding
- Decoding with error correction on extraction

✅ **Error Handling:**
- Graceful handling of ReedSolomonError when watermark too corrupted
- Clear error messages for debugging
- Fallback mechanism when decoding fails

✅ **Robustness Improvement:**
- JPEG compression tests (Q70, Q50, Q30) show significant improvement
- Gaussian noise tests show improvement
- Salt & pepper noise resilience improves
- Overall test pass rate increases by at least 15%

## Technical Notes

### Theory (from docs-001)
- BCH (Bose-Chaudhuri-Hocquenghem): Binary error correction, good for random errors
- Reed-Solomon: Non-binary, excellent for burst errors (common in image attacks)
- RS is a subset of BCH codes, widely used in digital communications
- Can correct up to `t` errors where `2t + 1 ≤ n - k + 1` (n=codeword length, k=message length)
- RS codes particularly effective for watermarking due to burst error correction
- Critical for surviving JPEG compression which causes burst errors

### Current vs. Proposed

**Current (3x Duplication):**
- Original message: 10 bytes (80 bits)
- After duplication: 30 bytes (240 bits)
- Overhead: 200%
- Can correct: 1 error per 3 bits (33% max)
- No burst error protection

**Proposed (Reed-Solomon):**
- Original message: 223 bytes
- After RS encoding: 255 bytes
- Overhead: 14%
- Can correct: 16 byte errors (56% max)
- Excellent burst error protection

### Implementation Strategy

**1. Error Correction Module (error_correction.py):**
```python
import reedsolo

class WatermarkErrorCorrection:
    """Reed-Solomon error correction for watermark data"""

    def __init__(self, nsym=32):
        """
        Initialize RS codec
        nsym: Number of error correction symbols (default 32 = 16 byte errors)
        """
        self.rs = reedsolo.RSCodec(nsym)

    def encode(self, data_bytes):
        """
        Encode data with Reed-Solomon error correction

        Args:
            data_bytes: bytes object containing watermark data

        Returns:
            bytes: Encoded data with error correction
        """
        return self.rs.encode(data_bytes)

    def decode(self, encoded_bytes):
        """
        Decode data and correct errors

        Args:
            encoded_bytes: bytes object containing encoded watermark

        Returns:
            bytes: Corrected data, or None if too corrupted

        Raises:
            reedsolo.ReedSolomonError: If errors exceed correction capability
        """
        try:
            decoded = self.rs.decode(encoded_bytes)
            return decoded
        except reedsolo.ReedSolomonError as e:
            print(f"Reed-Solomon decoding failed: {e}")
            print("Watermark too corrupted to recover")
            return None
```

**2. Modified Watermark Generator (watermark_generator.py):**
```python
from error_correction import WatermarkErrorCorrection

def generate_watermark(message, public_key):
    """Generate watermark with RS error correction"""
    # Convert message to bytes
    message_bytes = message.encode('utf-8')

    # Pad to 223 bytes if needed (RS block size)
    if len(message_bytes) < 223:
        message_bytes += b'\x00' * (223 - len(message_bytes))
    elif len(message_bytes) > 223:
        message_bytes = message_bytes[:223]

    # Apply Reed-Solomon encoding
    ecc = WatermarkErrorCorrection(nsym=32)
    encoded_bytes = ecc.encode(message_bytes)  # 255 bytes

    # Convert to bits for embedding
    watermark_bits = bytes_to_bits(encoded_bytes)

    return watermark_bits

def bytes_to_bits(data_bytes):
    """Convert bytes to list of bits"""
    bits = []
    for byte in data_bytes:
        for i in range(8):
            bits.append((byte >> (7 - i)) & 1)
    return bits
```

**3. Modified Extraction (extraction.py):**
```python
from error_correction import WatermarkErrorCorrection

def extract_message(watermark_bits):
    """Extract and error-correct watermark message"""
    # Convert bits back to bytes
    watermark_bytes = bits_to_bytes(watermark_bits)

    # Expected: 255 bytes (223 data + 32 ECC)
    if len(watermark_bytes) != 255:
        print(f"Warning: Expected 255 bytes, got {len(watermark_bytes)}")
        # Pad or truncate as needed
        if len(watermark_bytes) < 255:
            watermark_bytes += b'\x00' * (255 - len(watermark_bytes))
        else:
            watermark_bytes = watermark_bytes[:255]

    # Apply Reed-Solomon decoding
    ecc = WatermarkErrorCorrection(nsym=32)
    decoded_bytes = ecc.decode(watermark_bytes)

    if decoded_bytes is None:
        return "ERROR: Watermark extraction failed (too corrupted)"

    # Remove padding and decode
    message = decoded_bytes.rstrip(b'\x00').decode('utf-8', errors='ignore')
    return message

def bits_to_bytes(bits):
    """Convert list of bits to bytes"""
    bytes_list = []
    for i in range(0, len(bits), 8):
        byte_bits = bits[i:i+8]
        if len(byte_bits) < 8:
            byte_bits += [0] * (8 - len(byte_bits))
        byte_value = sum(bit << (7 - j) for j, bit in enumerate(byte_bits))
        bytes_list.append(byte_value)
    return bytes(bytes_list)
```

### Files to Modify
- **New:** [error_correction.py](../../../error_correction.py) - RS encoder/decoder wrapper
- **Modify:** [watermark_generator.py](../../../watermark_generator.py) - Replace duplication with RS encoding
- **Modify:** [extraction.py](../../../extraction.py) - Add RS decoding with error correction
- **Modify:** [requirements.txt](../../../requirements.txt) - Add reedsolo>=1.7.0

### Dependencies
- **New:** reedsolo>=1.7.0 (Reed-Solomon error correction library)

### Migration Strategy
1. Keep old code temporarily for testing comparison
2. Add feature flag to switch between old/new error correction
3. Compare robustness metrics before/after
4. Remove old code once new implementation validated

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