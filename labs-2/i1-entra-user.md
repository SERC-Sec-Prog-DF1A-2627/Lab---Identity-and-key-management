# I1 · Sign people in with Microsoft Entra ID

**Starting mode:** `AUTH_MODE=entra` and `BACKEND=local`. This exercise needs a practice directory with rights to register an Entra application, create a Web redirect, add a temporary credential and assign users. Use an isolated teaching Workforce tenant. Existing tenant access is sufficient if it is authorised for the lab. Tenant creation and app registration can be restricted. Follow the [local route](#local-route) if you cannot create or modify the app. You do not need a Key Vault or workload registration.

## 1 · Register the Web application

1. In the Entra admin center switch to your authorized practice tenant. Open **App registrations → New registration**. Name it **College Notes Web Lab**, select **Accounts in this organizational directory only**, and choose **Web** under the redirect URI platform.
2. For local development register `http://localhost:5000/auth/callback`. For Codespaces open port 5000 in **Ports**, keep it private, and register its exact HTTPS address with `/auth/callback` appended. Include the case and omit a trailing slash. If this URL changes on reprovisioning, update the registration and `.env` together. Begin the flow from that same browser origin. Do not add an SPA redirect or enable implicit grant.
3. Record privately **Directory (tenant) ID** and **Application (client) ID** from Overview. Under **Certificates & secrets → Client secrets**, create a short-lived lab credential and copy its **Value** when shown. It belongs to the confidential Web application’s server. This registration will sign users in and never needs a vault resource role.
4. Under **App roles** create **Notes Reader** with member type **Users/Groups** and value `Notes.Read`. In the corresponding **Enterprise application → Users and groups**, directly assign that role to Alex (or your approved teaching user). If available, set **Properties → Assignment required? → Yes**. Prepare a second sandbox user without the role if allowed, or use the local check for the contrast. Follow any tenant MFA requirements.

## 2 · Wire the configuration

From the repo root in your activated environment install the Microsoft packages:

~~~bash
python -m pip install -r requirements-entra.txt
python -c "import secrets; print(secrets.token_hex(32))"
~~~

Copy that random value into `APP_SESSION_KEY` in your private `.env`, with `AUTH_MODE=entra`, `BACKEND=local`, and the four `ENTRA_…` fields from `.env.example`. Set `APP_HTTPS=1` for Codespaces and open the app through the registered HTTPS origin. With local HTTP, keep that option unset and open **localhost** exactly. Restart Flask.

Select **Sign in with Microsoft Entra ID** in the app. After sign-in, save and reopen a short note. The OAuth callback runs through MSAL’s `acquire_token_by_auth_code_flow`, using the flow kept on the server for that browser. The app then checks the tenant and role and stores an identity based on `tid` and `oid`. Display name is for the screen. If the assignment gate rejects your second user at Entra, record that fact. If the callback reaches Flask without `Notes.Read`, the app returns 403.

## 3 · Trace and verify

1. Find the browser entry route, callback, and `user_from_claims` in the code. Draw the handoff from browser to Entra and back. Identify the local line that turns the verified account into a database owner identifier. Explain why an email address or display name is a poor owner key.
2. Keep both browser users in separate profiles or private windows. Save a note as the allowed user. If both authorised teaching users have `Notes.Read`, use the second user to verify separate rows. The app should return 404 on an otherwise valid note URL from another owner. If your second user is unassigned, use the local checks for row ownership and distinguish that evidence from the Entra denial.
3. Write a new test in `checks/test_app.py` that passes `user_from_claims` a claim set with no `oid`. Run the test suite. Make a prediction before running it.

## Local route

Use demo mode and run the included test `test_entra_callback_uses_one_server_side_flow` and `test_verified_claim_mapping`. The test double shows the correct call and the app-side role check. It cannot establish token issuance or tenant policy. Complete task 3 and mark the live result **Blocked** or **Not attempted** as appropriate.

If sign-in fails, compare the registered URI and browser origin. Check the chosen directory, the role value and whether your app cookie is Secure on a local HTTP session. Sign out here clears the Flask session. Your Microsoft sign-in can still be active. Use a separate browser profile for a different user. Remove the temporary credential and test objects when finished, following the owner’s cleanup instructions.

[Microsoft Flask sign-in tutorial](https://learn.microsoft.com/en-us/entra/identity-platform/tutorial-web-app-python-flask-sign-in-out) · [MSAL Python API](https://msal-python.readthedocs.io/en/latest/) · [Redirect URI rules](https://learn.microsoft.com/en-us/entra/identity-platform/reply-url) · [ID token claims](https://learn.microsoft.com/en-us/entra/identity-platform/id-token-claims-reference)
