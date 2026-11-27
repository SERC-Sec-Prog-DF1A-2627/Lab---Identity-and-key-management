"""Run a local key rotation model using OpenSSL and one short fictional note."""

from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from subprocess import CalledProcessError, run
from tempfile import TemporaryDirectory

NOTE = b"Room B at 10"
OAEP = ["-pkeyopt", "rsa_padding_mode:oaep",
        "-pkeyopt", "rsa_oaep_md:sha256", "-pkeyopt", "rsa_mgf1_md:sha256"]


@dataclass(frozen=True)
class Record:
    ciphertext: bytes
    version: str


def create_key(directory: Path, version: str) -> tuple[Path, Path]:
    private = directory / f"{version}.pem"
    public = directory / f"{version}.pub.pem"
    run(["openssl", "genpkey", "-algorithm", "RSA",
         "-pkeyopt", "rsa_keygen_bits:2048", "-out", str(private)],
        check=True, capture_output=True)
    run(["openssl", "pkey", "-in", str(private), "-pubout", "-out", str(public)],
        check=True, capture_output=True)
    return private, public


def encrypt(plaintext: bytes, version: str, public: Path) -> Record:
    result = run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", str(public), *OAEP],
                 input=plaintext, check=True, capture_output=True)
    return Record(result.stdout, version)


def decrypt(ciphertext: bytes, private: Path) -> bytes:
    result = run(["openssl", "pkeyutl", "-decrypt", "-inkey", str(private), *OAEP],
                 input=ciphertext, check=True, capture_output=True)
    return result.stdout


def main() -> None:
    with TemporaryDirectory(prefix="notes-model-") as folder:
        directory = Path(folder)
        private_v1, public_v1 = create_key(directory, "v1")
        old = encrypt(NOTE, "v1", public_v1)
        original_digest = sha256(old.ciphertext).digest()
        print("Old v1 note matched before rotation:", decrypt(old.ciphertext, private_v1) == NOTE)

        # Rotation adds a key version and selects it for new writes.
        private_v2, public_v2 = create_key(directory, "v2")
        keys_for_reading = {"v1": private_v1, "v2": private_v2}
        new = encrypt(NOTE, "v2", public_v2)
        print("Current version for new writes:", new.version)
        print("New note matched:", decrypt(new.ciphertext, keys_for_reading[new.version]) == NOTE)
        try:
            decrypt(old.ciphertext, private_v2)
        except CalledProcessError:
            print("Old ciphertext with current v2 key: decrypt rejected")
        else:
            raise RuntimeError("Expected v2 to fail when decrypting a v1 record.")

        recovered = decrypt(old.ciphertext, keys_for_reading[old.version])
        print("Old note matched using stored v1:", recovered == NOTE)

        # A migration creates a replacement record with its own version field.
        migrated = encrypt(recovered, "v2", public_v2)
        print("Migrated record used:", migrated.version)
        print("Migrated note matched:",
              decrypt(migrated.ciphertext, keys_for_reading[migrated.version]) == NOTE)
        print("Original ciphertext digest unchanged:", sha256(old.ciphertext).digest() == original_digest)


if __name__ == "__main__":
    main()
