# Local key management lab

**45 minutes.** This route is complete on its own. You need Python 3 and OpenSSL to run the local model. If neither is available, use the [key cases](../cases/key-cases.md) to do a manual trace. Record simulated results as **Local model** or **Case evidence**.

## 1 · Predict and observe · 13 minutes

Imagine that SQLite stored one encrypted note with the key version `v1`. The operator adds `v2` for new writes. Predict which key should open the old record. If the new version becomes the default, do you expect the old saved value to change?

Run from the repository root:

~~~bash
python3 --version
openssl version
python3 tools/rotation_demo.py
~~~

The program generates two temporary RSA key pairs using OpenSSL, encrypts the same short fictional note and compares the recovered bytes. It does real local public-key cryptography. It models how an application retains a version reference for reading. The files exist only within a temporary directory and are cleaned up automatically.

Open `tools/rotation_demo.py`. Find `Record`, the two calls to `create_key`, and the lookup using `old.version`. Trace what the `keys_for_reading` mapping contains after rotation. Write down the result of trying `v2`, the result of using `v1`, and what the old digest shows.

## 2 · Implement the read selection · 15 minutes

Imagine the application wants a small guard before asking a key service to decrypt. Edit `tools/record_keys.py`. The inputs are the version stored with the ciphertext and the set of versions that the application's key configuration permits. The guard should:

1. Return the stored version exactly when it is present and permitted.
2. Raise `ValueError` when it is absent, unknown or retired. Treat an empty string as absent.
3. Use no fallback to the latest version and change no data.

From the root, run:

~~~bash
python3 tools/check_record_keys.py
~~~

The starter raises `NotImplementedError`. Implement the guard and rerun. The expected result is three passing test methods. Optional: add a test for an application that has no enabled key versions. On paper, write three input-and-output examples covering the same cases.

## 3 · Compare with the services · 12 minutes

Use [the case records](../cases/key-cases.md). For both services, identify where the version appears, where the new ciphertext is produced, and when a storage update occurs. For Azure, also complete the two-request permissions case. For Vault, explain why a token permitted to read `secret/data/notes-demo` needs an additional rule for Transit.

Now suppose the operator makes v1 unavailable before migration finishes. Draw or list the state of one migrated row and one unmigrated row. Explain which row you can read and what recovery condition would have to be met for the other. Propose one test to run before retiring v1.

## 4 · Record the design · 5 minutes

Complete [your evidence](../evidence.md#lab-2--key-management). Use the observed wrong-version error and positive old-note recovery to explain why existing records need their original key material. Describe how you would verify a migrated copy and preserve recovery if a write failed. The independent [design task](../evidence.md#design-task) follows the lab.
