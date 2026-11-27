"""Run with: python -m unittest discover -s checks -v"""
import re
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

from secure_notes import storage
from secure_notes.access import user_from_claims
from secure_notes.web import create_app

TENANT = "1c411bc7-d603-4ea3-9d5d-a77202ecb0ea"


class AppTests(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        root = Path(self.folder.name)
        self.config = {"AUTH_MODE": "demo", "BACKEND": "local", "TESTING": True,
                       "DATABASE": str(root / "test.sqlite"),
                       "LOCAL_KEY_FILE": root / "test.key",
                       "SESSION_COOKIE_SECURE": False, "APP_SESSION_KEY": None}
        self.app = create_app(self.config)
        self.client = self.app.test_client()

    def form(self, path, **fields):
        page = self.client.get("/").get_data(as_text=True)
        fields["csrf"] = re.search(r'name="csrf" value="([^"]+)"', page)[1]
        return self.client.post(path, data=fields)

    def test_owner_filter_precedes_decrypt(self):
        self.form("/demo-login", person="Alex")
        location = self.form("/notes", body="Café room B").location
        self.assertIn("Café room B", self.client.get(location).get_data(as_text=True))
        row = storage.get_note(self.config["DATABASE"], 1, "demo:Alex")
        self.assertNotIn("Café room B".encode(), row["ciphertext"])
        self.assertEqual(row["key_ref"], "local:v1")

        self.form("/demo-login", person="Sam")
        with patch.object(self.app.extensions["notes_provider"], "decrypt") as decrypt:
            self.assertEqual(self.client.get(location).status_code, 404)
            decrypt.assert_not_called()

    def test_authenticated_post_has_csrf_check(self):
        self.assertEqual(self.client.post("/notes", data={"body": "Room B"}).status_code, 401)
        self.form("/demo-login", person="Alex")
        self.assertEqual(self.client.post("/notes", data={"body": "Room B"}).status_code, 400)
        self.assertEqual(self.form("/notes", body="é" * 61).status_code, 400)
        self.assertIn(b"Configuration value matched", self.form("/config-check").data)

    def test_provider_failure_does_not_save_plaintext(self):
        self.form("/demo-login", person="Alex")
        adapter = self.app.extensions["notes_provider"]
        with patch.object(adapter, "encrypt", side_effect=RuntimeError("upstream details")):
            result = self.form("/notes", body="Room B")
        self.assertEqual(result.status_code, 503)
        self.assertNotIn(b"upstream details", result.data)
        self.assertEqual(storage.list_notes(self.config["DATABASE"], "demo:Alex"), [])

    def test_verified_claim_mapping(self):
        claims = {"tid": TENANT, "oid": "alex-id", "name": "Alex", "roles": ["Notes.Read"]}
        self.assertEqual(user_from_claims(claims, TENANT)["owner"], f"entra:{TENANT}:alex-id")
        self.assertIsNone(user_from_claims({**claims, "roles": []}, TENANT))
        self.assertIsNone(user_from_claims({**claims, "tid": "other"}, TENANT))

    def test_entra_callback_uses_one_server_side_flow(self):
        config = {**self.config, "AUTH_MODE": "entra", "APP_SESSION_KEY": "s" * 64,
                  "ENTRA_TENANT_ID": TENANT,
                  "ENTRA_WEB_CLIENT_ID": "cd09577a-4781-4a6c-9d28-4e632602fe92",
                  "ENTRA_WEB_CLIENT_SECRET": "test-double-only",
                  "ENTRA_REDIRECT_URI": "http://localhost:5000/auth/callback"}
        self.app = create_app(config)
        self.client = self.app.test_client()
        identity = Mock()
        flow = {"auth_uri": "https://login.microsoftonline.com/example", "state": "test-state",
                "code_verifier": "server-only"}
        identity.initiate_auth_code_flow.return_value = flow
        identity.acquire_token_by_auth_code_flow.return_value = {
            "id_token_claims": {"tid": TENANT, "oid": "alex-id",
                                "roles": ["Notes.Read"], "name": "Alex"}}
        with patch("secure_notes.web.msal_client", return_value=identity):
            self.assertEqual(urlsplit(self.client.get("/auth/login").location).scheme, "https")
            with self.client.session_transaction() as sess:
                self.assertIn("flow_handle", sess)
                self.assertNotIn("code_verifier", sess)
            result = self.client.get("/auth/callback?code=sample&state=test-state")
            self.assertEqual(result.status_code, 302)
            identity.acquire_token_by_auth_code_flow.assert_called_once_with(
                flow, {"code": "sample", "state": "test-state"})
            self.assertIn(b"Signed in as Alex", self.client.get("/").data)
            self.assertEqual(self.client.get("/auth/callback?code=again").status_code, 400)
            self.assertEqual(self.form("/demo-login", person="Alex").status_code, 404)


if __name__ == "__main__":
    unittest.main()
