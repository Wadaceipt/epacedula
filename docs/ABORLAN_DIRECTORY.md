# Aborlan location directory

Barangays and their 10-digit codes come from the [PSA Aborlan PSGC page](https://psa.gov.ph/classification/psgc/barangays/1705301000), checked on 7 October 2026. The page lists 19 barangays. The application uses its spellings, including Apoaporawan, Apoc-apoc, and Apurawan. Local government and COMELEC documents sometimes use Apo-Aporawan, Apoc-Apoc, and Aporawan; these refer to the corresponding PSA entries.

The [public PSA PSGC API documentation](https://psa.gov.ph/classifications-api/psgc) exposes administrative levels through barangays. It does not expose a comprehensive street, purok, or sitio directory. The application therefore does not claim complete sublocation coverage.

The initial 18 sublocation entries come from two public records:

- [COMELEC 2025 Palawan voting-center list](https://www.comelec.gov.ph/php-tpls-attachments/2025NLE/2025NLE_FTSLOCAL/REG4B/PALAWAN.pdf), Aborlan entries on pages 1-3: named sitios in voting-center addresses.
- [Aborlan 2023 development-fund utilization report](https://aborlanpalawan.gov.ph/wp-content/uploads/2024/01/20-of-the-National-Tax-Allotment-Utilization2023-05-12.pdf): explicitly named puroks, roads, and streets. Ambiguous route endpoints were not turned into street names.

Each imported directory row retains its source reference. Administrators can add sourced names, disable entries, or import a UTF-8 CSV with `barangay,kind,name,source` columns. Valid kinds are `PUROK`, `SITIO`, and `STREET`. An invalid CSV row rolls back the entire import; repeated imports do not duplicate existing names. The admin page supplies an empty CSV template.

Residents can enter an unlisted name during registration or a profile update. This is stored only in their profile and is not automatically added to the shared directory. Blank purok or street fields are supported where an address does not use those subdivisions.

Applications are routed to the resident's barangay office or municipal treasury. Barangay officers are restricted by the application's issuing office, including downloads, payment records, summary statistics, report CSV/PDF exports, issuance, revocation, and reissuance. Administrators and municipal treasury officers retain centralized oversight.

Run database migrations before `flask --app run sync-aborlan`. The sync command creates 19 barangay offices without creating development users or transactions. Existing accounts, certificates, and history remain in the shared database.
