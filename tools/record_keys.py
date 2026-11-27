"""Select the key version used to read a stored note."""


def key_for_read(record_version: str, enabled_versions: set[str]) -> str:
    """Return the stored version if available. Raise ValueError otherwise."""
    raise NotImplementedError("Implement the stored-version check from the lab.")
