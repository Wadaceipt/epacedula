# Aborlan capstone interface release — 9 October 2026

The running Flask application now follows the supplied navy and teal screen
references. Public landing, sign-in, registration, resident, barangay staff,
municipal treasury, administrator and verification views share the same cards,
icons, controls, navigation and responsive layout. Workspace content uses the
available page width. Public interface labels do not describe the system as a
prototype.

## Connected behavior

- Server-backed search with a short typing delay, immediate sorting and status
  selections, stable pagination, and matching CSV exports. No Filter or Apply
  button is required.
- Admin barangay bars, status donut and issuance trend update automatically.
  Year, month, office and chart-order selections update without navigation;
  clicking a barangay bar inspects that jurisdiction.
- Dashboards and lists poll protected server routes every 12 seconds while the
  tab is visible. Updates pause during dialogs and preserve search focus.
  Polling is account-limited so staff sharing an office IP do not block one
  another. This release uses polling rather than WebSockets.
- Staff can record office receipts, confirm them or request receipt correction,
  approve paid applications, issue PDF certificates and maintain private notes.
  Underpayments and duplicate receipt submissions are rejected on the server.
- Admin creation and editing of staff accounts, offices and settings use
  dialogs. Address additions and CSV imports also use dialogs.
- Public verification checks a complete printed serial automatically. It keeps
  resident address and contact details private. Certificate lists display and
  select expiration consistently with registry verification.

## Preserved boundaries

Barangay staff remain restricted to their assigned issuing office. Municipal
treasury and administrators retain centralized oversight. Existing records,
printed serial formats and sourced Aborlan location entries are preserved.
The directory has all 19 barangays; complete purok and street coverage still
requires verified barangay records, with manual resident entry and admin
maintenance available.

The existing assessment calculation is retained. LGU-approved tax rules,
hosting, production secrets and operational authorization remain separate from
this interface release. No production deployment or external payment settlement
was performed.

## Local verification

- 38 automated tests passed, covering role permissions, office scope, workflow,
  document generation, verification privacy, directory import, live queries,
  expiration, receipt validation and polling limits.
- 75 Chrome browser checks passed with CSRF enabled, covering all role sections
  at 1440px desktop and 390px mobile widths, live search/sorting, chart controls,
  dialogs, export, issuance, PDF download and automatic verification.
- Separate admin and barangay browser sessions verified that an issued
  certificate reaches the admin chart totals without manual refreshing.
- Additional browser checks passed for incomplete serial feedback and clearing
  verification results. No JavaScript runtime errors were observed.
- Tests used isolated fictional data. Existing workspace data remained at six
  users and three applications.

Screenshots and the browser check list are in
`deliverables/ePACedula_Capstone_Screens_20261009/`. The source ZIP includes
application files, dependencies, migrations, tests and setup documentation;
local databases, private uploads, environment secrets and virtual environments
are excluded. Follow the main README for setup on another machine.
