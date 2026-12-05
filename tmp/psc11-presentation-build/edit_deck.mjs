import fs from "node:fs/promises";
import path from "node:path";
import { createHash } from "node:crypto";
import { pathToFileURL } from "node:url";
import { FileBlob, PresentationFile } from "@oai/artifact-tool";

const workspaceDir = process.cwd();
const skillDir = "C:/Users/Darrell Cabañal/.codex/plugins/cache/openai-primary-runtime/presentations/26.1007.11041/skills/presentations";
const runtimePython = "C:/Users/Darrell Cabañal/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe";
const sourcePath = path.join(workspaceDir, "tmp/psc11-presentation-build/ePACedula_PresentationDeck_PSC11_draft.pptx");
const draftPath = path.join(workspaceDir, "tmp/psc11-presentation-build/ePACedula_PresentationDeck_PSCXI_Aborlan_draft.pptx");
const finalPath = path.join(workspaceDir, "deliverables/ePACedula_PresentationDeck_PSCXI_Aborlan.pptx");
const stagingDir = path.join(workspaceDir, "tmp/psc11-presentation-build/.codex-finalizer");
const previewDir = path.join(workspaceDir, "tmp/psc11-presentation-build/after-finalization");

await fs.mkdir(stagingDir, { recursive: true });
await fs.mkdir(path.dirname(finalPath), { recursive: true });

const presentation = await PresentationFile.importPptx(await FileBlob.load(sourcePath));
const before = await presentation.inspect({
  kind: "slide,textbox,shape,image,table,chart,notes,layout",
  maxChars: 20000,
});
const records = before.ndjson.split("\n").filter(Boolean).map((line) => JSON.parse(line));
const cover = records.find((record) => record.kind === "slide" && record.slideIndex === 0);
const place = records.find((record) => record.kind === "textbox" && record.name === "cover-place");
if (!cover || !place) throw new Error("Could not identify the source cover slide and location line.");

const coverSlide = presentation.resolve(cover.id);
const placeShape = presentation.resolve(place.id);
placeShape.text.replace("A shared municipal service record for Aborlan, Palawan", "Electronic Aborlan Community Tax Certificate Management and Verification System");
placeShape.text.style = { fontSize: 18, typeface: "Arial", color: "#D8E3E2", alignment: "left" };

const location = coverSlide.shapes.add({
  geometry: "textbox",
  name: "cover-location",
  position: { left: 104, top: 558, width: 900, height: 32 },
  fill: "none",
  line: { style: "solid", fill: "none", width: 0 },
});
location.text = "A shared municipal service record for Aborlan, Palawan";
location.text.style = { fontSize: 18, typeface: "Arial", color: "#D8E3E2", alignment: "left" };

const candidatePath = path.join(stagingDir, "candidate.pptx");
await (await PresentationFile.exportPptx(presentation)).save(candidatePath);

const hash = createHash("sha256").update(await fs.readFile(sourcePath)).digest("hex");
const { finalizePresentation } = await import(pathToFileURL(
  path.join(skillDir, "container_tools/artifact_tool_utils.mjs"),
).href);
const result = await finalizePresentation({
  explicitTotalSlideCount: presentation.slides.items.length,
  requiredNativeTableOwnerSlides: [],
  requiredNativeChartOwnerSlides: [],
  workspaceDir,
  candidatePath,
  finalPath,
  pythonExecutable: runtimePython,
  integrityValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_package_integrity.py"),
  layoutValidatorPath: path.join(skillDir, "container_tools/inspect_presentation_layout_geometry.py"),
  layoutArgs: ["--expected-slide-size-emu", "12192000,6858000", "--validate-bullet-geometry", "--validate-heading-fit"],
  fontPolicy: { basis: "reference", families: ["Arial"], referencePath: sourcePath, referenceSha256: hash },
  verifyArtifactToolImport: true,
  receiptPath: path.join(stagingDir, `${path.basename(finalPath)}.validation.json`),
});
console.log("FINALIZER", JSON.stringify(result));

const finalPresentation = await PresentationFile.importPptx(await FileBlob.load(finalPath));
const after = await finalPresentation.inspect({
  kind: "slide,textbox,shape,image,table,chart,notes,layout",
  maxChars: 20000,
});
console.log("FINAL INSPECTION", after.ndjson);
await fs.mkdir(previewDir, { recursive: true });
for (const [index, slide] of finalPresentation.slides.items.entries()) {
  const stem = `slide-${String(index + 1).padStart(2, "0")}`;
  const png = await finalPresentation.export({ slide, format: "png", scale: 1 });
  await fs.writeFile(path.join(previewDir, `${stem}.png`), new Uint8Array(await png.arrayBuffer()));
}
const montage = await finalPresentation.export({ format: "webp", montage: true, scale: 1 });
await fs.writeFile(path.join(previewDir, "montage.webp"), new Uint8Array(await montage.arrayBuffer()));
