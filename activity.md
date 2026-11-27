# Who needs which permission

**15 minutes.** Work in two pairs and one group of three. Pick a reader and a reviewer. In the trio, a third person records evidence. Swap roles after the first two scenarios and again after the third. In a pair, the reviewer can record the decisions. Working alone? Predict each result, then challenge your prediction by changing the tenant, scope or key version and explaining the effect.

## The scenario

College Secure Notes belongs to the fictional **Library** tenant. Alex is a staff member. The Notes service runs as a workload identity. It retrieves its own configuration secret and uses one notes key. The records manager handles key rotation. A second secret named **Payroll** and a second tenant named **Archive** are outside the application's remit.

For every request record **identity**, **permission and scope**, **expected result** and **evidence that would prove it**.

| Request | What to decide |
|---|---|
| Alex opens the Notes application. | Where is Alex assigned access to the app? What separate test proves Alex can read only their own row? |
| The Notes workload reads its configuration. It then tries to read Payroll. | Give the narrowest scope you can express. What should each result show? |
| A workload with the same display name from Archive tries to use the Library notes key. | Identify the fields you would compare before reasoning about a role assignment. |
| The records manager rotates the notes key. Next, the app reads a note saved last week. | Decide who rotates. Identify which key material must be available and which record data you would retain. |

Choose one row and prepare a 20-second explanation. For the denied Payroll read, explain why a 404 or a network timeout alone is weak evidence for authorisation.
