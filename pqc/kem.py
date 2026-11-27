
"""ML-KEM-768 key encapsulation for Q-IoT Sentinel."""

from hmac import compare_digest

from pqcrypto.kem import ml_kem_768
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


ALGORITHM = "ML-KEM-768"


def generate_keypair():
    """Generate a public and secret key."""
    keypair = ml_kem_768.keygen()

    if hasattr(keypair, "public_key"):
        return bytes(keypair.public_key), bytes(keypair.secret_key)

    public_key, secret_key = keypair
    return bytes(public_key), bytes(secret_key)


def encapsulate(public_key):
    """Establish a shared secret using a public key."""
    key = ml_kem_768.PublicKey(public_key)

    result = key.encaps()

    return bytes(result.ciphertext), bytes(result.shared_secret)


def decapsulate(secret_key, ciphertext):
    """Recover the shared secret using the secret key."""
    key = ml_kem_768.SecretKey(secret_key)

    return bytes(key.decaps(ciphertext))


def derive_session_key(shared_secret, salt=None):
    """Derive a 256-bit AES session key."""
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        info=b"Q-IoT-Sentinel-PQC-Lab-v1",
    ).derive(shared_secret)


def self_test():
    print("=" * 50)
    print("Q-IoT Sentinel | ML-KEM-768")
    print("=" * 50)

    public_key, secret_key = generate_keypair()

    ciphertext, sender_secret = encapsulate(public_key)

    receiver_secret = decapsulate(
        secret_key,
        ciphertext,
    )

    sender_key = derive_session_key(sender_secret)
    receiver_key = derive_session_key(receiver_secret)

    if not compare_digest(sender_secret, receiver_secret):
        raise RuntimeError("Shared secret mismatch")

    if not compare_digest(sender_key, receiver_key):
        raise RuntimeError("Session key mismatch")

    print("ML-KEM-768: PASS")
    print("Public key bytes:", len(public_key))
    print("Secret key bytes:", len(secret_key))
    print("Ciphertext bytes:", len(ciphertext))
    print("Shared secret bytes:", len(sender_secret))
    print("Session key bytes:", len(sender_key))
    print("Shared secrets match: True")
    print("Session keys match: True")
    print("=" * 50)


if __name__ == "__main__":
    self_test()
