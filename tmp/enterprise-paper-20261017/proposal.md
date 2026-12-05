# 1 PROJECT TITLE

ePACedula Electronic Aborlan Community Tax Certificate Management and Verification System

The project proposes a centralized, multi-office application for Community Tax Certificate services in Aborlan, Palawan. Its purpose is to connect resident requests, barangay and municipal processing, payment confirmation, treasury reconciliation, certificate issuance, and serial verification through a shared record. The accompanying CC104 documentation explains the working implementation and its validation.

# 2 INTRODUCTION AND ORGANIZATION BACKGROUND

The organizational setting is the Municipality of Aborlan, Palawan, and its barangay service offices. Community Tax Certificate transactions involve residents, issuing personnel, authorized treasurers, administrators, and parties checking certificate validity. These participants need consistent information about the applicant, the request, payment, issuing office, and certificate status. The Local Government Code provides the national framework for community tax collection and distribution of proceeds (Republic Act No. 7160, 1991).

The application directory includes Aborlan's 19 barangays and separates barangay issuing offices from the municipal treasury. Residents provide account and address information, prepare applications, and follow their requests. Barangay staff process records within their assigned issuing office, while municipal staff and administrators have the broader visibility allowed by their roles. Verifiers check a printed serial through the registry without receiving the complete applicant profile.

The operational scenario addressed by the project is a process in which application details, payment records, follow-up concerns, and certificate checks can become disconnected when maintained through separate forms, files, and conversations. Such fragmentation can require repeated data entry and make it difficult to establish the latest transaction status. This scenario guides the proposed improvement; a measured baseline for actual office processing time, transaction errors, or resident satisfaction remains to be established during an authorized pilot.

ePACedula introduces one application reference that connects the related service records. The current working system uses Flask and Jinja templates, SQLAlchemy models, a local SQLite database, and a configuration option for PostgreSQL. Its interfaces support resident, officer, verifier, and administrator responsibilities. A shared database makes the proposal an integrated municipal service application, while the limited service scope keeps it feasible for an academic implementation.

The need for improvement is therefore the need for continuity and accountability across a public-service transaction. Residents should be able to understand the progress of their requests, staff should work from consistent records, and administrators should distinguish confirmed collections from treasury acknowledgments and outstanding balances. The proposed deployment must combine the software with authorized collection procedures, training, privacy safeguards, and verified local operating rules.

# 3 ORGANIZATIONAL PROBLEM

The central problem is the fragmentation of information across the cedula service process. When applicant records, office reviews, payments, and certificate verification are not connected, the next person handling a transaction may need to reconstruct what has already happened. Repeated follow-ups and inconsistent copies can increase administrative work and obscure responsibility for pending actions.

Residents are affected when they cannot determine whether their application needs correction, is awaiting payment, or is ready for issuance. Issuing staff are affected when payment confirmation and application decisions are not traceable to a shared request. Administrators are affected when collections, allocations, and actual treasury receipts are treated as a single amount even though they describe different stages of accountability.

A related problem is the lack of readily comparable barangay service information. Raw lists of applications do not immediately show which issuing barangay has the highest number of submitted requests in a month. Without consistent reporting periods, administrators may compare records from different dates or confuse requests with certificates actually issued. This can weaken scheduling, workload review, and decisions about support needs.

The project addresses these problems through linked records, explicit statuses, office-based authorization, private support conversations, and defined reporting measures. It does not assume that the software alone proves collection authority or changes the legal status of a certificate. Those matters remain subject to municipal authorization and the applicable government rules.

# 4 PROPOSED ENTERPRISE SYSTEM

ePACedula is proposed as a specialized enterprise application for municipal Community Tax Certificate management and verification. It connects several organizational functions through a common database rather than providing unrelated record-entry screens. Its enterprise characteristics are shared data, coordinated workflows, defined user responsibilities, centralized oversight, and traceable transactions.

Residents will register, maintain their profile, select an eligible issuing office, prepare an application, upload supported documents, and submit it for review. The issuing office will review the request, request corrections when necessary, record or confirm payment, approve eligible applications, and issue a certificate. The application maintains status history and notifications so that these actions remain connected to the original request.

The proposed service also includes PDF certificate generation, serial-number verification, certificate revocation and reissuance, filtered records, CSV and PDF reports, and account administration. The support feature provides a private user-to-administrator conversation with saved messages and unread or seen indicators. Active and offline indicators reflect recent session activity and help administrators identify whether a user may currently be available.

For treasury oversight, an administrator will record the actual collecting treasury and the resulting allocation for a confirmed payment. Separate acknowledgment records will show what each treasury has received or credited and what balance remains. Residents can view the distribution and acknowledgment history of their own payments. No allocation or acknowledgment entry initiates a bank transfer.

The working implementation already demonstrates these core functions. Deployment as an official municipal service remains a proposed organizational activity requiring approval, finalized assessment rules, secure hosting, backup arrangements, and staff acceptance. The project is not presented as a complete ERP covering procurement, payroll, inventory, or all municipal operations.

# 5 APPLICATION OF ASSIGNED FOCUS AREAS

The assigned geographic focus is Aborlan. This focus is applied through the municipality's barangay service context, issuing-office assignments, resident address directory, and centralized oversight. It determines the organizational boundaries and users of the proposal rather than serving only as a place name in the title.

Business process integration is applied when a resident's submitted application becomes the record used for review, correction, payment confirmation, issuance, and verification. Staff do not need to create an independent payment application or a disconnected certificate entry. The same reference and related database identifiers allow each function to use the appropriate information from the preceding stage.

Data integration is applied through linked user, profile, office, application, payment, allocation, acknowledgment, certificate, and audit records. Barangay staff access is restricted to their assigned office. Municipal oversight can compare activity across offices without requiring separate databases to be manually consolidated. Monthly reporting groups submitted requests by issuing barangay and uses Manila-time boundaries.

Digital service improvement is applied through online request preparation, status notifications, resident payment visibility, private support messages, and a public serial registry. These capabilities can reduce avoidable follow-ups and support more consistent handling, but their organizational impact must be measured after a pilot. Local usability and acceptance work will determine whether the proposed service meets the needs of Aborlan residents and staff.

# 6 BUSINESS PROCESS INTEGRATION

In the current-process scenario considered by the proposal, an applicant provides personal details, staff assess the request, payment is received or documented, and an authorized office issues the certificate. A later inquiry may require locating the application, finding payment evidence, and checking the certificate record separately. The proposed process keeps these stages connected and assigns each action to an authorized user.

The integrated process begins with account registration and a resident profile. The resident prepares a draft and submits it to an eligible issuing office. The officer reviews the submitted details, returns a correction request or advances the transaction, and checks the required payment. The system records each accepted status transition and notifies the resident. A certificate can be issued only after approval and sufficient confirmed payment.

Treasury reconciliation follows payment confirmation as a distinct accountability process. The administrator records the actual collecting treasury, allocates the assessed proceeds, and records acknowledgment evidence for the relevant shares. A partial acknowledgment leaves the unpaid portion visible. If an acknowledgment is incorrect, voiding it with a reason restores the balance while retaining the original history. This prevents a correction from silently erasing financial evidence.

Support and reporting use the same operational context. A resident can contact administrators about a request or payment without exposing another user's conversation. Administrators can review monthly request leaders and distinguish submitted requests from issued certificates. The integration connects people and information while preserving the different responsibilities of applicants, issuing staff, and administrative oversight.

{{figure:workflow}}

Figure 1. Proposed integrated application and treasury workflow. The branches show that certificate issuance and treasury reconciliation share confirmed payment data but retain distinct responsibilities.

# 7 SYSTEM AND DATA INTEGRATION

The system collects the information required to identify the account, describe the applicant and address, route the application, record assessment inputs, document payment, and maintain certificate validity. Related records use foreign keys and unique references. An application links to the client profile and issuing office; payments link to that application; an allocation links to its payment; acknowledgments link to the allocation; and the issued certificate links back to the application.

The application follows a modular Flask structure. Authentication, resident services, office operations, verification, administration, support, and finance routes use shared service and model layers. This is internal integration within one web application, not a claim that separate government systems have already been connected. Flask's application factory pattern supports the separation of setup and configuration from individual request handling (Pallets, n.d.).

SQLite supports local development and controlled validation. PostgreSQL is available through the database configuration for an appropriately prepared deployment. Versioned migrations support schema changes. The latest local upgrade created the support, presence, allocation, and acknowledgment tables without changing the preserved application and payment records. Production deployment requires applying the migration to the intended database and verifying backups and restore procedures.

Data accuracy is supported by form validation, database constraints, duplicate-reference checks, workflow guards, and transaction rollback on rejected financial writes. Role and office checks limit access. Supporting uploads are validated by file content, and downloaded records are checked against the requester's access. Public verification returns limited registry information rather than income, complete address, payment details, or support messages.

The address directory contains source-backed barangay and selected sublocation entries. It permits authorized maintenance and unlisted resident entries instead of asserting that every local purok or street has already been verified. External email, SMS, banking, and government registry integrations are outside the demonstrated implementation.

{{figure:architecture}}

Figure 2. Shared application and data architecture. Role-specific interfaces use common services and linked records within a single municipal application.

# 8 IMPLEMENTATION AND CHANGE MANAGEMENT

Implementation should begin with a municipal sponsor and a designated process owner from the treasury or relevant service office. These officials should confirm the service steps, collection authority, certificate handling, assessment rules, access assignments, and required records. The project team should then compare the approved procedure with the working system and document any changes needed before a pilot.

Training should follow actual roles. Residents need guidance on profile accuracy, application submission, correction requests, payment references, and support messages. Barangay staff need practice with their assigned office queue, payment checks, approval, issuance, and record access. Administrators need additional training on user assignment, allocation records, acknowledgment evidence, void corrections, reports, and backups. Verifiers need to understand registry results and the limits of information disclosed.

A phased transition should use a small authorized pilot before wider introduction. The pilot should preserve the office's required original records and use parallel reconciliation until the process owner accepts the results. Existing records should be inventoried and imported only through a reviewed plan; demonstration seed records should not be treated as official transactions. Access should be granted only after roles and office assignments have been confirmed.

Resistance may arise from unfamiliar forms, additional verification steps, unreliable connectivity, or concern about responsibility for corrections. Management should address these issues through demonstrations, written procedures, supervised practice, a designated support contact, and a fallback process. Feedback should be recorded as specific workflow or usability issues rather than assuming that every difficulty requires a software change.

# 9 CRITICAL SUCCESS FACTORS

Management support and process ownership are essential because the system handles regulated transactions and shared records. A designated owner must resolve questions about acceptable evidence, collection authority, account access, and exceptions. Without these decisions, consistent software behavior could still reproduce an incorrect office procedure.

Reliable infrastructure and maintainable operations are also necessary. The deployment needs secure configuration, available workstations or mobile access, reasonable connectivity, monitored hosting, protected uploads, and tested backups. A practical fallback must allow the office to continue serving residents when the application or network is unavailable.

Data quality and user acceptance determine whether the integrated record can be trusted. Staff must enter accurate references, assign the correct collecting treasury, and record acknowledgments only when supported by evidence. Training and clear interfaces should help users distinguish a submitted payment, a confirmed collection, an allocation, and actual receipt by a treasury.

Continuous support is required after introduction. Responsibility for account administration, incident response, changes to legal or local operating rules, and software maintenance should be assigned before expansion. Pilot review should include staff and resident feedback, unresolved defects, financial reconciliation, and the availability of authentic operational evidence.

# 10 SYSTEM EVALUATION AND KPIS

The evaluation will combine software verification with a controlled organizational pilot. Automated tests establish whether specified behaviors pass under local conditions; they do not measure municipal service outcomes. Operational baselines should therefore be collected during the initial observation period and compared with the same definitions after introduction.

The following targets are proposed pilot acceptance criteria, not achieved results. The process owner should approve them after reviewing the baseline and available resources.

| KPI | Current situation | Proposed target | Measurement method |
|---|---|---|---|
| Request processing time | Baseline not yet measured | Reduce median staff processing time by 20% after pilot | Compare timed, equivalent cases before and after pilot |
| First-pass data completeness | Baseline not yet measured | At least 95% complete required fields on submission | Review submitted requests and correction reasons |
| Financial reconciliation | Local rules implemented; pilot not yet performed | Zero unexplained difference between confirmed, received, outstanding and unapplied totals | Reconcile payment and acknowledgment registers |
| Access control | Local authorization tests pass | Zero successful unauthorized cross-office or cross-client access in acceptance tests | Execute approved role and office scenarios |
| Service availability | No production uptime baseline | At least 99% during agreed pilot service hours | Record uptime and incident duration |
| User acceptance | No survey administered | At least 80% positive responses on an approved usability questionnaire | Obtain voluntary, anonymized pilot feedback |

These indicators connect the original problems to measurable outcomes. Processing time and completeness address delays and re-entry; reconciliation addresses financial accountability; access control addresses confidentiality; availability and acceptance address practical usability. The monthly highest-request barangay is a descriptive workload measure, not a staff performance score or proof that one barangay provides better service than another.

# 11 GOVERNANCE ETHICS AND LEGAL CONCERNS

The system processes personal information, assessment inputs, supporting documents, and private conversations. Privacy governance must define the lawful purpose of collection, the information required for that purpose, authorized access, retention, correction requests, and incident handling. The Data Privacy Act requires protection of personal data; software controls alone do not establish complete organizational compliance (Republic Act No. 10173, 2012).

Implemented safeguards include password hashing, authentication, role checks, office restrictions, CSRF protection, rate limits, security headers, validated uploads, and audit events. Support messages render as text, and conversations are accessible only to the account owner and administrators. Public verification returns a limited result. Before live use, the responsible office should approve the privacy notice, retention schedule, personnel obligations, and procedures for handling data-subject requests.

Treasury allocation follows the distinction in Section 164 of the Local Government Code: barangay-treasurer collections have a barangay and municipal sharing arrangement, while direct municipal collections accrue to the municipality. The provision also recognizes actual national printing and distribution costs. The implementation records a documented cost amount rather than inventing a fixed national percentage, and it does not infer the collecting treasury from the resident's address (Republic Act No. 7160, 1991).

Official collection authority, approved assessment rules, and acceptance of electronic certificate outputs must be confirmed by the responsible government office before deployment. The current assessment function is a demonstration calculation requiring local policy validation. No interview, approval, official appointment, external transfer, or completed municipal deployment is asserted by this proposal.

# 12 DIGITAL TRANSFORMATION

The proposal contributes to digital transformation by connecting a public-service transaction from initial request to later verification. Its value lies in reducing disconnected handling: the profile supports the application, payment evidence supports issuance, registry status supports verification, and shared records support oversight. The service can be accessed through responsive web interfaces without requiring a separate native mobile application.

Notifications and saved support conversations provide a consistent communication channel. Treasury distribution views help residents understand the recorded status of their own payments. Monthly barangay analytics provide administrators with information that can inform scheduling and support decisions, while maintaining a distinction between a request count and a completed issuance count.

Long-term transformation depends on reliable adoption and governance. Expansion should follow evaluation of the pilot, correction of approved workflow gaps, integration planning with any authorized external services, and maintenance ownership. Digitizing records is valuable only when the resulting data remain accurate, secure, usable, and connected to the actual service process.

# 13 EXPECTED BENEFITS

Residents are expected to benefit from clearer request status, correction instructions, accessible certificate downloads, and a support conversation that can be revisited. Payment distribution information can reduce uncertainty about recorded allocations and treasury acknowledgments. These benefits are expected outcomes to be evaluated during the pilot rather than claims of measured satisfaction or reduced travel.

Issuing personnel are expected to benefit from consistent application records, searchable and sortable lists, payment checks, and certificate status controls. Office restrictions keep their work focused on the assigned jurisdiction. Administrators are expected to benefit from centralized oversight, defined reconciliation totals, user-presence indicators, and monthly request comparisons across barangays.

For management, the main benefit is a more traceable basis for decisions. Linked records make it possible to identify pending stages and review recorded actions without treating separate spreadsheets or messages as the authoritative source. Actual cost savings, productivity gains, and service improvements must be calculated from pilot evidence and should not be assumed from feature availability alone.

# 14 IMPLEMENTATION PLAN

The proposed rollout uses eight phases over an indicative twelve-week period after organizational approval. This is a deployment and acceptance plan for the working academic system; it does not imply that these dates describe completed group activities. Duration and responsibility should be confirmed with the municipality and the instructor.

| Phase | Major activities and period | Responsible role | Expected output |
|---|---|---|---|
| Planning | Week 1; confirm scope, authority and resources | Municipal sponsor and project team | Approved pilot scope and owners |
| Requirements | Weeks 1 to 2; validate local forms, rules, evidence and privacy needs | Process owner and project team | Signed requirements and acceptance criteria |
| Design | Weeks 3 to 4; review workflows, roles, data and hosting | Project team and designated IT staff | Approved process and deployment design |
| Configuration | Weeks 5 to 7; align assessment, accounts, offices and deployment settings | Developers and process owner | Pilot-ready configuration and migration plan |
| Testing | Weeks 8 to 9; execute acceptance, security and restore checks | Testers and office representatives | Issue log and accepted test report |
| Training | Week 10; supervised role-based practice | Trainers and office supervisors | Trained users and operating guide |
| Deployment | Week 11; backed-up migration and limited pilot | Authorized IT staff and treasury owner | Monitored pilot and fallback readiness |
| Evaluation | Week 12 onward; review KPIs and reconcile records | Management and process owner | Pilot evaluation and improvement decisions |

The phases deliberately place local rule approval before wider deployment. The existing working system can support design review and controlled demonstrations, but production credentials, user access, real records, and collection procedures require separate preparation. The team should maintain a change log, test affected functions after revisions, and agree on ongoing support before expanding the pilot.

# 15 CONCLUSION

ePACedula addresses fragmented handling of Community Tax Certificate requests by connecting residents, issuing offices, administrators, and verification users through shared records and explicit responsibilities. Its proposal joins application processing, payment confirmation, issuance, treasury reconciliation, communication, and reporting within one municipal service workflow.

The working system demonstrates the feasibility of this focused integration, including controlled access, stored status history, payment distribution visibility, and monthly barangay analytics. The organizational value remains dependent on approved local rules, privacy governance, training, reliable operations, and measurable pilot results. With these conditions addressed, ePACedula can provide a practical foundation for more traceable and coordinated cedula services in Aborlan.

# 16 REFERENCES

ePACedula project source code. (2026). ePACedula application and validation records [Unpublished computer software]. Local project source. Local source snapshot reviewed October 17, 2026.

Pallets. (n.d.). Application factories. Flask documentation. https://flask.palletsprojects.com/en/stable/patterns/appfactories/

Republic Act No. 7160. (1991). Local Government Code of 1991. Supreme Court E-Library. https://elibrary.judiciary.gov.ph/thebookshelf/showdocs/2/53542

Republic Act No. 10173. (2012). Data Privacy Act of 2012. National Privacy Commission. https://privacy.gov.ph/data-privacy-act-/

# 17 PROJECT DOCUMENTATION AND PROOF OF ACTIVITIES

The records below identify the evidence required for the proposal-development process. System screenshots and local validation records document software behavior. They do not establish who participated in brainstorming, interviews, consultations, or presentations. Activity dates, participant details, and participation images must correspond to events actually performed.

## Activity 1 Organization and problem analysis

Description: Analyze how applicant information, issuing-office decisions, payments, and certificate verification need to connect in the Aborlan service scenario. Record any consultation findings only when supported by the actual consultation record.

Proof of activity: [Insert authentic analysis or information-gathering photo and its date.]

Figure 3. [Insert a descriptive caption identifying the actual analysis activity.]

Activity participants: [Confirm the participants in this activity, including Devine Grace Mahinay if applicable.]

Output or result: A documented problem statement, scope, role inventory, and information requirements. Supporting artifact: the completed proposal sections on organizational problems and integration.

## Activity 2 System and process design

Description: Develop the connected application and treasury process and identify the shared records and access boundaries. Figures 1 and 2 present the resulting system design.

Proof of activity: [Insert authentic design-session photo or collaboration screenshot and its date.]

Figure 4. [Insert a caption describing the actual design activity and resulting diagram.]

Activity participants: [Confirm the participants in this design activity.]

Output or result: Workflow and architecture diagrams linked to application, payment, allocation, acknowledgment, certificate, and audit records.

## Activity 3 Proposal preparation and consultation

Description: Consolidate the narrative proposal, KPI definitions, implementation plan, and references. Record instructor feedback and revisions when an actual consultation has occurred.

Proof of activity: [Insert an authentic writing, consultation, or collaboration screenshot and its date.]

Figure 5. [Insert a caption identifying the actual proposal-development or consultation activity.]

Activity participants: [Confirm the participants.]

Output or result: Completed proposal and a record of any verified feedback. Consultation date and specific feedback: [Complete from the actual record.]

## Activity 4 Presentation preparation and delivery

Description: Prepare to explain the organizational problem, connected workflow, expected benefits, limits, and the CC104 implementation. An actual rehearsal or presentation should be documented separately from software screenshots.

Proof of activity: [Insert an authentic rehearsal or presentation photo and its date.]

Figure 6. [Insert a caption identifying the actual presentation activity.]

Activity participants: [Confirm the actual presenters and participants.]

Output or result: [Record the actual rehearsal decisions, presentation outcome, and feedback.]

The design artifacts and completed papers support the technical outputs. Authentic participation images, activity dates, consultation notes and presentation records should be attached to the corresponding activity entries before academic submission.
