import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const workspaceDir = "C:\\Users\\Darrell Cabañal\\OneDrive\\Desktop\\Aziz 2027\\Programming\\Attendance Systems\\ePACedula";
const skillDir = "C:\\Users\\Darrell Cabañal\\.codex\\plugins\\cache\\openai-primary-runtime\\presentations\\26.1007.11041\\skills\\presentations";
const buildDir = path.join(workspaceDir, "tmp", "psc11-presentation-build");
const outputDir = path.join(workspaceDir, "deliverables");
const draftPath = path.join(buildDir, "ePACedula_PresentationDeck_PSC11_draft.pptx");
const finalPptx = path.join(outputDir, "ePACedula_PresentationDeck_PSC11_editable_v2.pptx");
const finalPdf = path.join(outputDir, "ePACedula_PresentationDeck_PSC11.pdf");
process.env.RUNTIME_NODE_MODULES = "C:\\Users\\Darrell Cabañal\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\node\\node_modules";
process.env.RUNTIME_NODE = "C:\\Users\\Darrell Cabañal\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\node\\bin\\node.exe";
process.env.RUNTIME_PYTHON = "C:\\Users\\Darrell Cabañal\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe";
process.env.RUNTIME_BIN_DIR = "C:\\Users\\Darrell Cabañal\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\bin\\override";
const width = 1280;
const height = 720;
const FONT = "Arial";
const C = {
  navy: "#112B43",
  navy2: "#234B63",
  ink: "#192F3E",
  muted: "#536A76",
  teal: "#24766D",
  tealPale: "#E6F0ED",
  gold: "#D0A665",
  paper: "#F7F8F5",
  white: "#FFFFFF",
  rule: "#D5DEDA",
  red: "#9C514A",
};

async function writeBlob(filePath, blob) {
  await fs.writeFile(filePath, new Uint8Array(await blob.arrayBuffer()));
}

function addText(slide, name, text, left, top, boxWidth, boxHeight, style = {}) {
  const shape = slide.shapes.add({
    geometry: "textbox",
    name,
    position: { left, top, width: boxWidth, height: boxHeight },
    fill: "none",
    line: { style: "solid", fill: "none", width: 0 },
  });
  shape.text = text;
  shape.text.insets = 0;
  shape.text.style = {
    typeface: FONT,
    fontSize: style.size ?? 24,
    bold: style.bold ?? false,
    color: style.color ?? C.ink,
  };
  return shape;
}

function addRect(slide, name, left, top, rectWidth, rectHeight, fill) {
  return slide.shapes.add({
    geometry: "rect",
    name,
    position: { left, top, width: rectWidth, height: rectHeight },
    fill,
    line: { style: "solid", fill: "none", width: 0 },
  });
}

function addRule(slide, left, top, ruleWidth, color = C.rule, thickness = 2) {
  addRect(slide, "editorial-rule", left, top, ruleWidth, thickness, color);
}

function addFooter(slide, number) {
  addRule(slide, 64, 668, 1152, C.rule, 1);
  addText(slide, "footer-brand", "ePACedula", 64, 681, 220, 20, {
    size: 14,
    bold: true,
    color: C.muted,
  });
  addText(slide, "footer-page", String(number).padStart(2, "0"), 1170, 680, 44, 22, {
    size: 14,
    bold: true,
    color: C.muted,
  });
}

function addTitle(slide, text, options = {}) {
  addText(slide, "slide-title", text, 64, options.top ?? 66, 1135, options.height ?? 84, {
    size: options.size ?? 45,
    bold: true,
    color: options.color ?? C.navy,
  });
}

function addLabel(slide, text, left, top, boxWidth = 400, color = C.teal) {
  addText(slide, "section-label", text.toUpperCase(), left, top, boxWidth, 24, {
    size: 16,
    bold: true,
    color,
  });
}

const presentation = Presentation.create({ slideSize: { width, height } });

// 1. Cover
{
  const slide = presentation.slides.add();
  slide.background.fill = C.navy;
  addRect(slide, "cover-accent", 70, 74, 8, 92, C.gold);
  addText(slide, "cover-program", "PSC XI  /  INITIAL PITCH", 104, 78, 620, 30, {
    size: 17,
    bold: true,
    color: "#DDE9E8",
  });
  addText(slide, "cover-title", "ePACedula", 100, 207, 1060, 100, {
    size: 78,
    bold: true,
    color: C.white,
  });
  addText(slide, "cover-subtitle", "Digital CTC requests\nwith barangay issuance", 104, 322, 900, 118, {
    size: 35,
    bold: false,
    color: "#F0F4F2",
  });
  addRule(slide, 104, 486, 285, C.gold, 4);
  addText(slide, "cover-place", "A shared municipal service record for Aborlan, Palawan", 104, 514, 900, 40, {
    size: 23,
    color: "#D8E3E2",
  });
  addText(slide, "cover-date", "8 OCTOBER 2026", 104, 638, 320, 24, {
    size: 15,
    bold: true,
    color: "#B9CAC9",
  });
  slide.speakerNotes.text = [
    "0:00 to 0:15. ePACedula is a proposed digital service for Aborlan's Community Tax Certificate workflow. Barangay offices handle local issuance while the municipality retains a shared view.",
    "The deck describes a software build and a proposed pilot. It does not claim official LGU authorization.",
  ];
  slide.speakerNotes.setVisible(true);
}

// 2. Problem
{
  const slide = presentation.slides.add();
  slide.background.fill = C.paper;
  addLabel(slide, "Problem", 64, 48);
  addTitle(slide, "Local issuance needs shared visibility", { top: 86, height: 96, size: 48 });
  addText(slide, "problem-intro", "Aborlan's service spans 19 barangays. Residents need a clear route to the right issuing office. Municipal staff need one view of request and issuance activity.", 64, 214, 1110, 100, {
    size: 28,
    color: C.ink,
  });
  addRule(slide, 64, 354, 1152, C.rule, 2);
  addText(slide, "problem-local-heading", "At the barangay", 64, 390, 420, 38, {
    size: 27,
    bold: true,
    color: C.navy,
  });
  addText(slide, "problem-local-copy", "Review requests and issue certificates for local residents.", 64, 438, 450, 82, {
    size: 22,
    color: C.muted,
  });
  addRect(slide, "problem-divider", 611, 389, 2, 136, C.rule);
  addText(slide, "problem-municipal-heading", "At the municipality", 668, 390, 500, 38, {
    size: 27,
    bold: true,
    color: C.navy,
  });
  addText(slide, "problem-municipal-copy", "Monitor activity across offices and maintain a central record.", 668, 438, 500, 82, {
    size: 22,
    color: C.muted,
  });
  addText(slide, "problem-hypothesis", "Pilot hypothesis: shared status can reduce avoidable follow-up and manual reconciliation.", 64, 571, 1100, 48, {
    size: 22,
    bold: true,
    color: C.teal,
  });
  addFooter(slide, 2);
  slide.speakerNotes.text = [
    "0:15 to 0:40. Aborlan has a barangay-level issuing model and municipality-wide oversight. The software addresses the need to route requests to the correct office and give administrators a shared view.",
    "Reduced follow-up and reconciliation are hypotheses to test with residents and staff. No time-savings result has been measured.",
    "Source: project requirements and current implementation notes in README.md. Official barangay count source: https://psa.gov.ph/classification/psgc/barangays/1705301000",
  ];
  slide.speakerNotes.setVisible(true);
}

// 3. Solution and features
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  addLabel(slide, "Solution and features", 64, 48);
  addTitle(slide, "One request, one shared service record", { top: 86, height: 80, size: 46 });
  addText(slide, "solution-registry", "Barangay teams keep office-specific access. Municipal administrators see activity across Aborlan.", 64, 176, 1120, 58, {
    size: 23,
    color: C.muted,
  });
  const stages = [
    {
      number: "01",
      title: "Resident",
      copy: "Register, choose an issuing office, submit a request and documents.",
    },
    {
      number: "02",
      title: "Office review",
      copy: "Check the application, update status and confirm recorded payment.",
    },
    {
      number: "03",
      title: "Issuance",
      copy: "Create a CTC PDF with a unique serial tied to the central registry.",
    },
    {
      number: "04",
      title: "Oversight",
      copy: "Track office activity and verify a printed serial number.",
    },
  ];
  const xPositions = [70, 365, 660, 955];
  for (let i = 0; i < stages.length; i += 1) {
    const x = xPositions[i];
    addText(slide, "workflow-number-" + stages[i].number, stages[i].number, x, 286, 130, 58, {
      size: 38,
      bold: true,
      color: C.teal,
    });
    addText(slide, "workflow-title-" + stages[i].number, stages[i].title, x, 354, 230, 38, {
      size: 26,
      bold: true,
      color: C.navy,
    });
    addText(slide, "workflow-copy-" + stages[i].number, stages[i].copy, x, 419, 235, 120, {
      size: 21,
      color: C.muted,
    });
    addRule(slide, x, 398, 225, i === 0 ? C.teal : C.rule, 2);
  }
  addText(slide, "solution-limit", "Payment details are recorded for officer confirmation. No payment gateway is connected.", 64, 575, 1130, 40, {
    size: 18,
    color: C.red,
  });
  addFooter(slide, 3);
  slide.speakerNotes.text = [
    "0:40 to 1:05. A resident submits a request and documents, then the selected office reviews the request. The officer records and confirms payment, approves the request and issues a PDF with a unique serial. The municipal view aggregates activity, and a public page checks serial status.",
    "The current flow records payment details for officer confirmation. It does not connect to a payment gateway. Public verification uses the printed serial, not a QR code.",
    "Source: README.md, docs/SECURITY.md and app/services/document_service.py.",
  ];
  slide.speakerNotes.setVisible(true);
}

// 4. Target market
{
  const slide = presentation.slides.add();
  slide.background.fill = C.paper;
  addLabel(slide, "Target market", 64, 48);
  addTitle(slide, "A focused beachhead in Aborlan", { top: 86, height: 80, size: 48 });
  addText(slide, "market-population", "39,972", 64, 215, 505, 100, {
    size: 82,
    bold: true,
    color: C.navy,
  });
  addText(slide, "market-population-caption", "residents across 19 barangays", 68, 319, 520, 42, {
    size: 24,
    bold: true,
    color: C.teal,
  });
  addText(slide, "market-population-source", "PSA 2024 Census of Population", 68, 367, 500, 30, {
    size: 17,
    color: C.muted,
  });
  addRect(slide, "market-divider", 632, 208, 2, 350, C.rule);
  addText(slide, "market-buyer-label", "PAYING CUSTOMER", 680, 218, 450, 25, {
    size: 16,
    bold: true,
    color: C.teal,
  });
  addText(slide, "market-buyer", "Municipal Government", 680, 254, 510, 44, {
    size: 29,
    bold: true,
    color: C.navy,
  });
  addText(slide, "market-users-label", "DAILY OPERATORS", 680, 333, 450, 25, {
    size: 16,
    bold: true,
    color: C.teal,
  });
  addText(slide, "market-users", "Barangay issuing staff\nMunicipal administrators", 680, 369, 500, 76, {
    size: 22,
    color: C.ink,
  });
  addText(slide, "market-residents-label", "PUBLIC USERS", 680, 465, 450, 25, {
    size: 16,
    bold: true,
    color: C.teal,
  });
  addText(slide, "market-residents", "Residents requesting a Community Tax Certificate.", 680, 500, 510, 60, {
    size: 22,
    color: C.ink,
  });
  addText(slide, "market-expansion", "Next market: nearby Palawan LGUs, after local pilot evidence.", 64, 583, 1100, 38, {
    size: 21,
    bold: true,
    color: C.navy2,
  });
  addFooter(slide, 4);
  slide.speakerNotes.text = [
    "1:05 to 1:25. Aborlan is the first service area. PSA reports a 2024 population of 39,972 and lists 19 barangays. The population is a service-area figure, not an estimate of annual Cedula applications or revenue.",
    "The proposed buyer is the municipality. Barangay issuing staff and municipal administrators operate the system. Residents are the public users. Expansion depends on successful local validation.",
    "Source: Philippine Statistics Authority, PSGC municipality page: https://psa.gov.ph/classification/psgc/barangays/1705301000",
  ];
  slide.speakerNotes.setVisible(true);
}

// 5. Business model
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  addLabel(slide, "Business model", 64, 48);
  addTitle(slide, "Proposed revenue from an LGU service contract", { top: 86, height: 92, size: 43 });
  const rows = [
    ["Annual municipal license", "Shared registry, role access and reporting for all offices."],
    ["Initial onboarding", "Office setup, location configuration and staff training."],
    ["Recurring support", "Hosting, backups, maintenance and security updates."],
  ];
  const ys = [226, 342, 458];
  for (let i = 0; i < rows.length; i += 1) {
    addText(slide, "business-model-" + i, rows[i][0], 64, ys[i], 440, 42, {
      size: 27,
      bold: true,
      color: C.navy,
    });
    addText(slide, "business-detail-" + i, rows[i][1], 505, ys[i] + 2, 655, 64, {
      size: 22,
      color: C.muted,
    });
    if (i < rows.length - 1) addRule(slide, 64, ys[i] + 82, 1110, C.rule, 1);
  }
  addText(slide, "business-validation", "Pricing, procurement route and willingness to pay remain unvalidated.", 64, 582, 1110, 38, {
    size: 21,
    bold: true,
    color: C.teal,
  });
  addFooter(slide, 5);
  slide.speakerNotes.text = [
    "1:25 to 1:45. The proposed model is a municipal software service contract. A yearly license supports recurring service, one-time onboarding covers local setup, and recurring support covers hosting and maintenance.",
    "No price, procurement route or willingness-to-pay evidence has been established. These are pilot discovery questions.",
  ];
  slide.speakerNotes.setVisible(true);
}

// 6. SDG priority
{
  const slide = presentation.slides.add();
  slide.background.fill = C.navy;
  addLabel(slide, "Sustainable development priority", 64, 50, 600, C.gold);
  addText(slide, "sdg-number", "SDG 16", 64, 124, 390, 70, {
    size: 58,
    bold: true,
    color: C.white,
  });
  addText(slide, "sdg-target", "Target 16.6", 64, 205, 410, 42, {
    size: 28,
    bold: true,
    color: C.gold,
  });
  addText(slide, "sdg-target-copy", "Develop effective, accountable and transparent institutions at all levels.", 64, 273, 810, 116, {
    size: 37,
    bold: true,
    color: C.white,
  });
  addRule(slide, 64, 427, 270, C.gold, 4);
  addText(slide, "sdg-mechanisms", "ePACedula supports this priority through office-level permissions, a central audit trail and public serial verification.", 64, 462, 1085, 86, {
    size: 24,
    color: "#DDE9E8",
  });
  addText(slide, "sdg-disclosure", "Governance alignment is a design goal. Service impact must be measured in a pilot.", 64, 582, 1080, 40, {
    size: 19,
    color: "#B9CAC9",
  });
  addText(slide, "footer-brand", "ePACedula", 64, 681, 220, 20, {
    size: 14,
    bold: true,
    color: "#B9CAC9",
  });
  addText(slide, "footer-page", "06", 1170, 680, 44, 22, {
    size: 14,
    bold: true,
    color: "#B9CAC9",
  });
  slide.speakerNotes.text = [
    "1:45 to 2:00. The strongest SDG fit is Goal 16, target 16.6, which calls for effective, accountable and transparent institutions. The system includes office-level roles, audit records and serial checks.",
    "This is an alignment claim about design intent. It does not establish a measured SDG outcome.",
    "Source: United Nations Sustainable Development Goals, Goal 16: https://sdgs.un.org/goals/goal16",
  ];
  slide.speakerNotes.setVisible(true);
}

// 7. Progress and traction
{
  const slide = presentation.slides.add();
  slide.background.fill = C.paper;
  addLabel(slide, "Progress and traction", 64, 48);
  addTitle(slide, "Core software is built. Market evidence comes next.", { top: 86, height: 96, size: 42 });
  addText(slide, "progress-large-number", "30", 64, 222, 210, 105, {
    size: 91,
    bold: true,
    color: C.teal,
  });
  addText(slide, "progress-large-caption", "automated tests passed", 70, 332, 420, 37, {
    size: 22,
    bold: true,
    color: C.navy,
  });
  addText(slide, "progress-date", "Recorded 7 October 2026", 70, 375, 420, 28, {
    size: 17,
    color: C.muted,
  });
  addRect(slide, "progress-divider", 527, 220, 2, 332, C.rule);
  addText(slide, "progress-built-label", "IMPLEMENTED", 580, 222, 390, 25, {
    size: 16,
    bold: true,
    color: C.teal,
  });
  addText(slide, "progress-built-copy", "Resident requests and uploads\nBarangay office review and issuance\nMunicipal analytics and audit logs\nPublic serial verification", 580, 262, 590, 143, {
    size: 21,
    color: C.ink,
  });
  addText(slide, "progress-next-label", "STILL TO VALIDATE", 580, 431, 420, 25, {
    size: 16,
    bold: true,
    color: C.red,
  });
  addText(slide, "progress-next-copy", "LGU pilot approval, resident uptake, turnaround time, staff workload and willingness to pay.", 580, 469, 585, 74, {
    size: 21,
    color: C.ink,
  });
  addText(slide, "progress-disclosure", "No paid deployment or measured service-time improvement is claimed.", 64, 584, 1100, 36, {
    size: 19,
    bold: true,
    color: C.navy2,
  });
  addFooter(slide, 7);
  slide.speakerNotes.text = [
    "2:00 to 2:25. The software build covers the resident request, office workflow, central reporting and serial verification. The project validation record reports 30 passing automated tests on October 7, 2026.",
    "That is development progress, not market traction. There is no approved pilot, paid deployment or measured improvement yet. The next step is an LGU-approved pilot that records request volume, completion time, rework and user feedback.",
    "Source: docs/VALIDATION.md, 2026-10-07 admin barangay analytics section; README.md production adoption gates.",
  ];
  slide.speakerNotes.setVisible(true);
}

// 8. Ask and use of funds
{
  const slide = presentation.slides.add();
  slide.background.fill = C.white;
  addLabel(slide, "Pilot ask", 64, 48);
  addTitle(slide, "Seeking ₱300,000 for pilot readiness", { top: 86, height: 80, size: 46 });
  addText(slide, "funding-purpose", "12-week validation plan\nAborlan LGU pilot partner\nMentorship on procurement and privacy", 64, 212, 425, 144, {
    size: 26,
    bold: true,
    color: C.navy,
  });
  addText(slide, "budget-label", "PROPOSED USE OF FUNDS", 560, 205, 580, 26, {
    size: 16,
    bold: true,
    color: C.teal,
  });
  const budgetRows = [
    ["Product hardening and security", "₱90,000"],
    ["Privacy, legal and treasury review", "₱60,000"],
    ["Staff onboarding and pilot support", "₱75,000"],
    ["Hosting, backups and monitoring", "₱45,000"],
    ["Field evaluation", "₱30,000"],
  ];
  const budgetY = [250, 316, 382, 448, 514];
  for (let i = 0; i < budgetRows.length; i += 1) {
    addText(slide, "budget-category-" + i, budgetRows[i][0], 560, budgetY[i], 440, 36, {
      size: 20,
      color: C.ink,
    });
    addText(slide, "budget-amount-" + i, budgetRows[i][1], 1018, budgetY[i], 175, 36, {
      size: 21,
      bold: true,
      color: C.navy,
    });
    if (i < budgetRows.length - 1) addRule(slide, 560, budgetY[i] + 45, 635, C.rule, 1);
  }
  addRule(slide, 560, 570, 635, C.teal, 2);
  addText(slide, "budget-total-label", "Total proposed ask", 560, 584, 440, 34, {
    size: 21,
    bold: true,
    color: C.navy,
  });
  addText(slide, "budget-total-amount", "₱300,000", 1018, 584, 175, 34, {
    size: 21,
    bold: true,
    color: C.navy,
  });
  addRule(slide, 64, 432, 398, C.gold, 4);
  addText(slide, "budget-note", "Planning estimate, not a vendor quote. Official issuance requires LGU authorization and legal, treasury, privacy and procurement review.", 64, 465, 415, 119, {
    size: 19,
    color: C.muted,
  });
  addFooter(slide, 8);
  slide.speakerNotes.text = [
    "2:25 to 3:00. The proposed ask is 300,000 pesos to prepare a 12-week Aborlan validation pilot. The budget covers product hardening, review by relevant authorities, onboarding, hosting and evaluation.",
    "These are planning allocations, not vendor quotes or an approved government budget. We are also seeking an LGU pilot partner and mentorship on procurement and privacy. Official use requires formal authorization and LGU review of legal, treasury, privacy, cybersecurity, accessibility and procurement requirements.",
    "Source: README.md production adoption gates. Funding amounts are planning assumptions prepared for this initial deck.",
  ];
  slide.speakerNotes.setVisible(true);
}

await fs.mkdir(buildDir, { recursive: true });
await fs.mkdir(outputDir, { recursive: true });

for (let index = 0; index < presentation.slides.items.length; index += 1) {
  const slide = presentation.slides.items[index];
  const image = await presentation.export({ slide, format: "png", scale: 1 });
  const filePath = path.join(buildDir, "slide-" + String(index + 1).padStart(2, "0") + ".png");
  await writeBlob(filePath, image);
}

const draft = await PresentationFile.exportPptx(presentation);
await draft.save(draftPath);

const { finalizePresentation } = await import(pathToFileURL(
  path.join(skillDir, "container_tools", "artifact_tool_utils.mjs"),
).href);
const stagingDir = path.join(buildDir, "finalizer");
await fs.mkdir(stagingDir, { recursive: true });
const expectedSlideSizeEmu = "12192000,6858000";
const result = await finalizePresentation({
  workspaceDir,
  candidatePath: draftPath,
  finalPath: finalPptx,
  pythonExecutable: "C:\\Users\\Darrell Cabañal\\.cache\\codex-runtimes\\codex-primary-runtime\\dependencies\\python\\python.exe",
  integrityValidatorPath: path.join(skillDir, "container_tools", "inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools", "inspect_presentation_layout_geometry.py"),
  layoutArgs: [
    "--expected-slide-size-emu",
    expectedSlideSizeEmu,
    "--validate-bullet-geometry",
    "--validate-heading-fit",
  ],
  explicitTotalSlideCount: 8,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  fontPolicy: { basis: "design", families: [FONT] },
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, "ePACedula_PresentationDeck_PSC11_editable_v2.validation.json"),
});

const inspection = await presentation.inspect({
  kind: "slide,textbox,shape,notes",
  maxChars: 24000,
});
await fs.writeFile(path.join(buildDir, "inspection.ndjson"), inspection.ndjson, "utf8");
console.log(JSON.stringify({
  slideCount: presentation.slides.items.length,
  pptxPath: finalPptx,
  pdfPath: finalPdf,
  result,
}, null, 2));
