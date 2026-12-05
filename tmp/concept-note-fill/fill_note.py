from __future__ import annotations

import hashlib
import zipfile
from pathlib import Path

from lxml import etree


SOURCE = Path(r"C:\Users\Darrell Cabañal\Downloads\TeamName_Concept-Note_PSCXI_Template.docx")
OUTPUT = Path(r"C:\Users\Darrell Cabañal\OneDrive\Desktop\Aziz 2027\Programming\Attendance Systems\ePACedula\deliverables\ePACedula_Concept-Note_PSCXI.docx")
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
TEXT_TAG = f"{{{NS['w']}}}t"

REPLACEMENTS = {
    2: (
        "CYBER FOX AB",
        "ePACedula Team",
    ),
    3: (
        "STARTUP NAME",
        "ePACedula",
    ),
    8: (
        "A brief overview of the startup idea,",
        "ePACedula is a proposed digital Community Tax Certificate (Cedula) service for Aborlan, Palawan. Residents submit a request, select their barangay, provide required documents, and follow the request status. Authorized barangay staff review the case, record and confirm payment, then issue a PDF certificate linked to a unique serial number. One municipal registry gives barangay offices and the Municipal Government of Aborlan a shared view of requests, issuance, and audit activity; a public page checks certificates by serial. As of 7 October 2026, the software has 30 passing automated tests. It has no approved LGU pilot, paid deployment, or measured service-time improvement yet.",
    ),
    11: (
        "Description of the issue or challenge",
        "Aborlan’s Community Tax Certificate service relies on barangay-level issuance, while the municipal government needs oversight across all offices. Coordinating resident intake, correct office routing, supporting documents, payment confirmation, and issuance records across 19 barangay jurisdictions can create avoidable follow-up and reconciliation work when information is fragmented. Residents need to know which office handles a request and whether anything remains outstanding; staff need reliable case status and records. ePACedula is designed to address this coordination challenge. Actual request volumes, service time, and rework have not been measured for this project and must be baselined with LGU partners.",
    ),
    14: (
        "Explanation of the product or service",
        "ePACedula provides a shared municipal registry with jurisdiction-scoped accounts. Residents choose a barangay and available address details, submit information and supporting documents, and track request status. Authorized barangay staff review cases, record and confirm payment, and issue a CTC PDF linked to a unique serial; municipal administrators oversee all offices through reports and audit logs. The public verifier checks a serial and returns limited validation information. The solution aligns with SDG 16, Target 16.6, by supporting accountable records and transparent service status; this is a design goal, not a measured impact. UN source: https://sdgs.un.org/goals/goal16.",
    ),
    17: (
        "Clear and measurable goals",
        "During a 12-week pilot approved by the LGU: configure all 19 barangay jurisdictions and train assigned staff, with activation phased by office readiness; capture 100% of pilot-submitted requests, status changes, and issued serials in the shared log; and publish monthly request and issuance counts by barangay. By week 12, compare median processing time, rework, completion, resident satisfaction, and staff workload against a pre-pilot baseline. Establish baseline values in weeks 1–2 and agree on success thresholds with the LGU before go-live.",
    ),
    20: (
        "Identification of the primary users",
        "The first institutional customer is the Municipal Government of Aborlan, with 19 barangay offices as operating units. Beneficiaries are residents applying for a Community Tax Certificate and barangay or municipal employees who review, issue, oversee, and verify records. PSA’s 2024 population count is 39,972; this represents service-area reach, not the number of eligible Cedula applicants or annual transactions. Pilot operations should include staff guidance for residents who need help using online intake.",
    ),
    23: (
        "The unique benefits and advantages",
        "The system preserves barangay-level issuance while giving the municipality a central view. One case record connects resident submission, office review, recorded payment, issuance, and public serial verification. Staff access is limited to assigned offices, while administrators can compare request and issuance counts by barangay and period; actions are recorded for audit. Residents gain clearer status visibility, and staff gain a shared queue instead of reconciling separate records. Faster coordination and lower workload are hypotheses to measure during the pilot, not established results.",
    ),
    26: (
        "Explanation of how the startup will create",
        "The proposed customer is the Municipal Government of Aborlan under a software-service contract covering the shared registry, office access, reports, and support. Revenue could combine one-time local setup and staff training with an annual license and recurring hosting, backup, maintenance, and security support. Pricing, procurement route, and willingness to pay remain unvalidated. ePACedula will not add a per-Cedula platform charge; any resident-facing charge remains under LGU policy and applicable rules. No contract or revenue is claimed to date.",
    ),
    29: (
        "Assessment of the target market",
        "The initial institutional market is one customer—the Municipal Government of Aborlan—and its 19 barangays. PSA reports 39,972 residents in the 2024 POPCEN and 19 Aborlan barangays in the PSGC listing as of 31 July 2025. These figures indicate service-area reach, not eligible applicants or annual demand; the true transaction market requires recent issuance records and eligibility data from the LGU. Existing office processes and named competitors have not been independently verified. Validate current channels, transaction volumes, staff needs, connectivity, alternatives, and willingness to pay before final pricing or expansion. Source: PSA PSGC, Municipality of Aborlan: https://psa.gov.ph/classification/psgc/barangays/1705301000.",
    ),
    32: (
        "Overview of how the startup will implement",
        "Operate one centrally managed service with separate accounts for each authorized barangay and municipal administrators. Before launch, the LGU must name a system owner, confirm issuance and payment procedures, validate address and document requirements, and complete legal, treasury, privacy, cybersecurity, accessibility, and procurement reviews. The proposed 12-week plan establishes baselines, configures the 19 jurisdictions, trains staff, activates offices in phases as approved, and reviews service metrics weekly. Each barangay handles only its jurisdiction; municipal administrators retain centralized oversight. Submit a final per-barangay evaluation and scale, revise, or stop recommendation at week 12. Official issuance requires formal LGU authorization.",
    ),
    35: (
        "Estimated funding needs",
        "Proposed planning request: ₱300,000 for 12-week pilot readiness; this is an estimate, not an approved budget or supplier quote. Allocation: ₱90,000 for product hardening and security; ₱60,000 for privacy, legal, and treasury review; ₱75,000 for staff onboarding and pilot support; ₱45,000 for hosting, backups, and monitoring; and ₱30,000 for field evaluation. Total: ₱300,000. Confirm costs and procurement with the LGU and vendors; any ongoing operating budget after the pilot must be costed separately.",
    ),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


if not SOURCE.is_file():
    raise FileNotFoundError(SOURCE)
if OUTPUT.exists():
    raise FileExistsError(f"Refusing to overwrite existing output: {OUTPUT}")

with zipfile.ZipFile(SOURCE, "r") as source_zip:
    document_xml = source_zip.read("word/document.xml")
    parser = etree.XMLParser(remove_blank_text=False, resolve_entities=False)
    root = etree.fromstring(document_xml, parser)
    body_paragraphs = root.xpath(".//w:body/w:p", namespaces=NS)
    if len(body_paragraphs) != 40:
        raise ValueError(f"Expected 40 body paragraphs, got {len(body_paragraphs)}")

    for index, (expected_prefix, replacement) in REPLACEMENTS.items():
        paragraph = body_paragraphs[index]
        text_nodes = paragraph.xpath(".//w:t", namespaces=NS)
        current = "".join(node.text or "" for node in text_nodes)
        if not current.startswith(expected_prefix):
            raise ValueError(
                f"Paragraph {index} changed unexpectedly: {current[:100]!r}"
            )
        if len(text_nodes) != 1:
            raise ValueError(f"Paragraph {index} has {len(text_nodes)} text runs")
        text_nodes[0].text = replacement
        if replacement[:1].isspace() or replacement[-1:].isspace():
            text_nodes[0].set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    patched_document = etree.tostring(
        root, xml_declaration=True, encoding="UTF-8", standalone=True
    )
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(OUTPUT, "w") as target_zip:
        for item in source_zip.infolist():
            data = patched_document if item.filename == "word/document.xml" else source_zip.read(item.filename)
            target_zip.writestr(item, data)

with zipfile.ZipFile(SOURCE, "r") as original, zipfile.ZipFile(OUTPUT, "r") as result:
    if original.namelist() != result.namelist():
        raise AssertionError("Package part inventory changed")
    changed = [
        name for name in original.namelist()
        if original.read(name) != result.read(name)
    ]
    if changed != ["word/document.xml"]:
        raise AssertionError(f"Unexpected changed package parts: {changed}")
    final_root = etree.fromstring(result.read("word/document.xml"), parser)
    final_paragraphs = final_root.xpath(".//w:body/w:p", namespaces=NS)
    for index, (_, replacement) in REPLACEMENTS.items():
        actual = "".join(
            node.text or ""
            for node in final_paragraphs[index].xpath(".//w:t", namespaces=NS)
        )
        if actual != replacement:
            raise AssertionError(f"Output paragraph {index} did not verify")

print(f"Created: {OUTPUT}")
print(f"SHA-256: {sha256(OUTPUT.read_bytes())}")
print(f"Only changed package part: word/document.xml")
print(f"Filled text slots: {len(REPLACEMENTS)}")
