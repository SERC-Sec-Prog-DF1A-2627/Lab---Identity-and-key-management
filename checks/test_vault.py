import base64
import unittest
from unittest.mock import patch

from secure_notes.providers import ProviderError, VaultBackend


class VaultTests(unittest.TestCase):
    def test_service_calls_use_scoped_token_and_versioned_record(self):
        adapter = VaultBackend({"VAULT_ADDR": "http://127.0.0.1:8200",
                                "VAULT_ROLE_ID": "fixture-role", "VAULT_SECRET_ID": "fixture-secret",
                                "VAULT_KEY_NAME": "notes-key", "VAULT_SECRET_NAME": "notes-config"})
        with patch.object(adapter, "request", side_effect=[
            {"auth": {"client_token": "fictional-workload"}},
            {"data": {"data": {"token": "fictional-notes-config"}}},
            {"data": {"ciphertext": "vault:v1:fictional"}},
            {"data": {"plaintext": base64.b64encode(b"Room B").decode()}},
        ]) as request:
            self.assertEqual(adapter.read_config(), "fictional-notes-config")
            reference, ciphertext = adapter.encrypt(b"Room B")
            self.assertEqual(reference, "transit/notes-key:vault:v1")
            self.assertEqual(adapter.decrypt(reference, ciphertext), b"Room B")
            with self.assertRaises(ProviderError):
                adapter.decrypt("transit/other-key:vault:v1", ciphertext)
            self.assertEqual(request.call_count, 4)
            self.assertEqual(request.call_args_list[0].args[0], "auth/approle/login")
            self.assertEqual(request.call_args_list[1].args[0], "secret/data/notes-config")
            self.assertEqual(request.call_args_list[1].kwargs["token"], "fictional-workload")
            self.assertEqual(request.call_args_list[3].args[0], "transit/decrypt/notes-key")
