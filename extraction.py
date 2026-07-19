# extraction.py

import numpy as np
from wavelet_transform import apply_dwt
from spread_spectrum import generate_pn_sequence, select_spread_positions

def extract_watermark(image, watermark_length, alpha=0.1, key='default_key', use_spread_spectrum=True):
    """
    Extract watermark from image using DWT and optional spread spectrum correlation.

    Args:
        image: Watermarked image (grayscale, RGB, or RGBA)
        watermark_length: Number of bits to extract
        alpha: Embedding strength (not used in correlation-based extraction)
        key: Cryptographic key for spread spectrum (default: 'default_key')
        use_spread_spectrum: If True, use correlation-based extraction; if False, use legacy

    Returns:
        Extracted watermark as binary array
    """
    # Handle RGBA by using only RGB channels for spread spectrum
    if image.ndim == 3 and image.shape[2] == 4 and use_spread_spectrum:
        rgb_image = image[:, :, :3]
    else:
        rgb_image = image

    # Apply DWT
    coeffs = apply_dwt(rgb_image)
    _, (LH, HL, _) = coeffs

    if use_spread_spectrum:
        # Spread spectrum correlation-based extraction
        extracted_watermark = []
        num_positions_per_bit = 150  # Must match embedding

        for bit_idx in range(watermark_length):
            # Generate PN sequences for bit=1 and bit=0
            pn_1 = generate_pn_sequence(key, bit_idx, num_positions_per_bit, 1)
            pn_0 = generate_pn_sequence(key, bit_idx, num_positions_per_bit, 0)

            # Get positions (same positions used during embedding)
            positions = select_spread_positions(LH.shape, num_positions_per_bit, key, bit_idx, watermark_length)

            # Extract coefficients at those positions
            # Only extract from LH subband (matching embedding)
            extracted_coeffs = []
            for pos in positions:
                row, col = pos
                if LH.ndim == 3:  # Multi-channel - sum instead of average for better SNR
                    lh_value = np.sum(LH[row, col, :])
                else:  # Single-channel
                    lh_value = LH[row, col]
                extracted_coeffs.append(lh_value)

            # Compute correlations with both PN sequences
            correlation_1 = np.dot(extracted_coeffs, pn_1)
            correlation_0 = np.dot(extracted_coeffs, pn_0)

            # Decide bit based on higher correlation
            bit = 1 if correlation_1 > correlation_0 else 0
            extracted_watermark.append(bit)

        return np.array(extracted_watermark)

    else:
        # Legacy sequential extraction
        extracted_watermark = []
        for i in range(min(LH.shape[0], HL.shape[0])):
            for j in range(min(LH.shape[1], HL.shape[1])):
                if len(extracted_watermark) < watermark_length:
                    # Average the values across all channels
                    lh_value = np.mean(LH[i, j])
                    hl_value = np.mean(HL[i, j])
                    bit = 1 if (lh_value + hl_value) / (2 * alpha) > 0.5 else 0
                    extracted_watermark.append(bit)

        return np.array(extracted_watermark)
