import numpy as np

def generate_watermark(seed, message, size):
    np.random.seed(seed)
    
    # Convert message to binary
    binary_message = ''.join(format(ord(char), '08b') for char in message)
    
    # Generate a random binary sequence
    random_sequence = np.random.randint(0, 2, size)
    
    # XOR the binary message with the random sequence
    watermark = np.array([int(b) ^ r for b, r in zip(binary_message.ljust(size, '0'), random_sequence)])
    
    return watermark

def apply_error_correction(watermark):
    # For simplicity, we'll just duplicate each bit
    return np.repeat(watermark, 2)

def extract_message(watermark, seed):
    np.random.seed(seed)
    
    # Remove error correction (assuming simple duplication)
    watermark = watermark[::2]
    
    # Generate the same random sequence used for embedding
    random_sequence = np.random.randint(0, 2, len(watermark))
    
    # XOR the watermark with the random sequence to get the original binary message
    binary_message = ''.join(str(int(w) ^ r) for w, r in zip(watermark, random_sequence))
    
    # Convert binary back to text
    message = ''
    for i in range(0, len(binary_message), 8):
        byte = binary_message[i:i+8]
        if byte == '00000000':  # Stop at null terminator
            break
        message += chr(int(byte, 2))
    
    return message
