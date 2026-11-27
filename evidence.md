# Individual evidence

Use **Live**, **Local model**, **Case evidence** or **Blocked** in the Source column. A portal assignment demonstrates configuration. A service response under an identified caller demonstrates an actual request. Give error classes and fictional aliases.

## Lab 1 · Identity

| Item | Source | Your result and what it establishes |
|---|---|---|
| Tenant and identity route | | |
| User, application/client ID, and service principal object ID relationships | | |
| Assigned and unassigned user | | |
| Azure resource access of the workload before any resource grant | | |
| Cleanup or reason for switching route | | |

## Lab 2 · Key management

| Item | Source | Your result and what it establishes |
|---|---|---|
| Secret read and permission evidence | | |
| First encryption and successful round trip | | |
| Rotation evidence and new-write key reference | | |
| Old ciphertext digest and old-record recovery | | |
| Explicit migration, if completed | | |
| Cleanup or reason for switching route | | |

## Design task

For the Notes app, write four to six sentences or a short annotated sequence. State where a human signs in and where row ownership is checked, which identity the app presents to the key service, what scope it needs on the secret and key, and what SQLite must keep to open an old record. Explain how you would verify a replacement before retiring the old key material.

## Exit check

1. Which identifier represents the tenant-local instance of an application?
2. Why can a caller read a secret while lacking permission to decrypt a note?
3. What evidence establishes that an old record still works after rotation? What further observation establishes that a migration occurred?
