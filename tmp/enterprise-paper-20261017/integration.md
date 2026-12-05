# PART II CONNECTION TO CC104

The ADV101 proposal identifies fragmented Community Tax Certificate transactions as the organizational problem and proposes a shared municipal workflow for Aborlan. The CC104 implementation translates that proposal into ePACedula, a working Flask application with persistent records, role-specific interfaces, application processing, payment confirmation, certificate issuance, serial verification, support messages, and treasury reconciliation.

The implementation connects organizational responsibilities to concrete programming operations. Lists hold report rows and related records, dictionaries associate keys with counts or permitted transitions, sets support membership checks, and keyed sorting ranks barangays. Database queries retrieve persistent records; sequential scans validate related payments and compute received balances. These operations are used in actual service features rather than added as isolated algorithm exercises.

## A IDENTIFY THE DATA

The system manages user accounts containing names, email addresses, password hashes, roles, enabled status, and office assignments. Resident profiles add birth date, civil status, citizenship, occupation, contact number, and address. This information supports application preparation and account access. The resident uses the profile for requests, while authorized staff use the relevant details for processing. Password hashes are not presented as readable passwords.

Office and address-directory data identify the municipality, barangay jurisdiction, office contact details, and available location entries. These records determine routing and access boundaries. A barangay officer's assigned office limits the applications and documents that the officer may process. Administrators maintain the directory and assignments. Selected purok, sitio, and street entries are source-backed, and unlisted resident information does not automatically become a public directory entry.

Application records contain a unique reference, applicant and office identifiers, purpose, tax year, assessment inputs, assessed amount, declaration, status, review information, and status history. The application is the linking record for the workflow. Supporting-document metadata identify the stored upload and its checksum; access to the uploaded content is separately protected. Application histories explain which changes were accepted and who performed them.

Payment data contain a transaction reference, application identifier, payment method, amount, status, and confirmation details. Allocation data record the actual collecting office, the tax proceeds, documented national cost, and barangay and municipal shares. Treasury acknowledgment data record the receiving treasury, amount, reference, date, receiving officer, and any void correction. Residents see only their own distribution information, while administrators use these records for reconciliation.

Certificate records store the serial number, linked application, issuing office and officer, issue date, validity date, status, and reissue count. Verification logs record the result of a registry lookup and a fingerprint of the normalized lookup value. Support conversations store the account owner, sender, message text, timestamps, retry token, and read state. Presence sessions store recent heartbeat activity. Notifications and audit events connect these operations to the responsible users and affected records.

The main relationships can be summarized as User to ClientProfile to CedulaApplication to Payment to PaymentAllocation to RemittanceReceipt. CedulaRecord links to the same application, and status history, uploads, documents, verification logs, and audit events provide the relevant supporting records. SupportConversation belongs to one non-administrator user and contains SupportMessage records shared with administrators.

## B IDENTIFY THE DATA STRUCTURES

### Lists and ordered collections

Python lists hold the monthly ranking rows, chart series, share summaries, query results, and filtered report records. ReportService.monthly_request_ranking creates one list of barangay count dictionaries for each month and a list of twelve monthly results. The ordered sequence is appropriate because the interface needs to display rows, sort them, select the first ranked value, and retain every tied leader. The reporting functions also slice in-memory result lists for paginated outputs where applicable.

Lists returned from the ORM are application collections, while the underlying persistent information remains in relational tables. The presence of a database table does not by itself demonstrate a hand-built linked list or search tree. In this project, the meaningful list demonstration is the creation, traversal, filtering, indexing, and sorting of real reporting and payment collections.

### Dictionaries and keyed mappings

Python supports lists, dictionaries, and sets as distinct built-in structures (Python Software Foundation, n.d.-a). The system uses Python dictionaries to map a barangay name to its submitted-request count, a status to permitted next states, and a financial metric to its accumulated total. Dictionary lookup allows the program to associate information with a named key instead of repeatedly searching a separate list of key-value records. The counts mapping supplies zero for a barangay with no requests, and the totals mapping keeps confirmed, received, outstanding, and unapplied amounts distinct.

CedulaService.TRANSITIONS is a dictionary whose values are sets of permitted next statuses. The transition operation retrieves the allowed destinations for the current state and rejects a destination outside that set. This is an adjacency-style representation of the workflow, but the system does not implement breadth-first search or depth-first search over it. Python dictionaries provide the keyed mapping behavior; SHA-256 fingerprinting is a separate cryptographic operation.

### Sets

Sets store role codes, allowed workflow destinations, and online user identifiers. User.has_role builds a set of owned role codes and checks its intersection with the requested roles. PresenceService.online_ids returns distinct active account identifiers, and reporting uses set union to combine known barangays with names present in aggregated records. These operations are appropriate when uniqueness and membership matter more than order.

The JavaScript chat interface also uses Map objects for loaded messages, per-conversation drafts, and retry information. Message identifiers provide keys so repeated polls can update existing entries without duplicating displayed messages. The underlying records remain in the database and are fetched under account access checks.

| Data structure | Data managed | System feature | Supported operation |
|---|---|---|---|
| Python list | Monthly rows and chart series | Barangay analytics | Traverse, sort and display |
| Python dictionary | Barangay counts and metric totals | Ranking and finance totals | Lookup and accumulate by key |
| Dictionary of sets | Allowed status destinations | Application workflow | Retrieve allowed states and test membership |
| Python set | Role codes and online user IDs | Authorization and presence | Intersection, union and membership |
| JavaScript Map | Message IDs, drafts and retry tokens | Support chat | Keyed update and duplicate-free merge |

No separate stack, FIFO queue, linked-list class, or custom search-tree implementation is claimed. The office application queue is a filtered database work list; its interface label does not make it a queue data structure.

## C IDENTIFY THE ALGORITHMS

### Algorithm 1 Keyed sorting and monthly leader selection

ReportService.monthly_request_ranking aggregates submitted applications for each issuing barangay within Manila-time month boundaries. It constructs list rows from those counts and calls sorted with the key (-count, name). A higher request count therefore appears first; barangay names determine the order among equal counts. A scan then collects every name whose count equals the first row's count. If all counts are zero, the leader list is empty.

This operation solves an actual reporting need: administrators can identify the busiest issuing barangay in a month without manually comparing every row. It uses Python's built-in stable sort, documented by the Python Software Foundation (n.d.-c). The project calls the built-in function; it does not contain a handwritten implementation of the internal sorting algorithm.

{{code:ranking}}

For b barangay rows, the application-side sort has O(b log b) worst-case comparison cost, followed by an O(b) scan to collect ties. The function repeats the operation for twelve months and also performs database aggregation queries. The database work is additional and depends on the schema, stored records, indexes, and query plan; it is not represented as constant-time access.

### Algorithm 2 Sequential validation and financial aggregation

CedulaService.issue scans the application's related payments and sums only confirmed amounts. Issuance is rejected if that total is below the assessment. FinanceService.shares scans acknowledgment records for a selected recipient, excludes voided entries, sums active received amounts, and subtracts the result from the allocated share. FinanceService.summary traverses confirmed payments and accumulates the separate reconciliation totals.

These are linear processing operations over real financial records. For p related payments, the payment-coverage scan is O(p). For r acknowledgments, one recipient's receipt scan is O(r); the fixed set of three recipients keeps all share calculations linear in r. These operations make underpayment, partial acknowledgment, and void corrections visible in the service workflow.

### Algorithm 3 State transition validation

CedulaService.transition retrieves the permitted destinations for the application's current status from TRANSITIONS. If the requested destination is absent, it raises InvalidTransition. Otherwise, it updates the status, increments the application version, creates a history entry, records an audit event, and creates a notification. A valid destination alone does not bypass other business checks; issuance separately checks approval, active office, and sufficient payment.

The dictionary-and-set membership step has expected O(1) lookup behavior for the in-memory structures, while persistence and notifications add database work. This operation prevents arbitrary workflow changes and provides a direct connection between the data structure and the application's organizational rules.

{{code:transition}}

### Algorithm 4 SHA256 fingerprinting and document checksums

TokenService.fingerprint normalizes a lookup value using strip and upper, encodes it as UTF-8, and returns its SHA-256 hexadecimal digest. VerificationService stores that fingerprint in the verification log. DocumentService.generate_pdf and UploadService.save compute SHA-256 checksums for document payloads. These uses support traceability of lookup activity and identification of document content.

Hashing processes the input bytes and returns a fixed-length digest; its work grows with the input length. The application uses the hashlib implementation rather than writing SHA-256 itself (Python Software Foundation, n.d.-b). A checksum does not independently prove a document's legal authenticity. Public certificate verification still looks up the printed serial in the registry and evaluates its stored status and dates.

{{code:hash}}

### Algorithm 5 Database search and filtered retrieval

Record lists use SQLAlchemy query filters for references, names, statuses, offices, dates, and payment amounts. search_query escapes wildcard characters from the entered term and applies case-insensitive matching to the selected columns. Public verification normalizes the serial and performs an equality lookup against CedulaRecord.reference_number. Pagination limits list pages rather than transmitting every matching record to the browser.

These features demonstrate meaningful retrieval over persistent application data. They are database-backed searches, not Python binary search or interpolation search. Their execution cost depends on the database's query plan and indexes. A leading-wildcard text match may examine many records, so the documentation does not claim that every search runs in O(log n).

### Algorithm 6 Treasury allocation and concurrency checks

FinanceService.allocate validates that the payment is confirmed and that the allocated tax equals the assessment. It records documented national cost, computes local proceeds, and applies the barangay or direct-municipal collection rule. For barangay collections, the barangay share is rounded to centavos and the municipality receives the exact remainder. Extra payment remains unapplied rather than being distributed as tax.

FinanceService.acknowledge validates the receiving treasury, amount, reference and date. It increments the allocation's version before reading the remaining share, then rejects an acknowledgment larger than the available balance. SQLAlchemy's version counter rejects a stale concurrent write rather than allowing two administrators to record against the same outdated balance (SQLAlchemy, n.d.). Voiding preserves the acknowledgment record and restores the amount to the outstanding balance.

## D SYSTEM TO ALGORITHM MAPPING

| System feature | Data structure | Algorithm or operation | Purpose |
|---|---|---|---|
| Monthly barangay leaders | List of dictionaries | Keyed sort and tie scan | Rank submitted requests and show ties |
| Payment coverage before issuance | Related-payment list | Conditional sum | Block issuance without sufficient confirmed payment |
| Treasury share balances | Receipt list and total dictionary | Filter, sum and subtraction | Show received and outstanding amounts |
| Application status changes | Dictionary of sets | Lookup and membership validation | Enforce permitted transitions |
| Account permissions | Role-code set | Set intersection | Check required role membership |
| Online indicators | Set of user IDs | Time-window filtering and membership | Display recent account activity |
| Serial verification | Persistent certificate records | Normalization and SQL equality lookup | Return registry status |
| Verification activity log | Lookup string and digest | SHA256 fingerprinting | Record normalized lookup fingerprints |
| Support message display | JavaScript Map | Merge by ID and ordered rendering | Avoid duplicate messages during polling |
| Concurrent receipt | Versioned allocation record | Optimistic version check | Reject stale financial writes |

The mapping meets the minimum CC104 requirement through meaningful list and keyed-mapping use, together with sorting, sequential processing, membership validation, and hashing. The selected operations contribute directly to the proposed municipal service.

# PART III WORKING SYSTEM REQUIREMENT

## System overview and implemented functions

The working application uses Flask Blueprints, Jinja templates, SQLAlchemy models, and service classes. The local database is SQLite; configuration supports PostgreSQL for a prepared deployment. It provides resident registration and profile maintenance, office-routed applications, correction and resubmission, payment submission and confirmation, approval, PDF issuance, registry verification, revocation, and reissuance.

Administrative functions include account and office assignments, location maintenance, audit viewing, reporting, monthly barangay leaders, private user support, presence indicators, and treasury reconciliation. Reports distinguish applications, certificates, payment records and verification activity. Resident payment views show the relevant distribution and acknowledgment history, while finance totals distinguish confirmed, received, outstanding, and unapplied amounts.

The application supports adding, viewing, updating, searching, sorting and processing records where the role permits. Financial and certificate corrections preserve accountability: acknowledgments are voided with a reason, certificates can be revoked, and accounts or directory entries can be deactivated. A generic hard-delete operation for completed financial records is not part of the demonstrated workflow.

## Users and responsibilities

Residents own their profiles, applications, payment views and private support conversations. Barangay officers process records belonging to their active assigned office. Municipal officers retain centralized visibility through their municipal office assignment. Verifiers perform registry checks. Administrators maintain users and offices, oversee activity, respond through the support inbox, and record collection allocation and treasury acknowledgments.

Office restrictions and account ownership are enforced on the server, including protected downloads and exports. The support inbox is shared among administrators, while a non-administrator account can access only its own conversation. Presence represents recent visible-session activity and is separate from whether an account is enabled.

## System process

The main process is registration, profile completion, draft preparation, submission, office review, payment handling, approval, issuance and later verification. A correction request returns the application to the resident before resubmission. Rejected or cancelled requests remain part of the record rather than being silently removed. Treasury reconciliation begins after confirmation and uses its own allocation and acknowledgment history.

{{figure:workflow}}

Figure 1. Working application and treasury process. The diagram reflects implemented stages; approval and payment checks still apply at their respective service operations.

## Implementation status and limitations

The core local workflow is implemented and tested. Support and presence use periodic HTTP polling, not WebSocket delivery. The public verifier uses the certificate serial; the project does not claim a public QR-token verification flow. Email, SMS, bank transfers, and connections to external government registries are not demonstrated integrations.

The assessment function is a demonstration rule and must be aligned with approved local requirements before official use. Allocation reflects the collecting-treasury distinction in Section 164 of Republic Act No. 7160, but actual collection authority and cost evidence must be supplied by the responsible office. The project demonstrates a focused enterprise-service application; it does not establish operational deployment, complete legal compliance, or a full municipal ERP.

# PART IV DEMONSTRATION

## Demonstration explanation

The system solves the problem of disconnected application, payment, communication, and certificate information. Its intended users are residents, barangay and municipal issuing personnel, verifiers, and administrators. Its main data are the linked account, profile, office, application, payment, allocation, acknowledgment, certificate, support, notification, and audit records explained in Part II.

The demonstration should connect interface behavior to source code. Changing the monthly ranking period should be followed by showing the count dictionary, sorted row list and tie selection. Confirmed-payment checking should be connected to the conditional sum before issuance. Serial verification should be connected to normalized SQL lookup and the SHA-256 fingerprint used in logging. These explanations establish the relation between ADV101 process integration and CC104 programming decisions.

## Demonstration sequence

| Step | Interface action | Expected demonstration |
|---|---|---|
| 1 | Sign in as resident and officer in separate sessions | Different role navigation and access |
| 2 | Prepare and submit a resident request | Linked application and office record |
| 3 | Search and sort the authorized office list | Server-side matching and ordering |
| 4 | Request a correction and resubmit | Valid status changes and history |
| 5 | Record and confirm sufficient payment | Payment linked to the application |
| 6 | Approve and issue the certificate | Guarded issuance and PDF output |
| 7 | Verify the printed serial | Registry result and verification log |
| 8 | Record collection allocation and partial acknowledgment | Correct shares and remaining balance |
| 9 | View the resident's payment distribution and send a support message | Ownership protection and cross-session updates |
| 10 | Open monthly barangay leaders and show the relevant source function | List, dictionary, sorting and tie behavior |

During explanation of the improved process, emphasize that related records are reused instead of recreated independently. The system can make follow-up and reconciliation more traceable, while operational time savings and satisfaction still require measurement. Development applies data-structure choices through the service layer and validates the resulting behavior with automated and browser tests.

# PART V CC104 REQUIRED OUTPUTS

## Working application and source code

The working application and complete project source are maintained in the ePACedula project directory. Entry points include run.py and wsgi.py; application setup is in app/__init__.py. The dependency list is requirements.txt. Database revisions are under migrations/versions, and automated tests are under tests. Credentials and live database secrets must not be included in a submitted source archive.

The source-code demonstration should identify actual functions rather than presenting an unrelated algorithm sample. The following locations were verified against the source snapshot reviewed on October 17, 2026.

| Source location | Relevant implementation |
|---|---|
| app/services/report_service.py line 18 | monthly_request_ranking and keyed ranking |
| app/services/cedula_service.py lines 20 and 65 | TRANSITIONS and transition validation |
| app/services/cedula_service.py line 106 | Confirmed-payment coverage before issuance |
| app/models/__init__.py line 64 | Role-code set intersection |
| app/services/view_service.py line 17 | Escaped query-term matching |
| app/services/token_service.py line 20 | Normalized SHA256 fingerprint |
| app/services/finance_service.py lines 25, 49 and 61 | Allocation, receipt scans and acknowledgment checks |
| app/services/presence_service.py line 28 | Recently active user-ID set |
| app/static/js/support.js | Message Map, draft Map and retry Map |

## Screenshots of the working system

The following figures show the actual local application with controlled test records. Names, amounts and request counts in these screens illustrate the test scenario; they are not municipal collection totals or evidence of live deployment.

{{figure:screen_overview}}

Figure 2. Administrator treasury totals. Confirmed collections, acknowledged amounts, outstanding shares and unallocated funds appear as separate measures.

{{figure:screen_distribution}}

Figure 3. Resident view of a payment's allocated shares and received balances. In this controlled case, partial municipal receipt leaves a visible remaining balance.

{{figure:screen_ranking}}

Figure 4. Monthly highest-request barangay highlight. The reporting function also produces twelve monthly summaries and handles ties and empty periods.

{{figure:screen_chat}}

Figure 5. User-to-administrator support conversation in the actual local interface. The controlled messages demonstrate saved communication and recent-activity information.

## Test results

The automated suite was executed against isolated test databases on October 17, 2026. The captured result is 48 passed in 30.49 seconds. These tests cover the original workflow and the support, presence, finance and monthly-ranking additions. Each test result describes controlled local inputs and assertions; it does not represent a measured result from municipal operations.

| Test case | Input or condition | Expected result | Actual result | Status |
|---|---|---|---|---|
| Complete request | Valid resident-to-verifier sequence | Request issued and serial verified | Assertions passed | Pass |
| Invalid transition | Unsupported status change | Issuance rejected | Rejection asserted | Pass |
| Address registration | Selected and unlisted address cases | Valid profile retained; directory protected | Assertions passed | Pass |
| Office boundary | Other barangay record and export | Access denied | Denial asserted | Pass |
| Search and sort | Name, status and ordering queries | Correct private, ordered page | Assertions passed | Pass |
| Serial privacy | Public registry lookup | Limited result and activity log | Assertions passed | Pass |
| Upload validation | Valid and mismatched file signatures | Accepted or rejected as appropriate | Assertions passed | Pass |
| Chat privacy | Two accounts and retry token | Private thread; no duplicate send | Assertions passed | Pass |
| Chat validation | Oversized text, invalid JSON and missing CSRF | Invalid write rejected | Rejection asserted | Pass |
| Presence sessions | Multiple sessions, timeout and logout | Correct online or offline state | Assertions passed | Pass |
| Treasury shares | Barangay and municipal collection cases | Correct allocation and centavos | Assertions passed | Pass |
| Partial receipt | Supported partial amount and later void | Balance updated; history retained | Assertions passed | Pass |
| Financial rejection | Excess amount or duplicate reference | Acknowledgment rejected | Rejection asserted | Pass |
| Concurrent receipt | Two stale allocation views | Stale second write rejected | Rejection asserted | Pass |
| Monthly leaders | Ties, empty months and Manila boundary | Correct leaders and period | Assertions passed | Pass |

The results support the tested local behaviors, including ownership and office boundaries, financial reconciliation, and valid workflow processing. The finance concurrency test simulates a stale view and verifies that the outdated write is rejected. It is a correctness test, not a large-scale performance or load test.

{{figure:test_log}}

Figure 6. Captured automated test output from the current source snapshot. The output is reproduced as a log figure for readability.

The existing browser validation records contain 18 workflow checks and six final checks using separate administrator and resident Chrome sessions. They cover message delivery and seen state, online and offline indicators, allocation and partial acknowledgment, resident visibility and live updates, monthly ranking, desktop and mobile layout, and JavaScript error checks. The recorded checks passed without JavaScript runtime errors. These browser records are distinct from the newly executed 48-test automated suite.

The local migration was also checked on a copy before the workspace upgrade. Existing users, applications, payments and certificates retained matching row fingerprints, and the model-to-database schema comparison reported no differences at revision f3a61017. These checks support local data preservation but do not prove a remote PostgreSQL migration, restore drill or production deployment.

## Demonstration of the implemented structures and algorithms

To demonstrate list and dictionary use, open monthly_request_ranking and follow the database counts into the count dictionary, row list, keyed sort and leader scan. Use two barangays with equal counts to show that both appear as leaders. An empty period should return no leader rather than assigning first place to an arbitrary zero-count barangay.

To demonstrate sequential processing, show the confirmed-payment sum in the issuance guard and the active-acknowledgment sum in FinanceService.shares. Use a partial receipt and a void correction to connect filtering and subtraction to visible financial outcomes. To demonstrate hashing, show TokenService.fingerprint and its use in VerificationService._log; explain why that fingerprint is different from database search and password hashing.

The documentation, source locations, diagrams, screenshots and controlled test results together show that the proposal has been translated into a working application. Final submission of the source package and live presentation remains an academic submission activity; the presence of these files alone does not establish that an instructor has accepted them.

# PART VI PROOF OF CC104 ACTIVITIES

The following activity records separate available technical artifacts from evidence of individual participation. The named project member is Devine Grace Mahinay. Dates, additional participants and authentic event images should be completed from the actual activity record. A software screen cannot substitute for a photograph or collaboration record showing who performed an activity.

## Activity 1 Data modelling and service design

Description: Define the account, profile, office, application, payment, certificate and history relationships. Extend the model for support conversations, presence, allocation and treasury acknowledgments. The resulting structure connects the service workflow and constrains record ownership.

Proof: Figures 1 and 2 document the resulting design and interface. [Insert the authentic design or coding-session image and date.]

Figure 7. [Insert a caption identifying the actual data-modelling or service-design activity.]

Participants: [Confirm who participated in the activity.]

Output or result: Linked SQLAlchemy models, service boundaries and versioned migration definitions.

## Activity 2 Algorithm implementation and interface development

Description: Implement and connect the reporting lists and dictionaries, keyed ranking, workflow membership checks, payment scans, registry lookup and support-message Maps. The source locations in Part V identify the relevant working operations.

Proof: [Insert an authentic programming or collaboration screenshot, including its actual date.]

Figure 8. [Insert a caption identifying the actual development activity and code being worked on.]

Participants: [Confirm the participants.]

Output or result: Connected web features and explainable data-structure operations in the application source.

## Activity 3 Debugging and validation

Description: Execute the automated workflow, privacy, authorization, verification and finance tests in isolated databases. Review browser behavior using separate role sessions and check desktop and mobile layouts. The technical records report 48 automated tests passing and 24 recorded browser checks passing.

Proof: Figure 6 reproduces the current automated result; Figures 2 to 5 illustrate the working interface. [Insert authentic participant or debugging-session proof and its date.]

Figure 9. [Insert a caption identifying the actual testing activity and participants.]

Participants: [Confirm the people who performed or observed this testing activity.]

Output or result: Passing local test records, browser validation records, and identified deployment limits. No user-acceptance survey result is inferred from these technical checks.

## Activity 4 Revision review and demonstration preparation

Description: Review the agreement between the ADV101 proposal, implemented functions, source-code mapping and demonstration sequence. Document any instructor consultation, group rehearsal or presentation only after that event has taken place.

Proof: [Insert authentic consultation, review or rehearsal evidence and its date.]

Figure 10. [Insert a descriptive caption for the actual review or rehearsal activity.]

Participants: [Confirm the actual participants and presenters.]

Output or result: [Record the actual feedback, revisions and presentation decisions.]

## Final ADV101 and CC104 connection

The ADV101 proposal defines the Aborlan service problem, the connected organizational process, the shared information, and the planned rollout. The CC104 implementation demonstrates these ideas through persistent records, role-specific interfaces, appropriate in-memory data structures, meaningful algorithms, and controlled validation. The resulting application supports a focused municipal service and provides a basis for an authorized pilot rather than claiming the breadth or operating guarantees of a commercial ERP.

# REFERENCES

ePACedula project source code. (2026). ePACedula application and validation records [Unpublished computer software]. Local project source snapshot reviewed October 17, 2026.

Python Software Foundation. (n.d.-a). Data structures. Python 3.13 documentation. https://docs.python.org/3.13/tutorial/datastructures.html

Python Software Foundation. (n.d.-b). hashlib Secure hashes and message digests. Python documentation. https://docs.python.org/3/library/hashlib.html

Python Software Foundation. (n.d.-c). Sorting techniques. Python 3.13 documentation. https://docs.python.org/3.13/howto/sorting.html

Republic Act No. 7160. (1991). Local Government Code of 1991. Supreme Court E-Library. https://elibrary.judiciary.gov.ph/thebookshelf/showdocs/2/53542

SQLAlchemy. (n.d.). Configuring a version counter. SQLAlchemy 2.0 documentation. https://docs.sqlalchemy.org/en/20/orm/versioning.html
