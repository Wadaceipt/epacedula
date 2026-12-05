# ePACedula — Interactive Presentation

Electronic Aborlan Community Tax Certificate Management and Verification System

## Open the system

1. Extract the entire ZIP. Keep `index.html` and the `assets` folder together.
2. Double-click `START.cmd` on Windows, or open `index.html` in a current Chrome or Edge browser.
3. Select **Sign in → Choose an account** to explore a role. No installation or internet connection is required.

Changes are saved in the current browser. Use **Municipal Administrator → Settings → Reset sample data** to restore the starting records. Different browsers or copies of the folder may have separate records.

## Included accounts

All included accounts use the fictional password **Aborlan2026!**.

| Role | Email | Scope |
| --- | --- | --- |
| Resident | resident@epacedula.example.test | Ana Santos, Apurawan; her own requests |
| Barangay Issuing Officer | staff@epacedula.example.test | Apurawan issuing office |
| Municipal Treasury Officer | treasury@epacedula.example.test | Shared municipal registry |
| Municipal Administrator | admin@epacedula.example.test | All offices, analytics and administration |
| Verification Desk | verifier@epacedula.example.test | Serial verification |

The account chooser also includes staff accounts for all 19 barangays. Registered residents and administrator-created accounts can sign in using the email shown on their record. Administrator-created accounts use the included password. Newly registered residents use the password they entered.

## Suggested connected walkthrough

1. Choose **Resident**. Open **Request eCedula**, select the Apurawan office, complete the fields, confirm the declaration and submit. Saving and editing a draft also works.
2. Select **Switch account → Barangay Issuing Officer**. Find the new reference in Applications, open it, and select **Start review → Send for payment**. Enter an illustrative assessment amount.
3. Switch to **Resident**. Open the same application and **Submit payment details** using a new receipt reference and the assessed amount.
4. Switch to the Apurawan officer. Open that request and select **Confirm payment → Approve application → Issue eCedula**. Each action updates the same record and timeline.
5. Switch to Resident, open **My eCedulas**, preview the certificate and download its sample PDF.
6. Copy the serial to **Verify a serial**, or sign out and use the public verification page. The result shows office, year, date and certificate status without the applicant's private details.
7. Choose Municipal Administrator. Explore the bar chart for all 19 barangays, status chart, monthly trend and office totals. Filter reports or select a barangay bar to open its requests. Export the filtered report to CSV.

For a three-minute presentation: show the landing page, walk through one resident request and its barangay processing, verify its serial, then show the municipal charts. Use an existing **Approved** request if you want to shorten the issuance step.

## Interactive sections

- **Public:** landing page, how it works, registration, login, privacy notice, help, serial verification.
- **Resident:** dashboard, requests and editable drafts, status timelines, payment details, sample certificate PDFs, profile and address choices.
- **Barangay officer:** assigned-office queue, review, correction/rejection, receipt recording and confirmation, approval, issuance, internal notes, revocation/reissue, reports and verification activity.
- **Municipal treasury:** shared queues, payments, certificates, reports and verification activity.
- **Administrator:** central analytics, office drill-down, all operational sections, account roles and residence location, issuing offices, address-directory editing/import, audit logs, service settings and reset.
- **Verification desk:** serial checks with valid, revoked and not-found results.

Tables support search, filters and pagination. Forms validate required values. Duplicate active certificates, pending payment submissions and receipt references are blocked. Revocation changes the public result; reissue creates a new serial while keeping the old one revoked.

## Location directory

The package contains the 19 Aborlan barangays and 18 sourced example sublocations copied from the project's maintained directory. It does **not** claim to contain every purok, sitio or street. Registration provides a manual option for unlisted locations. Administrators can maintain or import additional verified entries.

CSV columns: `barangay,kind,name,source`. Kinds: `Purok`, `Sitio`, `Street`. Download the template from Address directory. The whole import is validated before saving; duplicates are skipped. Use fictional entries when practising an import.

Directory references:

- PSA barangay directory: https://psa.gov.ph/classification/psgc/barangays/1705301000
- COMELEC polling-place reference: https://www.comelec.gov.ph/php-tpls-attachments/2025NLE/2025NLE_FTSLOCAL/REG4B/PALAWAN.pdf
- Aborlan LGU reference: https://aborlanpalawan.gov.ph/wp-content/uploads/2024/01/20-of-the-National-Tax-Allotment-Utilization2023-05-12.pdf

These reference links require internet; the presentation itself works offline.

## Presentation data and limits

This is a browser-based interactive prototype for presentations. All people, requests, payments, amounts and chart records included in it are fictional. Use fictional information while trying it. It does not send requests, collect money, contact government offices or upload documents. File selection retains only the filename. Sample assessments are illustrative, not statutory tax calculations.

Authentication, role switching and office scoping are simulated in browser JavaScript. Browser storage is editable by the person using the computer; this package is not a production security system or a shared database. Password hashing for newly registered accounts does not change that limitation. Clearing browser data removes saved changes.

Downloaded certificates are marked **SAMPLE — NOT VALID FOR OFFICIAL USE** and contain no government signature or seal. The certificate serial is verifiable only against this browser's presentation records. This package is independent of the existing Flask system.

## Files

- `index.html` — entry page
- `START.cmd` — Windows launcher
- `assets/styles.css` — responsive interface
- `assets/app.js` — navigation and connected workflows
- `assets/data.js` — sample accounts, records and directory references
- `assets/mark.svg` — application emblem

No CDN, build step, backend, external font or package installation is needed.
