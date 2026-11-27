# Lab 2V · HashiCorp Vault

**45 minutes.** This is the local-service version of the key management lab. Use it independently of the Entra or Azure labs. You will retrieve a value from KV v2, show a restricted token cannot read a sibling secret, then rotate a Transit key and check the saved ciphertext.

~~~mermaid
flowchart LR
    App["Notes runtime"]
    KV["KV v2"]
    Key["Transit key"]
    File["Saved ciphertext"]
    App -->|"Read configuration"| KV
    App -->|"Encrypt or decrypt"| Key
    App -->|"Store versioned result"| File
~~~

## 1 · Prepare a private device or Codespace · 10 minutes

Use Bash on Linux or in a Codespace and the Vault Community CLI. Run `vault version`. If Vault is missing, install the matching Linux binary using the [official installation guide](https://developer.hashicorp.com/vault/install). For a Codespace without permission to install packages, download the correct architecture ZIP from the official releases page, verify it against the release checksums as the guide describes, extract `vault` to `$HOME/.local/bin` and add that directory to `PATH` in **both** terminals. If the binary or private loopback server is unavailable at the time limit, switch to [Azure](2a-azure.md) if ready, or use the [local model](2-local.md).

In **terminal 1** run the dev server. This is a disposable in-memory lab. Keep port 8200 unforwarded. The output includes a generated root token, which you will enter privately in terminal 2.

~~~bash
vault server -dev -dev-no-store-token -dev-listen-address=127.0.0.1:8200
~~~

In **terminal 2**, run the following. Keep this shell open for the lab.

~~~bash
umask 077
set -o pipefail
unset VAULT_NAMESPACE VAULT_AGENT_ADDR VAULT_TOKEN
export VAULT_ADDR=http://127.0.0.1:8200
read -rsp 'This dev server root token: ' operator_token
printf '\n'
op() { VAULT_TOKEN="$operator_token" vault "$@"; }
app() { VAULT_TOKEN="$runtime_token" vault "$@"; }
trial=$(mktemp -d -t notes-vault.XXXXXXXX)
printf '%s' 'Room B at 10' > "$trial/note.txt"
op status
op secrets list -detailed
~~~

Check that the `secret/` mount lists version 2 and that the service address is loopback. The note file stands in for one cleartext record before storage.

## 2 · Test the access policy · 12 minutes

As the operator, prepare two fictional secrets and one encryption key. The name `notes-demo` occurs once in KV and once in Transit. The mount and full operation path identify the object.

~~~bash
op kv put -mount=secret notes-demo token=fictional-A
op kv put -mount=secret other-demo token=fictional-B
op secrets enable transit
op write -f transit/keys/notes-demo
op policy write notes-runtime - <<'HCL'
path "secret/data/notes-demo" {
  capabilities = ["read"]
}
path "transit/encrypt/notes-demo" {
  capabilities = ["update"]
}
path "transit/decrypt/notes-demo" {
  capabilities = ["update"]
}
HCL
runtime_token=$(op token create -policy=notes-runtime -ttl=60m -field=token)
~~~

Predict both secret-read results. The CLI inserts `data` for KV v2 reads. In the policy you use the actual API path.

~~~bash
value=$(app kv get -mount=secret -field=token notes-demo)
[ "$value" = fictional-A ] && echo 'Allowed secret matched'
app kv get -mount=secret -field=token other-demo > /dev/null
app token capabilities transit/keys/notes-demo/rotate
~~~

Expect a value match, a 403 permission denial and `deny` for the rotation path. If both reads fail, check the address, token expiry and policy path. The capability check predicts an operation. The second read is an actual request. Explain why `update` on Transit’s encrypt endpoint does not grant rotation privileges.

## 3 · Save a ciphertext and rotate · 15 minutes

Vault expects the input as base64 in the JSON interface. The result contains a key version. The `verify` function decodes the decrypted bytes and compares them to the note without displaying the text.

~~~bash
encoded_note=$(base64 -w0 "$trial/note.txt")
encrypt() { app write -field=ciphertext transit/encrypt/notes-demo plaintext="$encoded_note"; }
verify() {
  app write -field=plaintext transit/decrypt/notes-demo ciphertext="$(cat "$1")" \
    | base64 --decode | cmp - "$trial/note.txt"
}

encrypt > "$trial/old.ct" && verify "$trial/old.ct" && echo 'Old note matched before rotation'
cut -d: -f1,2 "$trial/old.ct"
sha256sum "$trial/old.ct" > "$trial/old.sha256"
~~~

Expect a match and the `vault:v1` prefix on a fresh key. Make a prediction for the old and the new note after rotation.

~~~bash
op write -f transit/keys/notes-demo/rotate
op read -field=latest_version transit/keys/notes-demo
printf '\n'
sha256sum -c "$trial/old.sha256" && verify "$trial/old.ct" && echo 'Old note matched after rotation'
encrypt > "$trial/new.ct" && verify "$trial/new.ct" && echo 'New note matched'
cut -d: -f1,2 "$trial/new.ct"
~~~

Expect version `2`, an unchanged old digest, both recovered texts matching, and a `vault:v2` prefix for the new ciphertext. Keep the default decryption settings so that version 1 is still available.

## 4 · Rewrap a copy and close · 8 minutes

The operator asks Transit to migrate one existing ciphertext. Save the response to a separate file.

~~~bash
op write -field=ciphertext transit/rewrap/notes-demo \
  ciphertext="$(cat "$trial/old.ct")" > "$trial/migrated.ct"
cut -d: -f1,2 "$trial/migrated.ct"
verify "$trial/migrated.ct" && echo 'Migrated note matched'
sha256sum -c "$trial/old.sha256"
~~~

Record the rescued old version, the migrated version and which values the rewrap call returned. If Transit returns just new ciphertext, who must write that value back to SQLite? How would you handle a failed record update?

Stop terminal 1 with **Ctrl+C**. In terminal 2, confirm `vault status` reports that the server is unreachable. Unset `operator_token runtime_token value encoded_note` and remove the exact temporary directory after checking its path. Close both terminals. Complete [your evidence](../evidence.md#lab-2--key-management).

**References**  
[Dev server](https://developer.hashicorp.com/vault/docs/concepts/dev-server) · [KV v2](https://developer.hashicorp.com/vault/docs/secrets/kv/kv-v2) · [ACL paths](https://developer.hashicorp.com/vault/tutorials/policies/write-a-policy-using-api-docs) · [Transit rotation and rewrap](https://developer.hashicorp.com/vault/api-docs/secret/transit)
