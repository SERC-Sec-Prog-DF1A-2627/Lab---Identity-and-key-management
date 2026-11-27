"""Connect Flask sessions, SQLite ownership and the chosen key service."""
from datetime import timedelta
from pathlib import Path
import os
import re
import secrets
from urllib.parse import urlsplit
from uuid import UUID

import click
from dotenv import load_dotenv
from flask import Flask, abort, redirect, render_template, request, session, url_for

from . import storage
from .access import msal_client, user_from_claims
from .providers import AzureBackend, LocalBackend, ProviderError, VaultBackend

MAX_NOTE_BYTES = 120  # Fits RSA-OAEP-256 with the exercise's RSA-2048 key.
BACKENDS = {"local": LocalBackend, "azure": AzureBackend, "vault": VaultBackend}
VAULT_FIELDS = ("VAULT_ADDR", "VAULT_ROLE_ID", "VAULT_SECRET_ID",
                "VAULT_KEY_NAME", "VAULT_SECRET_NAME")
WORKLOAD_FIELDS = ("AZURE_WORKLOAD_TENANT_ID", "AZURE_WORKLOAD_CLIENT_ID",
                   "AZURE_WORKLOAD_CLIENT_SECRET")
AZURE_FIELDS = WORKLOAD_FIELDS + ("AZURE_VAULT_URL", "AZURE_KEY_NAME", "AZURE_SECRET_NAME")
ENTRA_FIELDS = ("ENTRA_TENANT_ID", "ENTRA_WEB_CLIENT_ID", "ENTRA_WEB_CLIENT_SECRET",
                "ENTRA_REDIRECT_URI")


def settings(config, required):
    missing = [name for name in required if not config.get(name)]
    if missing:
        raise ValueError("Set these variables: " + ", ".join(missing))


def configure(app):
    config = app.config
    mode = config["AUTH_MODE"]
    backend = config["BACKEND"]
    if mode not in {"demo", "entra"} or backend not in BACKENDS:
        raise ValueError("Choose AUTH_MODE demo or entra and BACKEND local, vault or azure.")

    if mode == "entra":
        settings(config, ENTRA_FIELDS + ("APP_SESSION_KEY",))
        config["ENTRA_TENANT_ID"] = str(UUID(config["ENTRA_TENANT_ID"]))
        UUID(config["ENTRA_WEB_CLIENT_ID"])
        uri = urlsplit(config["ENTRA_REDIRECT_URI"])
        if (uri.path != "/auth/callback" or uri.username or uri.password or uri.query or uri.fragment
                or not (uri.scheme == "https" and uri.hostname
                        or config["ENTRA_REDIRECT_URI"] == "http://localhost:5000/auth/callback")):
            raise ValueError("Use the registered HTTPS /auth/callback URI or the documented localhost URI.")
        config["SESSION_COOKIE_SECURE"] |= uri.scheme == "https"
        if config.get("AZURE_WORKLOAD_CLIENT_ID") and (
                config["ENTRA_WEB_CLIENT_ID"].lower() == config["AZURE_WORKLOAD_CLIENT_ID"].lower()):
            raise ValueError("Use separate Entra registrations for web sign-in and the workload.")

    if backend in {"azure", "vault"}:
        fields = AZURE_FIELDS if backend == "azure" else VAULT_FIELDS
        settings(config, fields)
        for name in fields[-2:]:
            if not re.fullmatch(r"[a-zA-Z0-9-]+", config[name]):
                raise ValueError(f"Use letters, numbers or hyphens for {name}.")
        if backend == "azure" and not re.fullmatch(
                r"https://[a-z0-9-]+\.vault\.azure\.net/?", config["AZURE_VAULT_URL"]):
            raise ValueError("Enter the HTTPS URI of the public Azure Key Vault resource.")


def create_app(overrides=None, provider=None):
    load_dotenv()
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping({key: os.getenv(key) for key in
                             ENTRA_FIELDS + AZURE_FIELDS + VAULT_FIELDS + ("APP_SESSION_KEY",)})
    app.config.update(
        AUTH_MODE=os.getenv("AUTH_MODE", "demo"),
        BACKEND=os.getenv("BACKEND", "local"),
        DATABASE=str(Path(app.instance_path) / "notes.sqlite"),
        LOCAL_KEY_FILE=Path(app.instance_path) / "fernet.key",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("APP_HTTPS") == "1",
        SESSION_REFRESH_EACH_REQUEST=False,
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30),
        MAX_CONTENT_LENGTH=8 * 1024,
    )
    app.config.update(overrides or {})
    configure(app)
    signing_key = app.config.get("APP_SESSION_KEY")
    if signing_key and len(signing_key) < 32:
        raise ValueError("Set APP_SESSION_KEY to a random value with at least 32 characters.")
    app.secret_key = signing_key or secrets.token_hex(32)
    db = app.config["DATABASE"]
    Path(db).parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    storage.initialise(db)

    backend = app.config["BACKEND"]
    if provider is None:
        provider = (LocalBackend(app.config["LOCAL_KEY_FILE"]) if backend == "local"
                    else BACKENDS[backend](app.config))
    app.extensions["notes_provider"] = provider

    def csrf_token():
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(32)
        return session["csrf"]

    def check_csrf():
        token = request.form.get("csrf", "")
        expected = session.get("csrf", "")
        if not expected or not secrets.compare_digest(token.encode(), expected.encode()):
            abort(400)

    def signed_in():
        user = session.get("user")
        if user is None:
            abort(401)
        return user

    def begin_session(user):
        session.clear()
        session.permanent = True
        session["user"] = user

    def service_call(operation, *args):
        try:
            return operation(*args)
        except ProviderError as exc:
            abort(503, description=str(exc))
        except Exception as exc:
            # SDK errors can include request details. Show only the status code.
            status = getattr(exc, "status_code", None)
            message = f"Key service returned HTTP {status}." if isinstance(status, int) else (
                "The key service request did not complete. Check the lab configuration."
            )
            abort(503, description=message)

    @app.after_request
    def no_cache(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/")
    def index():
        user = session.get("user")
        rows = storage.list_notes(db, user["owner"]) if user else []
        return render_template("index.html", user=user, notes=rows, csrf=csrf_token(),
                               auth_mode=app.config["AUTH_MODE"], backend=provider.name)

    @app.post("/demo-login")
    def demo_login():
        if app.config["AUTH_MODE"] != "demo":
            abort(404)
        check_csrf()
        person = request.form.get("person")
        if person not in {"Alex", "Sam"}:
            abort(400)
        begin_session({"owner": f"demo:{person}", "name": person})
        return redirect(url_for("index"))

    @app.get("/auth/login")
    def entra_login():
        if app.config["AUTH_MODE"] != "entra":
            abort(404)
        old_handle = session.pop("flow_handle", None)
        if old_handle:
            storage.take_flow(db, old_handle)
        try:
            flow = msal_client(app.config).initiate_auth_code_flow(
                scopes=[], redirect_uri=app.config["ENTRA_REDIRECT_URI"], response_mode="query")
            auth_uri = flow["auth_uri"]
        except Exception:
            abort(503, description="Entra sign-in could not start.")
        handle = secrets.token_urlsafe(32)
        storage.save_flow(db, handle, flow)
        session["flow_handle"] = handle
        return redirect(auth_uri)

    @app.get("/auth/callback")
    def entra_callback():
        if app.config["AUTH_MODE"] != "entra":
            abort(404)
        flow = storage.take_flow(db, session.pop("flow_handle", ""))
        if flow is None:
            abort(400, description="Start a fresh sign-in in this browser.")
        try:
            result = msal_client(app.config).acquire_token_by_auth_code_flow(
                flow, request.args.to_dict())
        except ValueError:
            abort(400, description="The sign-in response did not match this browser session.")
        except Exception:
            abort(503, description="The Entra sign-in exchange did not complete.")
        claims = result.get("id_token_claims")
        user = user_from_claims(claims, app.config["ENTRA_TENANT_ID"]) if claims else None
        if user is None:
            abort(403, description="Sign-in did not grant the Notes.Read application role.")
        begin_session(user)
        return redirect(url_for("index"))

    @app.post("/logout")
    def logout():
        check_csrf()
        handle = session.get("flow_handle")
        if handle:
            storage.take_flow(db, handle)
        session.clear()
        return redirect(url_for("index"))

    @app.post("/notes")
    def create_note():
        user = signed_in()
        check_csrf()
        body = request.form.get("body", "").strip().encode("utf-8")
        if not body or len(body) > MAX_NOTE_BYTES:
            abort(400, description=f"Enter a fictional note of 1 to {MAX_NOTE_BYTES} UTF-8 bytes.")
        key_ref, ciphertext = service_call(provider.encrypt, body)
        note_id = storage.add_note(db, user["owner"], provider.name, key_ref, ciphertext)
        return redirect(url_for("read_note", note_id=note_id))

    @app.get("/notes/<int:note_id>")
    def read_note(note_id):
        user = signed_in()
        # The owner condition is evaluated before any decryption call.
        row = storage.get_note(db, note_id, user["owner"])
        if row is None:
            abort(404)
        if row["backend"] != provider.name:
            abort(409, description="Select this record's original backend to read it.")
        cleartext = service_call(provider.decrypt, row["key_ref"], row["ciphertext"])
        return render_template("note.html", text=cleartext.decode("utf-8"),
                               note_id=note_id, backend=row["backend"], key_ref=row["key_ref"])

    @app.post("/config-check")
    def config_check():
        signed_in()
        check_csrf()
        match = service_call(provider.read_config) == "fictional-notes-config"
        return ("Configuration value matched." if match else "Configuration value differed.",
                200 if match else 409)

    @app.cli.command("check-workload")
    def check_workload():
        """Acquire a service-principal token without printing it."""
        from azure.identity import ClientSecretCredential

        try:
            settings(app.config, WORKLOAD_FIELDS)
            credential = ClientSecretCredential(
                app.config["AZURE_WORKLOAD_TENANT_ID"],
                app.config["AZURE_WORKLOAD_CLIENT_ID"],
                app.config["AZURE_WORKLOAD_CLIENT_SECRET"],
                retry_total=1, connection_timeout=5, read_timeout=8,
            )
            with credential:
                credential.get_token("https://vault.azure.net/.default")
        except Exception:
            raise click.ClickException(
                "Workload token acquisition failed. Check the three workload settings and tenant policy."
            ) from None
        click.echo("The workload acquired a token for Azure Key Vault. Resource access is a separate check.")

    return app
