"""Provider interface. All adapters return (key reference, ciphertext bytes)."""
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
import base64
import binascii
import json
import re

from cryptography.fernet import Fernet, InvalidToken


class ProviderError(Exception):
    """A safe message for the caller. Do not render upstream payloads."""


class LocalBackend:
    name = "local"

    def __init__(self, key_file):
        if not key_file.exists():
            try:
                with key_file.open("xb") as file:
                    file.write(Fernet.generate_key())
                key_file.chmod(0o600)
            except FileExistsError:
                pass
        self.box = Fernet(key_file.read_bytes())

    def read_config(self):
        return "fictional-notes-config"

    def encrypt(self, plaintext):
        return "local:v1", self.box.encrypt(plaintext)

    def decrypt(self, key_ref, ciphertext):
        if key_ref != "local:v1":
            raise ProviderError("The local key reference is unavailable.")
        try:
            return self.box.decrypt(ciphertext)
        except InvalidToken as exc:
            raise ProviderError("The note could not be decrypted.") from exc


class AzureBackend:
    name = "azure"

    def __init__(self, config):
        from azure.identity import ClientSecretCredential
        from azure.keyvault.keys import KeyClient
        from azure.keyvault.secrets import SecretClient

        # These are the workload registration's values. They are separate from MSAL.
        self.credential = ClientSecretCredential(
            tenant_id=config["AZURE_WORKLOAD_TENANT_ID"],
            client_id=config["AZURE_WORKLOAD_CLIENT_ID"],
            client_secret=config["AZURE_WORKLOAD_CLIENT_SECRET"],
            retry_total=1,
            connection_timeout=5,
            read_timeout=8,
        )
        self.vault_url = config["AZURE_VAULT_URL"].rstrip("/")
        self.key_name = config["AZURE_KEY_NAME"]
        self.secret_name = config["AZURE_SECRET_NAME"]
        self.secrets = SecretClient(self.vault_url, self.credential, retry_total=1,
                                    connection_timeout=5, read_timeout=8)
        self.keys = KeyClient(self.vault_url, self.credential, retry_total=1,
                              connection_timeout=5, read_timeout=8)

    def read_config(self):
        return self.secrets.get_secret(self.secret_name).value

    def crypto_client(self, key_ref):
        from azure.keyvault.keys.crypto import CryptographyClient

        prefix = f"{self.vault_url}/keys/{self.key_name}/"
        if not key_ref.startswith(prefix) or not re.fullmatch(r"[0-9a-fA-F]{32}", key_ref[len(prefix):]):
            raise ProviderError("The saved Azure key reference is unavailable.")
        return CryptographyClient(key_ref, self.credential, retry_total=1,
                                  connection_timeout=5, read_timeout=8)

    def encrypt(self, plaintext):
        from azure.keyvault.keys.crypto import EncryptionAlgorithm

        # The versionless get resolves the current version before this write.
        key_ref = self.keys.get_key(self.key_name).id
        result = self.crypto_client(key_ref).encrypt(EncryptionAlgorithm.rsa_oaep_256, plaintext)
        return key_ref, result.ciphertext

    def decrypt(self, key_ref, ciphertext):
        from azure.keyvault.keys.crypto import EncryptionAlgorithm

        # Read from the versioned URI stored with this record.
        return self.crypto_client(key_ref).decrypt(
            EncryptionAlgorithm.rsa_oaep_256, ciphertext
        ).plaintext


class NoRedirects(HTTPRedirectHandler):
    """Avoid sending the lab's Vault token in a redirected request."""

    def redirect_request(self, *args, **kwargs):
        return None


class VaultBackend:
    name = "vault"

    def __init__(self, config):
        self.address = config["VAULT_ADDR"].rstrip("/")
        url = urlsplit(self.address)
        if (url.hostname is None or url.username or url.password or url.path or
                url.query or url.fragment or
                (url.scheme != "https" and self.address != "http://127.0.0.1:8200")):
            raise ValueError("Use HTTPS or the lab's exact Vault loopback address.")
        self.role_id = config["VAULT_ROLE_ID"]
        self.secret_id = config["VAULT_SECRET_ID"]
        self.key_name = config["VAULT_KEY_NAME"]
        self.secret_name = config["VAULT_SECRET_NAME"]
        self.token = None
        self.http = build_opener(NoRedirects())

    def request(self, path, payload=None, token=None):
        headers = {"Accept": "application/json"}
        if token:
            headers["X-Vault-Token"] = token
        data = None
        if payload is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(payload).encode()
        request = Request(f"{self.address}/v1/{path}", data=data, headers=headers)
        try:
            with self.http.open(request, timeout=8) as response:
                return json.load(response)
        except HTTPError as exc:
            raise ProviderError(f"Vault returned HTTP {exc.code} for this request.") from exc
        except (URLError, TimeoutError, ValueError) as exc:
            raise ProviderError("The Vault API could not complete the request.") from exc

    def call(self, path, payload=None):
        if not self.token:
            # AppRole login exchanges workload credentials for a scoped service token.
            login = self.request("auth/approle/login", {
                "role_id": self.role_id, "secret_id": self.secret_id,
            })
            self.token = login["auth"]["client_token"]
        return self.request(path, payload, token=self.token)

    def read_config(self):
        return self.call(f"secret/data/{self.secret_name}")["data"]["data"]["token"]

    def encrypt(self, plaintext):
        encoded = base64.b64encode(plaintext).decode("ascii")
        result = self.call(f"transit/encrypt/{self.key_name}", {"plaintext": encoded})
        ciphertext = result["data"]["ciphertext"]
        prefix = ":".join(ciphertext.split(":")[:2])
        return f"transit/{self.key_name}:{prefix}", ciphertext.encode("ascii")

    def decrypt(self, key_ref, ciphertext):
        try:
            value = ciphertext.decode("ascii")
            prefix = ":".join(value.split(":")[:2])
            if key_ref != f"transit/{self.key_name}:{prefix}":
                raise ProviderError("The saved Vault key reference is unavailable.")
            result = self.call(f"transit/decrypt/{self.key_name}", {"ciphertext": value})
            return base64.b64decode(result["data"]["plaintext"], validate=True)
        except (UnicodeError, binascii.Error) as exc:
            raise ProviderError("The Vault ciphertext could not be read.") from exc
