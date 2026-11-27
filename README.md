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
