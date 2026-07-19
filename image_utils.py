import numpy as np
from PIL import Image

def load_image(path):
    return np.array(Image.open(path))

def save_image(image, path):
    Image.fromarray(image.astype(np.uint8)).save(path)

def divide_into_blocks(image, block_size=8):
    h, w = image.shape[:2]
    return [image[i:i+block_size, j:j+block_size] for i in range(0, h, block_size) for j in range(0, w, block_size)]

def reconstruct_from_blocks(blocks, image_shape):
    h, w = image_shape[:2]
    block_size = blocks[0].shape[0]
    reconstructed = np.zeros(image_shape, dtype=np.float32)
    for i, block in enumerate(blocks):
        r = (i * block_size) // w * block_size
        c = (i * block_size) % w
        reconstructed[r:r+block_size, c:c+block_size] = block
    return reconstructed

def rotate_image(image_array, angle):
    # Convert numpy array to PIL Image
    image = Image.fromarray(image_array)
    # Rotate the image
    rotated_image = image.rotate(angle, expand=True)
    # Convert back to numpy array
    return np.array(rotated_image)
