
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
import os

def encrypt_file(input_file_path, output_file_path, key):
    with open(input_file_path, 'rb') as f:
        plaintext = f.read()

    # Generate a random IV (Initialization Vector)
    iv = os.urandom(16)

    # Create a cipher object
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())

    # Create a padder for PKCS7 padding
    padder = padding.PKCS7(128).padder()

    # Encrypt the plaintext
    encryptor = cipher.encryptor()
    ciphertext = encryptor.update(padder.update(plaintext) + padder.finalize()) + encryptor.finalize()

    # Write the IV and ciphertext to the output file
    with open(output_file_path, 'wb') as f:
        f.write(iv + ciphertext)

def decrypt_file(input_file_path, output_file_path, key):
    with open(input_file_path, 'rb') as f:
        data = f.read()

    # Extract the IV and ciphertext from the file
    iv = data[:16]
    ciphertext = data[16:]

    # Create a cipher object
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv), backend=default_backend())

    # Decrypt the ciphertext
    decryptor = cipher.decryptor()
    decrypted_data = decryptor.update(ciphertext) + decryptor.finalize()

    # Create an unpadder for PKCS7 padding
    unpadder = padding.PKCS7(128).unpadder()

    # Unpad the decrypted data
    unpadded_data = unpadder.update(decrypted_data) + unpadder.finalize()

    # Write the result to the output file
    with open(output_file_path, 'wb') as f:
        f.write(unpadded_data)

if __name__ == "__main__":
    encryption_key = b'your_key'  # Replace with your actual encryption key

    # Encrypt the file
    input_file_path = 'input_file.txt'
    encrypted_file_path = 'encrypted_file.enc'
    encrypt_file(input_file_path, encrypted_file_path, encryption_key)

    # Decrypt the file
    decrypted_file_path = 'decrypted_file.txt'
    decrypt_file(encrypted_file_path, decrypted_file_path, encryption_key)
