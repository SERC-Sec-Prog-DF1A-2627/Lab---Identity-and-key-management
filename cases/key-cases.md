# Key management cases

These short records are **illustrative traces**. They support the local exercise or a paper-only run. Each version is fictional. The traces describe one note, **Room B at 10**. A repeated digest label means the bytes of that saved record matched the baseline.

## Vault Transit trace

| Event | Illustrative observation |
|---|---|
| Runtime reads its KV v2 secret | HTTP 200. Value match. ACL permits read on one data path. |
| Runtime reads the sibling KV v2 secret | HTTP 403. The existing path falls outside the token policy. |
| Runtime encrypts the note | Returned ciphertext has `vault:v1` prefix. Saved digest D1. |
| Operator rotates the named key | Latest version becomes 2. |
| Runtime encrypts a new record | Returned ciphertext has `vault:v2` prefix. |
| Runtime decrypts the original | Bytes match. Digest of the original saved copy is D1. |
| Operator rewraps the original | A returned copy has `vault:v2` prefix. The original still has digest D1. |

Find the operation that can run without returning plaintext to the caller. State when the data store changes. Specify the additional Transit path and capability a token would need to encrypt using only the named notes key.

## Azure key version trace

| Event | Illustrative observation |
|---|---|
| Operator reads its configuration secret | HTTP 200 using a secret data role. |
| Operator encrypts the note | Ciphertext saved with key URI ending in `/keys/notes/v1` and digest E1. |
| Operator rotates the key | A new key URI ends in `/keys/notes/v2`. |
| Decrypt the original with its saved v1 URI | Bytes match. Its saved digest is still E1. |
| Encrypt another note under v2 | New record saves the v2 URI alongside its ciphertext. |
| Optional migration | An authorised caller decrypts the old copy and encrypts it under v2. The application verifies the new pair before replacing the row. |

Predict what the application should do if it finds an old ciphertext with no key URI. Which fields must change together during migration? How would you verify recovery?

## Azure permissions case

A **restricted test caller** is assigned **Key Vault Secrets User** at the **notes-config** secret scope. The caller has no other data-plane grants. A second secret named **payroll** exists in the same vault. Independently, a setup operator holds Secrets Officer and Crypto Officer. Both callers can reach the vault.

| Request | Predict its result and explain the scope or required role |
|---|---|
| Restricted caller reads notes-config. | |
| Restricted caller reads payroll. | |
| Restricted caller sends a decrypt request to the notes key. | |

A live instructor check requires a separate restricted identity and the existing exact resource scopes. For this case, use the expected role decisions and label them as predictions.
