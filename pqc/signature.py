
"""ML-DSA-65 digital signatures for Q-IoT Sentinel."""

from pqcrypto.sign import ml_dsa_65


ALGORITHM = "ML-DSA-65"


def generate_keypair():
    """Generate signing and verification keys."""
    keypair = ml_dsa_65.keygen()

    if hasattr(keypair, "public_key"):
        return bytes(keypair.public_key), bytes(keypair.secret_key)

    public_key, secret_key = keypair
    return bytes(public_key), bytes(secret_key)


def sign_message(secret_key, message):
    """Create a digital signature."""
    key = ml_dsa_65.SecretKey(secret_key)

    return bytes(key.sign(message))


def verify_signature(public_key, message, signature):
    """Verify a digital signature."""
    try:
        key = ml_dsa_65.PublicKey(public_key)

        result = key.verify(message, signature)

        return result is not False

    except ValueError:
        return False

    except Exception as error:
        if type(error).__name__ == "InvalidSignatureError":
            return False

        raise


def self_test():
    print("=" * 50)
    print("Q-IoT Sentinel | ML-DSA-65")
    print("=" * 50)

    public_key, secret_key = generate_keypair()

    message = b"Q-IoT Sentinel test telemetry"

    signature = sign_message(
        secret_key,
        message,
    )

    valid = verify_signature(
        public_key,
        message,
        signature,
    )

    tampered_valid = verify_signature(
        public_key,
        message + b" modified",
        signature,
    )

    if not valid:
        raise RuntimeError("Valid signature rejected")

    if tampered_valid:
        raise RuntimeError("Modified message accepted")

    print("ML-DSA-65: PASS")
    print("Public key bytes:", len(public_key))
    print("Secret key bytes:", len(secret_key))
    print("Signature bytes:", len(signature))
    print("Valid signature:", valid)
    print("Tampered message accepted:", tampered_valid)
    print("=" * 50)


if __name__ == "__main__":
    self_test()
