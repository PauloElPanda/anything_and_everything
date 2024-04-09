
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import padding

def sign_file(private_key_path, file_path, signature_path):

    # Load private key
    with open(private_key_path, "rb") as key_file:
        private_key = serialization.load_pem_private_key(
            key_file.read(),
            password=None,
            backend=default_backend()
        )

    # Read file content
    with open(file_path, "rb") as file:
        file_content = file.read()

    # Generate SHA-256 hash of the file content
    hasher = hashes.Hash(hashes.SHA256(), backend=default_backend())
    hasher.update(file_content)
    digest = hasher.finalize()

    # Sign the hash using the private key
    signature = private_key.sign(
        digest,
        padding.PSS(
            mgf=padding.MGF1(hashes.SHA256()),
            salt_length=padding.PSS.MAX_LENGTH
        ),
        hashes.SHA256()
    )

    # Save the signature to a file
    with open(signature_path, "wb") as signature_file:
        signature_file.write(signature)

    print(f"Signature created successfully at '{signature_path}'.")


def verify_signature(public_key_path, file_path, signature_path):

    # Load public key
    with open(public_key_path, "rb") as key_file:
        public_key = serialization.load_pem_public_key(
            key_file.read(),
            backend=default_backend()
        )

    # Read file content
    with open(file_path, "rb") as file:
        file_content = file.read()

    # Generate SHA-256 hash of the file content
    hasher = hashes.Hash(hashes.SHA256(), backend=default_backend())
    hasher.update(file_content)
    digest = hasher.finalize()

    # Read the signature from file
    with open(signature_path, "rb") as signature_file:
        signature = signature_file.read()

    try:
        # Verify the signature
        public_key.verify(
            signature,
            digest,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )
        print("Signature is valid.")
    except Exception as e:
        print(f"Signature verification failed: {e}")


# Example usage:
private_key_path = "private_key.pem"
file_to_sign_path = "encrypted_file.enc"
signature_path = "signature.sign"

# Sign the file
sign_file(private_key_path, file_to_sign_path, signature_path)

# Verify the signature
public_key_path = "public_key.pem"
verify_signature(public_key_path, file_to_sign_path, signature_path)
