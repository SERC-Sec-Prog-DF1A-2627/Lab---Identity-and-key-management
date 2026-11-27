# I4 · Connect Flask to Azure Key Vault

**Starting mode:** `AUTH_MODE=demo` and `BACKEND=azure`. Use an approved Azure subscription, its existing Entra directory, an available budget and a Standard Key Vault in Azure RBAC mode. Starting this exercise requires no new directory or working Entra user sign-in in Flask. You can use a dedicated instructor-provisioned vault, workload and roles. the subscription, workload service principal and vault must be in the same target tenant for this lab. Azure services can charge for resources and operations.

## 1 · Prepare the workload and services

1. In the subscription’s tenant, create a single-tenant app registration called **College Notes Key Vault Workload**. Leave the redirect URI empty. Create a short-lived client secret and keep the Value privately. In **Enterprise applications**, look up the service principal Object ID. If the tenant blocks registration, ask your tutor about a dedicated, pre-provisioned workload. Otherwise use the local route at the end.
2. In the same subscription create a disposable resource group and a Standard vault with **Azure role-based access control** as its permission model. Select a reachable network configuration permitted by your teaching environment. Your operator requires **Key Vault Secrets Officer** and **Key Vault Crypto Officer** to create lab objects. Your operator (or lab administrator) also needs to be able to assign resource roles. Ask the approved owner to handle these steps if your access is limited.
3. In the vault create a secret named `notes-config` with value `fictional-notes-config` and a second fictional secret called `payroll-lab`. In **Keys → Generate/Import** generate an RSA 2048-bit software-protected key called `notes-key`. Allow encrypt and decrypt. Retain its full HTTPS vault URI privately.
4. Under **Secrets → notes-config → Access control (IAM)** assign **Key Vault Secrets User** to the workload’s service principal. Search for the workload app and verify the Object ID. Scope the grant to the specific secret. Keep Payroll outside that scope. Wait for the grant to propagate. Use a distinct login for the setup operator and never give the application the operator's identity.

## 2 · Configure the application and test the secret

From the activated environment, run:

~~~bash
python -m pip install -r requirements-azure.txt
~~~

Set `AUTH_MODE=demo`, `BACKEND=azure`, `AZURE_VAULT_URL`, `AZURE_KEY_NAME` and `AZURE_SECRET_NAME` in your local `.env`. Set the `AZURE_WORKLOAD_…` settings using the workload directory/tenant ID, Application (client) ID and secret Value. Keep the vault’s original hostname. The app deliberately uses Azure Identity’s `ClientSecretCredential` so your existing CLI credentials cannot silently become the runtime identity.

Restart and sign in as demo Alex. Click **Check the fictional configuration value**. Expect a match. Try saving a fictional note before giving the workload access to the key. Expect the key service request to fail. If it succeeds, check for pre-existing or inherited workload grants. If both fail, compare the tenant, key/secret names, role scope, propagation time and network access.

Change only `AZURE_SECRET_NAME` to `payroll-lab`, restart and repeat the configuration check. Expect a denied request. Restore `notes-config` and restart. Record whether the error was an RBAC denial or a different fault. The app surfaces the service status without request details. Record which exact object exists and the successful allowed request as controls.

## 3 · Give the workload key access and test rotation

1. Under **Keys → notes-key → Access control (IAM)** assign **Key Vault Crypto User** to the same service principal on this key. This built-in role covers several key data operations. Scope it to the named key. Keep rotation with the operator. In a deployment you would consider a more narrowly defined custom role.
2. With the successful configured app, sign in as the same demo user, then save and reopen **Room B at 10**. Record the note ID, key version suffix and short hash from the [SQLite check](../evidence.md#sqlite-check). The app stores ciphertext and the versioned key URI returned for the write. The short lab note fits in RSA-OAEP-256 with the chosen RSA key.
3. As the operator, open the named key and use **Rotate now** if offered. With Azure CLI and the correct operator subscription selected, use the equivalent command below. Supply the actual practice vault name.

~~~bash
read -rp 'Practice Key Vault name: ' vault_name
az keyvault key rotate --vault-name "$vault_name" --name notes-key --output none
az keyvault key list-versions --vault-name "$vault_name" --name notes-key \
  --query '[].kid' --output tsv
~~~

4. Keep both versions enabled. Open the older note, then create a new one. Check their saved key version suffixes, the two recoveries, and the original digest. The app resolves the latest version when encrypting and uses the saved URI for decryption. If rotation is blocked, record the successful app integration and use the version-selection check below.

**Code exercise.** Find `AzureBackend.encrypt` and `AzureBackend.decrypt`. Draw the SDK calls and identify which one resolves the current key. Add a test or pseudocode assertion that **decrypt** receives the note’s saved reference even after the current version has advanced. Use the optional Azure fixture check from `checks/test_azure.py` as a starting point. Explain what a separate migration would have to verify before updating the row.

### Local route and cleanup

If Azure is unavailable, use the local backend and the included fixture exercises. Run the Azure adapter test against its in-repository client doubles. It requires only the core local dependencies. Keep results marked **Local** or **Test double**. A successful local read does not test Azure permissions.

Remove the two scoped grants, revoke or delete the lab credential and remove your pilot resource group once you have checked the target. Follow the owner’s cleanup instructions for pre-provisioned resources. Soft delete can retain deleted vault objects. Empty any lab credential variables and remove their values from `.env`.

[Azure Identity](https://learn.microsoft.com/en-us/python/api/overview/azure/identity-readme) · [SecretClient](https://learn.microsoft.com/en-us/python/api/azure-keyvault-secrets/azure.keyvault.secrets.secretclient) · [Key SDK](https://learn.microsoft.com/en-us/python/api/overview/azure/keyvault-keys-readme) · [Key Vault RBAC](https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-guide) · [Key rotation](https://learn.microsoft.com/en-us/azure/key-vault/keys/how-to-configure-key-rotation)
