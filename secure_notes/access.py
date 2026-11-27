"""MSAL completes the Entra authorization code flow for the human user."""

READ_ROLE = "Notes.Read"


def msal_client(config):
    import msal

    return msal.ConfidentialClientApplication(
        config["ENTRA_WEB_CLIENT_ID"],
        authority=f"https://login.microsoftonline.com/{config['ENTRA_TENANT_ID']}",
        client_credential=config["ENTRA_WEB_CLIENT_SECRET"],
        exclude_scopes=["offline_access"],
        timeout=10,
    )


def user_from_claims(claims, tenant):
    """Use MSAL's returned ID token claims to decide local application access."""
    token_tenant = claims.get("tid")
    object_id = claims.get("oid")
    if token_tenant != tenant or not isinstance(object_id, str) or not object_id:
        return None
    roles = claims.get("roles", [])
    if not isinstance(roles, list) or READ_ROLE not in roles:
        return None
    name = claims.get("name")
    return {"owner": f"entra:{token_tenant}:{object_id}",
            "name": name if isinstance(name, str) and name else "Entra user"}
