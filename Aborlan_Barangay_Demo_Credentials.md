# Aborlan barangay demo issuing accounts

Created: October 19, 2026. These 19 accounts are available in this workspace's local SQLite database.

Sign in at `/auth/login` on the running ePACedula system. Each account has the OFFICER role and is restricted to its assigned barangay issuing office. Municipal administration continues to oversee all offices.

| Barangay | Email | Password | Office code |
| --- | --- | --- | --- |
| Apoaporawan | barangay.apoaporawan@demo.epacedula.ph | `Aborlan001Demo2026!` | ABO-BRG-001 |
| Apoc-apoc | barangay.apoc-apoc@demo.epacedula.ph | `Aborlan002Demo2026!` | ABO-BRG-002 |
| Apurawan | barangay.apurawan@demo.epacedula.ph | `Aborlan003Demo2026!` | ABO-BRG-003 |
| Barake | barangay.barake@demo.epacedula.ph | `Aborlan004Demo2026!` | ABO-BRG-004 |
| Cabigaan | barangay.cabigaan@demo.epacedula.ph | `Aborlan005Demo2026!` | ABO-BRG-005 |
| Culandanum | barangay.culandanum@demo.epacedula.ph | `Aborlan020Demo2026!` | ABO-BRG-020 |
| Gogognan | barangay.gogognan@demo.epacedula.ph | `Aborlan006Demo2026!` | ABO-BRG-006 |
| Iraan | barangay.iraan@demo.epacedula.ph | `Aborlan007Demo2026!` | ABO-BRG-007 |
| Isaub | barangay.isaub@demo.epacedula.ph | `Aborlan008Demo2026!` | ABO-BRG-008 |
| Jose Rizal | barangay.jose-rizal@demo.epacedula.ph | `Aborlan009Demo2026!` | ABO-BRG-009 |
| Mabini | barangay.mabini@demo.epacedula.ph | `Aborlan010Demo2026!` | ABO-BRG-010 |
| Magbabadil | barangay.magbabadil@demo.epacedula.ph | `Aborlan011Demo2026!` | ABO-BRG-011 |
| Plaridel | barangay.plaridel@demo.epacedula.ph | `Aborlan012Demo2026!` | ABO-BRG-012 |
| Poblacion | barangay.poblacion@demo.epacedula.ph | `Aborlan019Demo2026!` | ABO-BRG-019 |
| Ramon Magsaysay | barangay.ramon-magsaysay@demo.epacedula.ph | `Aborlan014Demo2026!` | ABO-BRG-014 |
| Sagpangan | barangay.sagpangan@demo.epacedula.ph | `Aborlan015Demo2026!` | ABO-BRG-015 |
| San Juan | barangay.san-juan@demo.epacedula.ph | `Aborlan016Demo2026!` | ABO-BRG-016 |
| Tagpait | barangay.tagpait@demo.epacedula.ph | `Aborlan017Demo2026!` | ABO-BRG-017 |
| Tigman | barangay.tigman@demo.epacedula.ph | `Aborlan018Demo2026!` | ABO-BRG-018 |

These are fictional demo staff accounts. The existing six accounts, their passwords, applications, payments, certificates, and other records were preserved.

## Re-create on another initialized demo database

Use the target database configuration and apply the system migrations first. Confirm that all 19 Aborlan offices are active, then run:

```powershell
.venv/Scripts/python.exe -m flask --app run seed-barangay-demo-users --output barangay-demo-credentials.csv
```

The command creates missing demo accounts and leaves existing accounts and passwords unchanged. An email with a different office or role stops the operation. Use a new CSV filename for every export; existing credential files are never overwritten. If an existing password has changed, the export leaves its password blank and says to use the current password.
