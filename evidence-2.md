# Integration evidence

Use this sheet for any one lab. Label a result **Live**, **Local**, **Test double**, or **Blocked**. Record aliases and short key version suffixes only.

| What you tried | Evidence status | Result | What this establishes |
|---|---|---|---|
| User sign-in or role check | | | |
| Workload authentication or scoped resource request | | | |
| Saving and reopening a note | | | |
| Ownership or permission denial | | | |
| Old note recovery after key rotation | | | |

Pick the items relevant to the lab you completed. Attach any short test or pseudocode you wrote. Explain which principal presented to which service and what action took place. Identify a test that would give stronger evidence.

## SQLite check

From the repository root, in another terminal with the environment activated, run:

~~~bash
python - <<'PY'
import hashlib
import sqlite3
from contextlib import closing

with closing(sqlite3.connect("file:instance/notes.sqlite?mode=ro", uri=True)) as db:
    for note_id, backend, key_ref, ciphertext in db.execute(
        "SELECT id, backend, key_ref, ciphertext FROM notes ORDER BY id"
    ):
        version = key_ref.rsplit("/", 1)[-1] if backend == "azure" else key_ref.rsplit(":", 1)[-1]
        print(note_id, backend, version[-8:], len(ciphertext),
              hashlib.sha256(ciphertext).hexdigest()[:16])
PY
~~~

Record only the lab note ID, version suffix and short digest in your worksheet. Use the same note ID for the before-and-after checks. The printed records contain neither owners nor plaintext. Recover the original text in the app to check what the digest alone cannot establish.
