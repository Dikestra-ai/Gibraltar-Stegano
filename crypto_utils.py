import hashlib

def secure_hash(key):
    return hashlib.sha256(str(key).encode()).hexdigest()