# Fictional Entra directory case

This teaching model represents selected facts you could inspect in a portal. It includes no tokens, login response or cloud API calls.

| Object | Tenant | Application/client ID | Local object ID |
|---|---|---|---|
| Alex user | Library | n/a | user-alex |
| Sam user | Library | n/a | user-sam |
| Notes app registration | Library | client-notes | app-notes |
| Notes enterprise application | Library | client-notes | sp-notes |
| Another workload also displayed as Notes | Archive | client-archive-notes | sp-archive-notes |

Notes requires assignment. Alex is assigned the Notes.Read app role. Sam has no app assignment. The Library Notes service principal has no Azure resource grant at the start.

| Request | Your prediction and reason |
|---|---|
| Alex passes the Notes application assignment gate. | |
| Sam passes that gate. | |
| Library Notes reads the Library database-credential secret before a resource grant. | |
| Library Notes reads Payroll after it receives a grant on database-credential only. | |

Propose a resource grant that permits the desired credential read. Give its tenant, recipient object ID, action and exact scope. Explain why the Archive workload would still fail. Name one piece of evidence you would still need to prove Alex can sign in and another that shows Alex cannot open Sam's row.
