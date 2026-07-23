"""GPG key generation and file encryption for the cleaned markdown report."""

import os
import shutil
import uuid

import gnupg

DEFAULT_GNUPG_HOME = "gnupg_home"
# Ephemeral keyrings (see decrypt_bytes) live here, relative to the cwd.
EPHEMERAL_GNUPG_ROOT = ".gnupg_tmp"


def _gpg(gnupg_home: str = DEFAULT_GNUPG_HOME) -> gnupg.GPG:
    os.makedirs(gnupg_home, exist_ok=True)
    # On Windows, the bundled gpg.exe (MSYS-built) and python-gnupg's own
    # directory check disagree on how to resolve an OS-absolute path, so an
    # absolute gnupg_home breaks one side or the other. A path relative to
    # the current working directory resolves the same way for both — keep
    # gnupg_home relative (this is also how DEFAULT_GNUPG_HOME is used).
    return gnupg.GPG(gnupghome=gnupg_home)


def generate_key_pair(
    name: str,
    email: str,
    passphrase: str,
    gnupg_home: str = DEFAULT_GNUPG_HOME,
    key_length: int = 4096,
) -> dict:
    """Generate an RSA keypair and return its fingerprint plus exported
    public/private key text. Save the private key somewhere safe (a secrets
    manager, not git) — whoever holds it can decrypt every file you send."""
    gpg = _gpg(gnupg_home)
    key_input = gpg.gen_key_input(
        name_real=name,
        name_email=email,
        passphrase=passphrase,
        key_type="RSA",
        key_length=key_length,
    )
    key = gpg.gen_key(key_input)
    if not key.fingerprint:
        raise RuntimeError(f"Key generation failed: {key.status}")

    public_key = gpg.export_keys(key.fingerprint)
    private_key = gpg.export_keys(key.fingerprint, secret=True, passphrase=passphrase)

    return {
        "fingerprint": key.fingerprint,
        "public_key": public_key,
        "private_key": private_key,
    }


def import_public_key(public_key_text: str, gnupg_home: str = DEFAULT_GNUPG_HOME) -> str:
    """Import a recipient's public key and return its fingerprint."""
    gpg = _gpg(gnupg_home)
    result = gpg.import_keys(public_key_text)
    if not result.fingerprints:
        raise ValueError("No valid public key found in the provided text")
    return result.fingerprints[0]


def encrypt_file(
    input_path: str,
    output_path: str,
    recipient_fingerprint: str,
    gnupg_home: str = DEFAULT_GNUPG_HOME,
) -> str:
    """Encrypt input_path for recipient_fingerprint, writing an OpenPGP
    (.gpg) file to output_path."""
    gpg = _gpg(gnupg_home)
    with open(input_path, "rb") as f:
        status = gpg.encrypt_file(
            f,
            recipients=[recipient_fingerprint],
            output=output_path,
            always_trust=True,
        )
    if not status.ok:
        raise RuntimeError(f"Encryption failed: {status.status}")
    return output_path


def encrypt_bytes(
    data: bytes,
    recipient_fingerprint: str,
    gnupg_home: str = DEFAULT_GNUPG_HOME,
) -> bytes:
    """Encrypt raw bytes in memory and return the encrypted bytes."""
    gpg = _gpg(gnupg_home)
    status = gpg.encrypt(
        data,
        recipients=[recipient_fingerprint],
        always_trust=True,
    )
    if not status.ok:
        raise RuntimeError(f"Encryption failed: {status.status}")
    return status.data


def decrypt_file(
    input_path: str,
    output_path: str,
    passphrase: str,
    gnupg_home: str = DEFAULT_GNUPG_HOME,
) -> str:
    """Decrypt input_path using a private key already present in gnupg_home."""
    gpg = _gpg(gnupg_home)
    with open(input_path, "rb") as f:
        status = gpg.decrypt_file(f, passphrase=passphrase, output=output_path)
    if not status.ok:
        raise RuntimeError(f"Decryption failed: {status.status}")
    return output_path


def decrypt_bytes(data: bytes, private_key_text: str, passphrase: str) -> bytes:
    """Decrypt bytes using a private key supplied at call time.

    Uses a throwaway keyring (deleted immediately after) so the private key
    is never persisted on disk — safe to call from a shared/multi-user app.
    """
    tmp_gnupg_home = os.path.join(EPHEMERAL_GNUPG_ROOT, uuid.uuid4().hex)
    try:
        gpg = _gpg(tmp_gnupg_home)
        import_result = gpg.import_keys(private_key_text)
        if not import_result.fingerprints:
            raise ValueError("No valid private key found in the provided text")

        status = gpg.decrypt(data, passphrase=passphrase)
        if not status.ok:
            raise RuntimeError(f"Decryption failed: {status.status}")
        return status.data
    finally:
        shutil.rmtree(tmp_gnupg_home, ignore_errors=True)
