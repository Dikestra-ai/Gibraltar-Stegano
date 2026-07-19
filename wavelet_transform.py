# wavelet_transform.py

import pywt
import numpy as np

def apply_dwt(image):
    if image.ndim == 3:  # Multi-channel image
        coeffs = [pywt.dwt2(image[:,:,i], 'haar') for i in range(image.shape[2])]
        return (
            np.stack([c[0] for c in coeffs], axis=-1),
            (
                np.stack([c[1][0] for c in coeffs], axis=-1),
                np.stack([c[1][1] for c in coeffs], axis=-1),
                np.stack([c[1][2] for c in coeffs], axis=-1)
            )
        )
    else:  # Single-channel image
        return pywt.dwt2(image, 'haar')

def apply_idwt(coeffs):
    if isinstance(coeffs[0], np.ndarray) and coeffs[0].ndim == 3:  # Multi-channel
        channels = [pywt.idwt2((coeffs[0][:,:,i], (coeffs[1][0][:,:,i], coeffs[1][1][:,:,i], coeffs[1][2][:,:,i])), 'haar') for i in range(coeffs[0].shape[2])]
        return np.stack(channels, axis=-1)
    else:  # Single-channel
        return pywt.idwt2(coeffs, 'haar')
    