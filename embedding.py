# embedding.py

import numpy as np
from wavelet_transform import apply_dwt, apply_idwt
from spread_spectrum import generate_pn_sequence, select_spread_positions

def embed_watermark(image, watermark, alpha=0.1, key='default_key', use_spread_spectrum=True):
    """
    Embed watermark into image using DWT and optional spread spectrum.

    Args:
        image: Input image (grayscale, RGB, or RGBA)
        watermark: Binary watermark array
        alpha: Embedding strength
        key: Cryptographic key for spread spectrum (default: 'default_key')
        use_spread_spectrum: If True, use spread spectrum; if False, use legacy sequential

    Returns:
        Watermarked image (same format as input)
    """
    # Handle RGBA by converting to RGB for spread spectrum (alpha channel preserved)
    has_alpha = image.ndim == 3 and image.shape[2] == 4
    if has_alpha and use_spread_spectrum:
        rgb_image = image[:, :, :3].copy()
        alpha_channel = image[:, :, 3].copy()
    else:
        rgb_image = image
        alpha_channel = None

    # Apply DWT
    coeffs = apply_dwt(rgb_image)
    LL, (LH, HL, HH) = coeffs

    if use_spread_spectrum:
        # Spread spectrum embedding
        num_positions_per_bit = 150  # Spread each bit across 150 positions

        # Binary PN ({-1,+1}) for uint8 robustness
        # Alpha=5: achieves 100% baseline accuracy
        # RGBA images are converted to RGB before embedding, so no scaling needed
        spread_alpha = 5.0

        for bit_idx, bit in enumerate(watermark):
            # Generate PN sequence for this bit
            pn_seq = generate_pn_sequence(key, bit_idx, num_positions_per_bit, bit)

            # Select pseudorandom positions (pass num_bits to avoid overlaps)
            positions = select_spread_positions(LH.shape, num_positions_per_bit, key, bit_idx, len(watermark))

            # Embed by adding PN sequence at selected positions
            # Only embed in LH subband due to HL having different sign characteristics
            for i, pos in enumerate(positions):
                row, col = pos
                if LH.ndim == 3:  # Multi-channel
                    LH[row, col, :] += spread_alpha * pn_seq[i]
                else:  # Single-channel
                    LH[row, col] += spread_alpha * pn_seq[i]

    else:
        # Legacy sequential embedding
        watermark_index = 0
        for i in range(min(LH.shape[0], HL.shape[0])):
            for j in range(min(LH.shape[1], HL.shape[1])):
                if watermark_index < len(watermark):
                    if LH.ndim == 3:  # Multi-channel
                        LH[i, j, :] += alpha * watermark[watermark_index]
                        HL[i, j, :] += alpha * watermark[watermark_index]
                    else:  # Single-channel
                        LH[i, j] += alpha * watermark[watermark_index]
                        HL[i, j] += alpha * watermark[watermark_index]
                    watermark_index += 1

    # Apply inverse DWT
    watermarked_image = apply_idwt((LL, (LH, HL, HH)))

    # Ensure the output has the same shape as the input (spatial dimensions)
    watermarked_image = watermarked_image[:rgb_image.shape[0], :rgb_image.shape[1]]

    # Restore alpha channel if it was removed
    if alpha_channel is not None:
        watermarked_image = np.dstack([watermarked_image, alpha_channel])

    # Ensure the output is the same type as the input
    return watermarked_image.astype(image.dtype)

__all__ = ['embed_watermark']
