# I3 · Connect Flask to HashiCorp Vault

**Starting mode:** `AUTH_MODE=demo` and `BACKEND=vault`. You need the Vault Community binary and Bash on a local machine or private Codespace. No Entra account is needed. HashiCorp lists `hvac` as a community Python client. This exercise calls HashiCorp’s official HTTP API directly using Python's standard library and retains the default HTTPS certificate checks for non-loopback deployments.

## 1 · Set up the workload policy

Install the binary from the [Vault installation guide](https://developer.hashicorp.com/vault/install). In one terminal start the disposable server on loopback. Keep port 8200 unforwarded. The displayed dev root token belongs to the operator terminal only.

~~~bash
vault server -dev -dev-no-store-token -dev-listen-address=127.0.0.1:8200
~~~

In another terminal at the repository root:

~~~bash
unset VAULT_NAMESPACE VAULT_AGENT_ADDR VAULT_TOKEN
export VAULT_ADDR=http://127.0.0.1:8200
read -rsp 'Local Vault operator token: ' operator_token
printf '\n'
op() { VAULT_TOKEN="$operator_token" vault "$@"; }
op status
op kv put -mount=secret notes-config token=fictional-notes-config
op kv put -mount=secret payroll-lab token=fictional-other-value
op secrets enable transit
op write -f transit/keys/notes-key
op auth enable approle
op policy write notes-runtime - <<'HCL'
path "secret/data/notes-config" {
  capabilities = ["read"]
}
path "transit/encrypt/notes-key" {
  capabilities = ["update"]
}
path "transit/decrypt/notes-key" {
  capabilities = ["update"]
}
HCL
op write auth/approle/role/notes-app token_policies=notes-runtime \
  token_no_default_policy=true token_ttl=45m token_max_ttl=60m secret_id_ttl=60m
export VAULT_ROLE_ID=$(op read -field=role_id auth/approle/role/notes-app/role-id)
export VAULT_SECRET_ID=$(op write -f -field=secret_id auth/approle/role/notes-app/secret-id)
test -n "$VAULT_ROLE_ID" && test -n "$VAULT_SECRET_ID" && echo 'AppRole credentials are ready'
~~~

Check each command succeeded before continuing. The default dev mount at `secret/` is KV v2. The path names in the policy are actual API paths. The Flask process receives AppRole credentials. The root token stays in an unexported shell variable.

## 2 · Make an application request

Keep Flask on the same machine as the server. From the root of the repo, in the same shell where the two AppRole variables are exported, run:

~~~bash
source .venv/bin/activate
export AUTH_MODE=demo BACKEND=vault VAULT_KEY_NAME=notes-key VAULT_SECRET_NAME=notes-config
python -m flask --app app run --host 127.0.0.1 --port 5000
~~~

Use the private port 5000 as described in the README. Sign in as demo Alex. Click **Check the fictional configuration value**. Save and reopen **Room B at 10**. Record the configuration result and key reference. The `VaultBackend` uses AppRole login to obtain a short-lived scoped token and uses that token for KV and Transit calls. It uses base64 to carry bytes in JSON. Read the code to identify the distinct path and result fields. Take note of the original note’s ID and run the [SQLite check](../evidence.md#sqlite-check).

## 3 · Run two independent checks

- **Permissions.** Stop Flask, set `export VAULT_SECRET_NAME=payroll-lab` and restart in the same shell. Sign in again if needed and click the config check. The app reports a Vault HTTP 403 inside its service error page. It can still encrypt or decrypt an authorised note. Restore `VAULT_SECRET_NAME=notes-config` and restart. Explain why the operator can read both secrets but the application cannot. Use the safe sample data only.
- **Rotation.** Stop Flask and run the command below from the operator shell. Restart Flask with the original settings, verify that the old note opens and save a fresh note. Compare key references and the old digest. Which bytes in SQLite changed merely because you rotated the key?

~~~bash
op write -f transit/keys/notes-key/rotate
op read -field=latest_version transit/keys/notes-key
printf '\n'
~~~

**Code exercise.** Inspect `VaultBackend.call` and add a fixture-based test proving a denied KV request stays denied and is never retried with operator credentials. Use `checks/test_vault.py` as a starting point. Preserve TLS validation and keep logs free of tokens.

### Local route and cleanup

If Vault is unavailable, run the included Vault fixture check. Simulate a missing AppRole grant by returning a safe `ProviderError` from the fixture. Write down the API path, capability and response you would need for a live denial. Label your result **Test double**. The exercise neither starts a real Vault server nor proves an ACL when using fixtures.

When finished, stop Flask and the Vault process. Unset the AppRole settings and `operator_token`. Remove any temporary copies of the credentials. The dev server loses its key material when it stops. Rows created with those keys are disposable.

[Vault API libraries](https://developer.hashicorp.com/vault/api-docs/libraries) · [AppRole API](https://developer.hashicorp.com/vault/api-docs/auth/approle) · [KV v2 API](https://developer.hashicorp.com/vault/api-docs/secret/kv/kv-v2) · [Transit API](https://developer.hashicorp.com/vault/api-docs/secret/transit)
