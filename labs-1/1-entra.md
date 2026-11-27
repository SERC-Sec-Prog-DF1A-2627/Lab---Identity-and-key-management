# Lab 1 · Microsoft Entra ID

**30 minutes.** Work on the live route when you can create or use an authorised teaching tenant. Otherwise complete the [Entra case](#route-b--entra-case). This identity exercise uses no Key Vault. Leave your student subscription in its original directory.

## Route A · Your own practice directory

### 1. Create or select your directory · 8 minutes

1. Sign in to the [Microsoft Entra admin center](https://entra.microsoft.com/) with your existing account. On **Entra ID → Overview → Manage tenants → Create**, look for **Microsoft Entra ID** (Workforce). (Try the [direct link](https://portal.azure.com/#view/Microsoft_AAD_IAM/SelectTenantType.ReactView) if you cannot find it.)
2. If available and authorised, supply a fictional organisation name, a unique initial domain and the appropriate country or region. Review, create, then switch directories using the portal directory switcher. Verify the tenant name and initial domain in **Overview**. Use only your isolated test directory. An instructor-provided teaching tenant with delegated permissions also works.
3. If you cannot create a tenant, users or app registrations there, record the short reason and switch to Route B. Microsoft restricts additional Workforce tenant creation to eligible paid customers. Organisation settings and delegated roles can also restrict the action. The class requires no paid sign-up or subscription transfer.

### 2. Create two human identities · 6 minutes

Open **Entra ID → Users → All users → New user → Create new user**. Create enabled cloud-only users **Alex Notes Test** and **Sam Notes Test** in your test domain. Use distinct usernames, such as `alex-notes-test` and `sam-notes-test`. Leave their directory roles unassigned. The lab checks configuration using your operator session. Keep the generated passwords private. There is no sign-in as either test user.

If you are using a shared teaching tenant, add your instructor’s assigned suffix to each name and to the app name in step 3. In your submission use **Alex** and **Sam** as aliases. Note which practice directory contains them.

### 3. Register an app and find its service principal · 6 minutes

1. Go to **Entra ID → App registrations → New registration**. Name it **College Secure Notes Lab**. Choose **Accounts in this organizational directory only**. Leave the redirect URI empty. Select **Register**.
2. In the app's **Overview** find **Application (client) ID**, the registration’s **Object ID**, and **Directory (tenant) ID**. Use aliases in your evidence, such as `client-notes` and `app-object-notes`.
3. Open **Enterprise applications → All applications** and find **College Secure Notes Lab**. In **Overview** or **Properties**, compare its **Application ID** and **Object ID** with those of the app registration. The Application ID matches. This service principal has its own Object ID. The portal registration creates this service principal in the app's home tenant. The exercise needs no client secret, redirect URI or application code.
4. Explain which object an administrator would select as the workload recipient of an Azure resource role.

### 4. Assign the application role and inspect the boundary · 7 minutes

1. Back in **App registrations → College Secure Notes Lab → App roles → Create app role**, use display name **Notes Reader**, allowed member type **Users/Groups**, value **Notes.Read** and description **Read notes in the practice application**. Enable the role and apply.
2. In **Enterprise applications → College Secure Notes Lab → Properties**, set **Assignment required?** to **Yes** and save. In **Users and groups → Add user/group**, choose only **Alex Notes Test** and the **Notes Reader** role, then select **Assign**. Use a direct user assignment.
3. Verify that Alex appears with that role and Sam is absent. Write which request you expect to pass the assignment gate and which you expect to fail. This application registration has no deployed login or notes routes. Record a live **configuration observation** and a **prediction**.
4. Both users are in the tenant. Why can their application access differ? What additional assignment would the Notes service principal need to read an Azure Key Vault secret?

### 5. Close the practice resources · 3 minutes

Keep redacted evidence. In your practice directory remove the lab assignment, delete the app registration and check its Enterprise applications entry. If the lab service principal still appears, remove that specific entry if authorised. Delete the two lab users. If you created an otherwise empty, disposable tenant, follow the documented directory deletion checks only after confirming the exact target directory and your authority to delete it. If a check blocks deletion, record the issue for the tenant owner.

## Route B · Entra case

1. Open [the fictional configuration and request cases](../cases/entra-case.md). Work through the identity and permission questions by hand. You can also use a printed copy.
2. If Python is available, predict the four results first, then run the command below from the repository root. It compares fictional assignments with requests and shows what changes when the workload receives a narrow resource grant.

~~~bash
python3 tools/entra_case.py
~~~

3. Record at least one assignment outcome and one resource access outcome. Identify what evidence would prove a sign-in. Compare the application/client ID and the service principal object ID. If you attempted the live route, include the blocker separately.

**References**  
[Create a Workforce tenant](https://learn.microsoft.com/en-us/entra/fundamentals/create-new-tenant) · [Add users](https://learn.microsoft.com/en-us/entra/fundamentals/how-to-create-delete-users) · [App and service principal objects](https://learn.microsoft.com/en-us/entra/identity-platform/app-objects-and-service-principals) · [App roles](https://learn.microsoft.com/en-us/entra/identity-platform/howto-add-app-roles-in-apps) · [User assignments](https://learn.microsoft.com/en-us/entra/identity/enterprise-apps/assign-user-or-group-access-portal) · [Directory deletion checks](https://learn.microsoft.com/en-us/entra/identity/users/directory-delete-howto)
