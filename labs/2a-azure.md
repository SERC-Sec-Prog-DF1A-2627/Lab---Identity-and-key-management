# Lab 2A · Azure Key Vault

**45 minutes with Azure CLI ready.** This version uses your existing authorised Azure subscription and its directory. It needs no Entra lab account, new tenant, app registration or service principal. The human operator demonstrates service behaviour. A separate teaching identity is optional for a live least-privilege comparison.

~~~mermaid
flowchart LR
    Note["Short fictional note"]
    Encrypt["Encrypt with current key version"]
    Row["Save ciphertext and versioned key URI"]
    Read["Decrypt with the saved key version"]
    Note --> Encrypt --> Row --> Read
~~~

## 1 · Check access and create a disposable vault · 10 minutes

Use a local Bash terminal, approved Codespace with Azure CLI installed, or Azure Cloud Shell if it is already available in your subscription. Check `az version`. The [CLI installation guide](https://learn.microsoft.com/en-us/cli/azure/install-azure-cli-linux) covers Linux. Use an authorised teaching subscription with available credits or budget. Standard Vault can incur transaction charges. The key and secrets are fictional. In the portal, confirm you can create a resource group and a Standard Key Vault, and that you can assign data roles at the vault or that your instructor has preassigned them. If networking, policy, credits or permissions block setup, switch to [Vault](2v-vault.md) or the [local model](2-local.md).

In a fresh Bash terminal outside a repo, use `az login` (or `az login --use-device-code` where permitted) if you are not already signed in. Never share the device code. Verify the currently selected subscription and tenant locally. If necessary use `az account set --subscription <approved-subscription>` with the actual name or ID. Then run:

~~~bash
az account show --query '{subscription:name,tenant:tenantId}' -o table
set -o pipefail
umask 077
trial=$(mktemp -d -t notes-azure.XXXXXXXX)
suffix=$(basename "$trial" | cut -d. -f2 | tr '[:upper:]' '[:lower:]')
rg="rg-notes-b2-$suffix"
kv="oub2notes$suffix"
read -rp 'Approved Azure region (CLI name): ' region
az group create --name "$rg" --location "$region" --output none
az keyvault create --name "$kv" --resource-group "$rg" --location "$region" \
  --sku standard --enable-rbac-authorization true --output none
az keyvault show --name "$kv" --resource-group "$rg" \
  --query properties.enableRbacAuthorization -o tsv
~~~

Expect `true`. In Azure Portal, **Key vaults → your vault → Access control (IAM) → Add role assignment**. Assign yourself **Key Vault Secrets Officer** and **Key Vault Crypto Officer** on this disposable vault, unless they are already effective. These are setup roles. Contributor on the vault's resource may still lack them. Give RBAC time to propagate. Keep this terminal and the resource group name for cleanup. With a pre-provisioned environment, set `kv` and `rg` to the assigned vault and resource group. Use unique object names or the instructor’s dedicated vault. Follow instructions for which resources to remove.

## 2 · Retrieve a secret and create a key · 10 minutes

The sample secret represents a configuration credential. The named RSA key will protect one very short record. Azure Key Vault Standard supports this software-protected key. Save its versioned data-plane URI in the shell.

~~~bash
secret_name="notes-config-$suffix"
key_name="notes-key-$suffix"
az keyvault secret set --vault-name "$kv" --name "$secret_name" \
  --value fictional-A --output none
value=$(az keyvault secret show --vault-name "$kv" --name "$secret_name" \
  --query value -o tsv)
[ "$value" = fictional-A ] && echo 'Secret matched'

kid_old=$(az keyvault key create --vault-name "$kv" --name "$key_name" \
  --kty RSA --size 2048 --ops encrypt decrypt --query key.kid -o tsv)
[[ "$kid_old" == https://*/keys/*/* ]] && echo 'Versioned key URI returned'
~~~

Expect both confirmations. If the permitted call fails, examine the status and message. An RBAC denial, propagation delay and firewall error can all appear as a 403. Keep the correct tenant and scope. With your operator identity, interpret the working calls as operator evidence. For an independent authorisation comparison, complete [the two-request Azure case](../cases/key-cases.md#azure-permissions-case) even if your vault is live.

## 3 · Record and recover the note · 12 minutes

The sample text is short enough for one RSA-OAEP-256 block. A full document would need a design such as envelope encryption. The helper sends JSON to the public Azure Key Vault HTTPS endpoint using the active Azure CLI identity. `value` is unpadded base64url. The check compares the returned encoding of the recovered bytes to the original.

~~~bash
plain=$(printf '%s' 'Room B at 10' | base64 -w0 | tr -- '+/' '-_' | tr -d '=')

crypt_note() {
  local uri=$1 operation=$2 encoded=$3
  az rest --method post --resource https://vault.azure.net \
    --url "$uri/$operation?api-version=2025-07-01" \
    --body "$(printf '{"alg":"RSA-OAEP-256","value":"%s"}' "$encoded")" \
    --query value -o tsv
}
verify() {
  local actual
  actual=$(crypt_note "$1" decrypt "$(cat "$2")") && [ "$actual" = "$plain" ]
}

printf '%s\n' "$kid_old" > "$trial/old.kid"
crypt_note "$kid_old" encrypt "$plain" > "$trial/old.ct" &&
  verify "$kid_old" "$trial/old.ct" && echo 'Old note matched before rotation'
sha256sum "$trial/old.ct" > "$trial/old.sha256"
~~~

The `old.kid` file is the second field in your simulated database row. Its version refers to key material. The saved ciphertext file contains only the encryption result.

## 4 · Rotate, verify and close · 13 minutes

~~~bash
az keyvault key rotate --vault-name "$kv" --name "$key_name" --output none
kid_new=$(az keyvault key show --vault-name "$kv" --name "$key_name" \
  --query key.kid -o tsv)
[[ "$kid_new" == https://*/keys/*/* && "$kid_new" != "$kid_old" ]] &&
  echo 'A new version is current'
~~~

Before continuing, confirm that the two URIs end in different versions. Leave both versions enabled. If the rotation action is blocked, keep the live observations you made and use the local model for old-record recovery and migration.

~~~bash
sha256sum -c "$trial/old.sha256" &&
  verify "$(cat "$trial/old.kid")" "$trial/old.ct" && echo 'Old note matched after rotation'
printf '%s\n' "$kid_new" > "$trial/new.kid"
crypt_note "$kid_new" encrypt "$plain" > "$trial/new.ct" &&
  verify "$kid_new" "$trial/new.ct" && echo 'New note matched'
~~~

Record the old digest check, both recoveries and distinct version labels. Explain what you would change in SQLite if you were explicitly migrating the old row. Optional extension: decrypt the old copy, encrypt under the new version and verify a separate pair of files.

~~~bash
recovered=$(crypt_note "$kid_old" decrypt "$(cat "$trial/old.ct")") &&
  crypt_note "$kid_new" encrypt "$recovered" > "$trial/migrated.ct" &&
  printf '%s\n' "$kid_new" > "$trial/migrated.kid" &&
  verify "$kid_new" "$trial/migrated.ct" && echo 'Migrated copy matched'
unset recovered
~~~

This migration makes the recovered plaintext available to the caller. If you have a restricted test identity, run the optional comparison below before cleanup.

## Cleanup

After recording [your evidence](../evidence.md#lab-2--key-management), remove the role assignments you added, then delete the **lab-only** resource group you created in step 1. In the portal open that group's Overview, verify its resources are yours, and choose **Delete resource group**. If you made a group before vault creation failed, clean up that group too. For an assigned teaching vault, follow its owner’s cleanup plan. Vault soft delete can retain its name and deleted objects. Record any pending cleanup. If you used a disposable CLI login, sign out. Remove the exact temporary folder after checking its path.

## Optional live RBAC comparison

Use this extension if your instructor supplies a restricted test user in the **subscription’s existing directory**. The operator and restricted user need separate sign-ins. Carry out this comparison before cleanup.

1. As the operator, add a second fictional secret named `payroll-lab` to your disposable vault. In the portal, open the original notes secret through **Key Vault → Secrets**. In its **Access control (IAM)**, assign **Key Vault Secrets User** on that secret to the restricted user. Check the assignment scope and allow time for it to propagate.
2. Start a separate Bash session for the restricted user and run the following. Use the subscription’s actual Entra tenant ID at the prompt and sign in privately as the test user. The main lab’s operator session stays active in its original terminal.

~~~bash
export AZURE_CONFIG_DIR=$(mktemp -d -t notes-restricted.XXXXXXXX)
read -rp 'Subscription tenant ID: ' teaching_tenant
az login --tenant "$teaching_tenant" --allow-no-subscriptions --output none
read -rp 'Practice vault name: ' restricted_vault
read -rp 'Exact Notes secret name: ' allowed_secret
az keyvault secret show --vault-name "$restricted_vault" --name "$allowed_secret" \
  --query id -o tsv > /dev/null && echo 'Notes secret read succeeded'
az keyvault secret show --vault-name "$restricted_vault" --name payroll-lab \
  --query id -o tsv > /dev/null
~~~

Expect the first read to succeed and the second to return an authorisation denial. Confirm that `payroll-lab` exists before interpreting the result. Log out of this isolated session and remove its temporary CLI configuration directory after checking the path. Remove the scoped role assignment and clean up the second secret using the operator and the lab’s cleanup steps.

**References**  
[Key Vault CLI quickstart](https://learn.microsoft.com/en-us/azure/key-vault/general/quick-create-cli) · [RBAC scope and roles](https://learn.microsoft.com/en-us/azure/key-vault/general/rbac-guide) · [Key rotation](https://learn.microsoft.com/en-us/azure/key-vault/keys/how-to-configure-key-rotation) · [Encrypt REST API](https://learn.microsoft.com/en-us/rest/api/keyvault/keys/encrypt/encrypt?view=rest-keyvault-keys-2025-07-01) · [Decrypt REST API](https://learn.microsoft.com/en-us/rest/api/keyvault/keys/decrypt/decrypt?view=rest-keyvault-keys-2025-07-01) · [Pricing](https://azure.microsoft.com/en-gb/pricing/details/key-vault/) · [Soft delete](https://learn.microsoft.com/en-us/azure/key-vault/general/soft-delete-overview)
