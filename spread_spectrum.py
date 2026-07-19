# spread_spectrum.py

import numpy as np
from crypto_utils import secure_hash

def generate_pn_sequence(key, bit_index, length, bit_value, binary=True):
    """
    Generate pseudorandom noise sequence for spread spectrum watermarking.

    Args:
        key: Cryptographic key for deterministic sequence generation
        bit_index: Index of the watermark bit (for unique sequences per bit)
        length: Number of positions to spread the bit across
        bit_value: The bit value (0 or 1) to encode
        binary: If True, use binary {-1,+1} sequence; if False, use normalized Gaussian

    Returns:
        PN sequence scaled by bit value (-1 for 0, +1 for 1)
    """
    # Create unique seed combining key and bit index
    seed_string = f"{key}_{bit_index}"
    seed_hash = secure_hash(seed_string)

    # Use first 8 hex chars as integer seed for reproducibility
    rng = np.random.RandomState(int(seed_hash[:8], 16))

    if binary:
        # Generate binary PN sequence: random {-1, +1}
        pn_sequence = rng.choice([-1, 1], size=length).astype(np.float64)
    else:
        # Generate Gaussian PN sequence
        pn_sequence = rng.randn(length)
        # Normalize to unit length for optimal correlation properties
        pn_sequence = pn_sequence / np.linalg.norm(pn_sequence)

    # Map bit value: 0 -> negate sequence, 1 -> keep as is
    return pn_sequence * (2 * bit_value - 1)


def select_spread_positions(subband_shape, num_positions, key, bit_index, num_bits=None):
    """
    Select pseudorandom positions within a DWT subband for embedding.
    Uses a global partitioning scheme to avoid overlaps between different bits.

    Args:
        subband_shape: Shape tuple (height, width) or (height, width, channels) of the subband
        num_positions: Number of positions to select for spreading
        key: Cryptographic key for deterministic position selection
        bit_index: Index of the watermark bit (for unique positions per bit)
        num_bits: Total number of bits (optional, for global partitioning)

    Returns:
        List of (row, col) position tuples
    """
    # Get spatial dimensions (ignore channel dimension if present)
    height = subband_shape[0]
    width = subband_shape[1]
    total_positions = height * width

    if num_bits is not None and num_bits * num_positions <= total_positions:
        # Use global partitioning to avoid overlaps
        # Create a global permutation of all positions based on key
        seed_string = f"{key}_global"
        seed_hash = secure_hash(seed_string)
        rng = np.random.RandomState(int(seed_hash[:8], 16))

        # Create a permutation of all positions
        all_indices = rng.permutation(total_positions)

        # Assign non-overlapping blocks to each bit
        start_idx = bit_index * num_positions
        end_idx = start_idx + num_positions
        flat_indices = all_indices[start_idx:end_idx]

    else:
        # Fallback to per-bit random selection (may have overlaps)
        seed_string = f"{key}_pos_{bit_index}"
        seed_hash = secure_hash(seed_string)
        rng = np.random.RandomState(int(seed_hash[:8], 16))

        num_positions = min(num_positions, total_positions)
        flat_indices = rng.choice(total_positions, size=num_positions, replace=False)

    # Convert flat indices to (row, col) positions
    positions = []
    for idx in flat_indices:
        row = idx // width
        col = idx % width
        positions.append((row, col))

    return positions


__all__ = ['generate_pn_sequence', 'select_spread_positions']
