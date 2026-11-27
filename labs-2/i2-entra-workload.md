# I2 · Give Flask a separate Entra workload identity

**Starting mode:** `AUTH_MODE=demo` and `BACKEND=local`. This exercise needs an authorised practice tenant with permission to create an application and a temporary credential. The basic proof obtains a token using Azure Identity and works without first creating a Key Vault, though your tenant must allow the token request. Finish the [Azure Key Vault integration](i4-azure-app.md) if you also want to test resource access.

## 1 · Register the workload

1. In your approved tenant, open **App registrations → New registration** and create **College Notes Workload Lab**, single tenant. Leave the redirect URI empty. The workload authenticates as itself.
2. In Overview record privately the directory/tenant ID, application/client ID and app registration Object ID. Find the matching **Enterprise application**. It has the same application ID and a different Object ID. Its Object ID identifies this service principal for Azure resource-role assignments.
3. Create a short-lived client secret under **Certificates & secrets** and keep its **Value** privately. This is a distinct credential from the sign-in app’s secret. You do not need Microsoft Graph application permissions or a Web redirect for this exercise.

## 2 · Acquire a token without a user session

Install the Microsoft dependencies in the repo's activated environment.

~~~bash
python -m pip install -r requirements-entra.txt
~~~

Set `AZURE_WORKLOAD_TENANT_ID`, `AZURE_WORKLOAD_CLIENT_ID` and `AZURE_WORKLOAD_CLIENT_SECRET` privately in `.env`. The client ID is the workload app’s application ID. It is different from its service principal Object ID. Leave demo authentication and the local backend enabled. Then run:

~~~bash
python -m flask --app app check-workload
~~~

The CLI command is part of the same Flask app. It calls `ClientSecretCredential.get_token` for `https://vault.azure.net/.default` and prints only that a token was acquired. It can run before any human signs in. A token for the Key Vault audience does not itself establish a vault's data-plane authorisation. You establish that with a scoped role and an actual request in I4.

## 3 · Explain and test the boundary

1. In `secure_notes/web.py` find `check_workload` and trace the three settings into Azure Identity. Explain why substituting the service principal Object ID where the application Client ID belongs would fail.
2. Keep the token private. In `secure_notes/providers.py` trace how `AzureBackend` passes a workload credential to `SecretClient` and `KeyClient`. Explain why the code can still call the service even when Flask’s human identity is a demo user.
3. Optional live check with I4. Give the workload access to one secret first and verify the app’s configuration check. Before granting key permissions, try saving a note and observe the failed encryption. Grant the scoped crypto access and repeat with the same caller.

### Local route

Complete the two code traces, then write a short table for each of these events: user login, workload token issuance, configuration read, and note decryption. List the caller, intended service and evidence. Use the included local ownership test to check that the owner identity is separate from the key backend. A failed tenant setup or token attempt should be recorded with its short error class. Revoke the temporary credential and remove only the lab registration when finished.

[Application and service principal objects](https://learn.microsoft.com/en-us/entra/identity-platform/app-objects-and-service-principals) · [Client credential flow](https://learn.microsoft.com/en-us/entra/identity-platform/v2-oauth2-client-creds-grant-flow) · [Azure Identity ClientSecretCredential](https://learn.microsoft.com/en-us/python/api/azure-identity/azure.identity.clientsecretcredential?view=azure-python)
