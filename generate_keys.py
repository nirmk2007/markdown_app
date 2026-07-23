"""One-time script to generate a GPG keypair for encrypting outgoing reports.

Run this once, then:
  - Give keys/public_key.asc to your own app (it only needs the public key to encrypt).
  - Store keys/private_key.asc and the passphrase somewhere safe (a secrets
    manager or the recipient's own machine) — never commit it to git. Only
    whoever holds the private key can decrypt the files you send.
"""

import argparse
import os

from encrypt_utils import generate_key_pair

KEYS_DIR = "keys"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", required=True, help="Key owner's name")
    parser.add_argument("--email", required=True, help="Key owner's email")
    parser.add_argument("--passphrase", required=True, help="Passphrase protecting the private key")
    args = parser.parse_args()

    os.makedirs(KEYS_DIR, exist_ok=True)

    result = generate_key_pair(args.name, args.email, args.passphrase)

    public_key_path = os.path.join(KEYS_DIR, "public_key.asc")
    private_key_path = os.path.join(KEYS_DIR, "private_key.asc")

    with open(public_key_path, "w") as f:
        f.write(result["public_key"])
    with open(private_key_path, "w") as f:
        f.write(result["private_key"])

    print(f"Fingerprint: {result['fingerprint']}")
    print(f"Public key written to  {public_key_path}  (safe to share/commit)")
    print(f"Private key written to {private_key_path}  (KEEP SECRET, do not commit)")


if __name__ == "__main__":
    main()
