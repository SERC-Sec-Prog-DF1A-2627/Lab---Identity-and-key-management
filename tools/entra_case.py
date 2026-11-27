"""Evaluate selected identity and permission rules in the fictional Entra case."""


def decision(allowed: bool) -> str:
    return "passes" if allowed else "denied"


def main() -> None:
    assigned_users = {("Library", "user-alex")}
    grants = set()
    notes = ("Library", "sp-notes")
    archive_notes = ("Archive", "sp-archive-notes")
    credential = "library-vault/secrets/database-credential"
    payroll = "library-vault/secrets/payroll"

    print("Teaching model results")
    print("Alex, app assignment:", decision(("Library", "user-alex") in assigned_users))
    print("Sam, app assignment:", decision(("Library", "user-sam") in assigned_users))
    print("Library Notes, credential before grant:",
          decision((notes, "get", credential) in grants))

    grants.add((notes, "get", credential))
    print("Library Notes, Payroll after grant:", decision((notes, "get", payroll) in grants))
    print("Library Notes, credential after grant:",
          decision((notes, "get", credential) in grants))
    print("Archive Notes, Library credential:",
          decision((archive_notes, "get", credential) in grants))


if __name__ == "__main__":
    main()
