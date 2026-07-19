# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Environment

This project uses a Python virtual environment located at `venv/`. Always activate the virtual environment before working:

```bash
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate     # Windows
```

## Dependencies

Install dependencies from requirements.txt:

```bash
pip install -r requirements.txt
```

Key dependencies:
- PyWavelets==1.7.0 (wavelet transforms)
- matplotlib==3.9.2 (visualization)
- numpy==2.1.2 (numerical operations)
- pillow==10.4.0 (image processing)
- scikit-image==0.24.0 (SSIM metrics)

## Running the Application

Main entry point:
```bash
python gibraltar-stegano.py
```

Interactive testing via Jupyter notebook:
```bash
jupyter notebook stegnoguard_test.ipynb
```

## Architecture Overview

Gibraltar-Stegano is a digital watermarking system that embeds hidden messages into images using wavelet transforms. The system consists of several modular components:

### Core Components

1. **gibraltar-stegano.py** - Main orchestrator that coordinates the watermarking pipeline
2. **embedding.py** - Embeds watermarks into images using DWT coefficient modification
3. **extraction.py** - Extracts watermarks from watermarked images
4. **watermark_generator.py** - Generates cryptographically secure watermarks with error correction
5. **crypto_utils.py** - Provides secure hashing functionality for key derivation
6. **image_utils.py** - Image I/O operations, block division, and basic transformations
7. **wavelet_transform.py** - Discrete Wavelet Transform (DWT) operations using PyWavelets
8. **similarity_metrics.py** - SSIM-based perceptual similarity assessment

### Watermarking Pipeline

1. **Watermark Generation**: Uses a secure hash of the public key as a seed to generate a pseudorandom watermark
2. **Error Correction**: Simple bit duplication for robustness
3. **Embedding**: Modifies LH and HL wavelet coefficients in the frequency domain
4. **Extraction**: Recovers watermark bits from modified coefficients
5. **Message Decoding**: XORs extracted bits with the same pseudorandom sequence to recover the original message

### Key Design Patterns

- **Modular Architecture**: Each component has a single responsibility and well-defined interfaces
- **Frequency Domain Processing**: Uses DWT to embed watermarks in less perceptually significant coefficients
- **Cryptographic Security**: Watermark generation is tied to a secret key, preventing unauthorized extraction
- **Multi-channel Support**: Handles both grayscale and RGB images consistently
- **Error Handling**: Robust handling of different image dimensions and data types

## Testing

The system includes comprehensive testing in the Jupyter notebook that covers:
- Basic watermark embedding and extraction
- Security testing with incorrect keys
- Robustness testing against image transformations (rotation)
- Visual comparison of original vs watermarked images

## Important Notes

- The system is designed for defensive security applications (watermark detection and verification)
- Watermarks are embedded with low alpha values (0.1) to maintain image quality
- The current implementation shows sensitivity to geometric transformations
- Error correction uses simple bit duplication - more sophisticated schemes could be implemented