# gibraltar-stegano.py

"""
Gibraltar-Stegano: Advanced Digital Watermarking System
Version 1.0
"""

from image_utils import load_image, save_image
from watermark_generator import generate_watermark, apply_error_correction, extract_message
from embedding import embed_watermark
from extraction import extract_watermark
from similarity_metrics import is_perceptually_similar
from crypto_utils import secure_hash


def main(image_path, output_path, message, public_key):
    # Load image
    original_image = load_image(image_path)

    # Generate watermark
    seed = int(secure_hash(public_key)[:8], 16)
    watermark_size = len(message) * 8
    watermark = generate_watermark(seed, message, watermark_size)
    encoded_watermark = apply_error_correction(watermark)

    # Embed watermark with spread spectrum (pass public_key as the key)
    watermarked_image = embed_watermark(original_image, encoded_watermark, key=public_key)


    # Extract watermark with spread spectrum (pass public_key as the key)
    extracted_watermark = extract_watermark(watermarked_image, len(encoded_watermark), key=public_key)

    # Decode message
    decoded_message = extract_message(extracted_watermark, seed)

    print(f"Original message: {message}")
    print(f"Decoded message: {decoded_message}")
    print(f"Extraction {'successful' if message == decoded_message else 'failed'}")


if __name__ == "__main__":
    main("AlgoMachineLearningIsrael.png", "watermarked_image.png", "SECRET", "public_key_123")
