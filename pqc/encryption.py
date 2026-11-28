
"""AES-256-GCM authenticated encryption."""

import os

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ALGORITHM = "AES-256-GCM"
NONCE_SIZE = 12


def generate_key():
    """Generate a 256-bit AES key."""
    return AESGCM.generate_key(bit_length=256)


def encrypt_data(key, plaintext, associated_data=None):
    """Encrypt and authenticate data."""
    if len(key) != 32:
        raise ValueError("AES-256 requires a 32-byte key")

    nonce = os.urandom(NONCE_SIZE)

    cipher = AESGCM(key)

    ciphertext = cipher.encrypt(
        nonce,
        plaintext,
        associated_data,
    )

    return nonce, ciphertext


def decrypt_data(
    key,
    nonce,
    ciphertext,
    associated_data=None,
):
    """Decrypt and authenticate data."""
    if len(key) != 32:
        raise ValueError("AES-256 requires a 32-byte key")

    if len(nonce) != NONCE_SIZE:
        raise ValueError("Invalid nonce length")

    cipher = AESGCM(key)

    return cipher.decrypt(
        nonce,
        ciphertext,
        associated_data,
    )


def self_test():
    key = generate_key()

    plaintext = b"Q-IoT Sentinel telemetry"
    associated_data = b"device01"

    nonce, ciphertext = encrypt_data(
        key,
        plaintext,
        associated_data,
    )

    recovered = decrypt_data(
        key,
        nonce,
        ciphertext,
        associated_data,
    )

    if recovered != plaintext:
        raise RuntimeError("Decryption mismatch")

    tampered = bytearray(ciphertext)
    tampered[0] ^= 1

    try:
        decrypt_data(
            key,
            nonce,
            bytes(tampered),
            associated_data,
        )
    except InvalidTag:
        tamper_rejected = True
    else:
        raise RuntimeError("Tampered ciphertext accepted")

    print("AES-256-GCM: PASS")
    print("Key bytes:", len(key))
    print("Nonce bytes:", len(nonce))
    print("Plaintext bytes:", len(plaintext))
    print("Ciphertext and tag bytes:", len(ciphertext))
    print("Tampered ciphertext rejected:", tamper_rejected)


if __name__ == "__main__":
    self_test()
