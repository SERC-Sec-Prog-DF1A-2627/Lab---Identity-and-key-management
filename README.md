# College Secure Notes

## Block 2 · Identity and key management

A college application stores fictional staff notes. A human signs in and can read their own notes. The application has its own identity for services such as the secrets store. Your job is to set up or reason about those identities, then find out whether an encrypted note survives key rotation.

This block is for Level 6. Each lab has its own inputs and can start from scratch. You can complete it without the Block 1 app, a previous lab, another student's account or any existing cloud resources. Use fictional values throughout.

| Minutes | Work |
|---|---|
| 0–12 | Lecturer introduction. Catching up? Read **Core ideas** below. |
| 12–27 | [Group activity · Who needs which permission?](activity.md) |
| 27–57 | [Lab 1 · Microsoft Entra ID](labs-1/1-entra.md). If tenant creation or permissions block you, use the included Entra case. |
| 57–102 | Choose **one** key lab. [Lab 2V · HashiCorp Vault](labs-1/2v-vault.md) or [Lab 2A · Azure Key Vault](labs-1/2a-azure.md). [Local key lab](labs-1/2-local.md) covers the rotation and recovery questions when both services are unavailable. |
| 102–115 | [Apply the results to the notes app](evidence-1.md#design-task) on your own. |
| 115–120 | Complete the [individual exit check](evidence-1.md#exit-check). |

## Core ideas

Microsoft Entra ID uses a **tenant** as a directory boundary. A **user** represents a person. An **app registration** defines an application and its roles. A **service principal** represents that application in a particular tenant and is the identity to which service access can be granted. An Azure subscription contains resources and is associated with an Entra tenant. Lab 1 uses directory and application access settings. Lab 2A uses Azure resource roles in whichever tenant already owns your permitted subscription.

A secrets store supplies a value such as an application credential. A managed key service can perform encryption or decryption while retaining the secret or private key material. A rotation changes the version made available for new encryption. An old record can still be readable if the required key version remains available. Migration changes what you store, such as replacing ciphertext or the wrapped data key and its reference.

## Start your workspace

Open your own Classroom50 repository in a Codespace, or extract this ZIP and use a local folder. Open the repository root, where this README lives. Python 3 uses its standard library here. The local key exercise additionally uses OpenSSL. A browser is sufficient for the Entra portal and its printed case. The live vaults require their own vendor CLI as described in the lab.

For cloud preflight, give tenant creation up to eight minutes and a key service up to ten minutes to reach its first successful operation. Switch to the case or local route if class time is running short. An Azure sign-in alone does not provide permission to create a tenant, deploy a vault or assign Azure resource roles. Use your existing authorised subscription and credits for the optional Azure Key Vault route.

Fill in [evidence-1.md](evidence-1.md). Label each result **Live**, **Local model**, **Case evidence**, or **Blocked**. Keep passwords, tokens, account IDs, sign-in screens, secret values and private keys out of your submission.

---

## Block 2 app integration exercises

Use these exercises after the Block 2 identity and key management labs or as an independent practical. Each exercise starts with the same Flask/Jinja/SQLite application and runs without completing another exercise. The app uses the fictional note **Room B at 10**. It has entry points for both browser identity and a separate workload identity.

| Exercise | Live integration | Independent starting mode |
|---|---|---|
| [I1 · Entra user sign-in](labs-2/i1-entra-user.md) | Microsoft Authentication Library for Python (MSAL) and an Entra app role | Entra + local encryption |
| [I2 · Entra service principal](labs-2/i2-entra-workload.md) | Azure Identity’s `ClientSecretCredential` acquires an app-only token for the workload | Demo users + local encryption |
| [I3 · HashiCorp Vault](labs-2/i3-vault-app.md) | Vault HTTP API for AppRole sign-in, KV v2 and Transit | Demo users + Vault |
| [I4 · Azure Key Vault](labs-2/i4-azure-app.md) | Azure Identity, Key Vault Secrets and Key Vault Keys SDKs | Demo users + Azure Key Vault |

A complete browser-and-vault run takes two distinct identity settings. For example, set `AUTH_MODE=entra` and `BACKEND=azure` after the separate checks succeed, using **two** Entra app registrations. For HashiCorp Vault, keep the web registration for people and use a Vault AppRole for the workload. Allow about 30–45 minutes per exercise once the account permissions and tools are available. Choose one integration in a short class session. Students catching up can choose any one.

## Start locally

Open the root of this repository in your own Codespace or on a machine with Python 3.12 or later. Codespaces creates `.venv` using the included devcontainer. In a local terminal run:

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
~~~

In Codespaces, wait for the build, then run `source .venv/bin/activate`. In either case:

~~~bash
cp -n .env.example .env
python -m unittest discover -s checks -v
python -m flask --app app run --host 127.0.0.1 --port 5000
~~~

Open **http://localhost:5000** locally. In Codespaces, use the port 5000 address from **Ports** and keep it private. For that HTTPS URL, set `APP_HTTPS=1` in `.env` and restart Flask before testing sessions. Always use the same origin to start sign-in and receive the callback. Use the development server only in a private lab. Configure new settings with the server stopped, then restart it after each change. Shell environment variables take precedence over `.env`. Leave Flask debug mode off.

Sign in as demo Alex, save the fictional note and go back to the list. Sign out locally and sign in as demo Sam. Sam has their own list. Inspect `instance/notes.sqlite` through the independent [storage check](evidence.md#sqlite-check). The demonstration identity options let you test app behaviour without real users or credentials. The provided automated checks include an MSAL callback test double and sample Vault API responses.

## How the pieces fit

~~~mermaid
flowchart LR
    Human["Staff browser"]
    Entra["Entra ID user sign-in"]
    App["Flask Notes app"]
    Vault["Vault or Azure Key Vault"]
    DB["SQLite records"]
    Human -->|"Sign in and use notes"| App
    App -->|"MSAL sign-in flow"| Entra
    App -->|"Workload credentials and key operations"| Vault
    App -->|"Owner, ciphertext and key reference"| DB
~~~

| File | Read it to understand |
|---|---|
| `app.py` | The normal Flask entry point. |
| `secure_notes/web.py` | Login endpoints, form protection, routes and backend selection. |
| `secure_notes/access.py` | MSAL configuration and how returned Entra claims become a local session identity. |
| `secure_notes/providers.py` | The Azure SDK, Vault API and local demonstration adapters. |
| `secure_notes/storage.py` | SQLite ownership filters and the columns written after encryption. |

Switch to the local checks if you cannot get live prerequisites within your practice time. Record precisely what you verified. Keep all passwords, tokens, client secret values, AppRole Secret IDs and private keys out of your work and your Git history. Use disposable credentials stored locally in `.env` or as temporary environment variables. Keep this file out of screenshots, including when the value has expired.
