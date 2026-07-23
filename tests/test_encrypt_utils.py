"""Round-trip check: generate a keypair, encrypt the clean output, decrypt it,
and confirm the bytes match. Run with: python -m tests.test_encrypt_utils
"""

import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from create_sample_file import create_sample_file
from encrypt_utils import decrypt_file, encrypt_file, generate_key_pair
from markdown_processor import process_markdowns

OUTPUT_DIR = os.path.dirname(os.path.abspath(__file__))
# Kept relative (not under OUTPUT_DIR's absolute path): gpg.exe on Windows
# parses homedir paths Unix-style and mishandles an absolute "C:\..." path.
TEST_GNUPG_HOME = "tests/gnupg_home_test"
PASSPHRASE = "test-passphrase-123"


def run():
    if os.path.exists(TEST_GNUPG_HOME):
        shutil.rmtree(TEST_GNUPG_HOME)

    sample_path = create_sample_file(os.path.join(OUTPUT_DIR, "sample_input.xlsx"))
    clean_path = os.path.join(OUTPUT_DIR, "clean_markdowns.xlsx")
    exceptions_path = os.path.join(OUTPUT_DIR, "exceptions_report.xlsx")
    process_markdowns(sample_path, clean_path, exceptions_path)

    result = generate_key_pair(
        "Test Recipient", "test@example.com", PASSPHRASE, gnupg_home=TEST_GNUPG_HOME
    )
    assert result["fingerprint"], "key generation did not return a fingerprint"

    encrypted_path = os.path.join(OUTPUT_DIR, "clean_markdowns.xlsx.gpg")
    encrypt_file(clean_path, encrypted_path, result["fingerprint"], gnupg_home=TEST_GNUPG_HOME)
    assert os.path.exists(encrypted_path)

    with open(encrypted_path, "rb") as f:
        encrypted_bytes = f.read()
    assert encrypted_bytes.startswith(b"-----BEGIN PGP MESSAGE") or encrypted_bytes[:1] != b"P", (
        "encrypted output should not look like a plain xlsx (PK zip header)"
    )

    decrypted_path = os.path.join(OUTPUT_DIR, "clean_markdowns_decrypted.xlsx")
    decrypt_file(encrypted_path, decrypted_path, PASSPHRASE, gnupg_home=TEST_GNUPG_HOME)

    with open(clean_path, "rb") as f:
        original_bytes = f.read()
    with open(decrypted_path, "rb") as f:
        roundtrip_bytes = f.read()
    assert original_bytes == roundtrip_bytes, "decrypted file does not match the original"

    print("All checks passed.")
    print(f"Fingerprint: {result['fingerprint']}")
    print(f"Encrypted file: {encrypted_path}")
    print(f"Decrypted file matches original: {clean_path}")

    shutil.rmtree(TEST_GNUPG_HOME)


if __name__ == "__main__":
    run()
