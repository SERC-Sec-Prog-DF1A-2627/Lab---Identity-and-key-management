"""Check Azure adapter wiring with client doubles and no Azure account."""
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from secure_notes.providers import AzureBackend


class AzureTests(unittest.TestCase):
    def test_rotation_resolves_current_key_for_write_and_saved_key_for_read(self):
        base = "https://notes-lab.vault.azure.net"
        older = f"{base}/keys/notes-key/" + "a" * 32
        current = f"{base}/keys/notes-key/" + "b" * 32
        crypto = Mock()
        crypto.encrypt.return_value = SimpleNamespace(ciphertext=b"new-ciphertext")
        crypto.decrypt.return_value = SimpleNamespace(plaintext=b"Room B")
        keys = Mock()
        keys.get_key.return_value = SimpleNamespace(id=current)
        secrets = Mock()
        secrets.get_secret.return_value = SimpleNamespace(value="fictional-notes-config")
        modules = {
            "azure.identity": ModuleType("azure.identity"),
            "azure.keyvault.keys": ModuleType("azure.keyvault.keys"),
            "azure.keyvault.keys.crypto": ModuleType("azure.keyvault.keys.crypto"),
            "azure.keyvault.secrets": ModuleType("azure.keyvault.secrets"),
        }
        modules["azure.identity"].ClientSecretCredential = Mock()
        modules["azure.keyvault.keys"].KeyClient = Mock(return_value=keys)
        modules["azure.keyvault.secrets"].SecretClient = Mock(return_value=secrets)
        crypto_module = modules["azure.keyvault.keys.crypto"]
        crypto_module.CryptographyClient = Mock(return_value=crypto)
        crypto_module.EncryptionAlgorithm = SimpleNamespace(rsa_oaep_256="test-oaep")

        config = {"AZURE_WORKLOAD_TENANT_ID": "fixture-tenant",
                  "AZURE_WORKLOAD_CLIENT_ID": "fixture-workload-client",
                  "AZURE_WORKLOAD_CLIENT_SECRET": "fixture-workload-secret",
                  "AZURE_VAULT_URL": base,
                  "AZURE_KEY_NAME": "notes-key",
                  "AZURE_SECRET_NAME": "notes-config"}
        with patch.dict("sys.modules", modules):
            adapter = AzureBackend(config)
            self.assertEqual(adapter.read_config(), "fictional-notes-config")
            self.assertEqual(adapter.encrypt(b"Room B"), (current, b"new-ciphertext"))
            self.assertEqual(adapter.decrypt(older, b"old-ciphertext"), b"Room B")
        keys.get_key.assert_called_once_with("notes-key")
        secrets.get_secret.assert_called_once_with("notes-config")
        calls = crypto_module.CryptographyClient.call_args_list
        self.assertEqual([call.args[0] for call in calls], [current, older])
        self.assertTrue(all(call.args[1] is adapter.credential for call in calls))
        crypto.decrypt.assert_called_once_with("test-oaep", b"old-ciphertext")


if __name__ == "__main__":
    unittest.main()
