import type { ReviewProcessStage } from "./models";

export const reviewStages: {
  id: ReviewProcessStage;
  title: string;
  short: string;
  icon: string;
  tone: string;
  purpose: string;
  humanGate: string;
}[] = [
  {
    id: "searching",
    title: "1. Searching",
    short: "Search",
    icon: "⌕",
    tone: "ochre",
    purpose: "Build search concepts, database strategies, imports, deduplication, and audit notes.",
    humanGate: "A reviewer must approve the final search strategy before screening starts."
  },
  {
    id: "screening",
    title: "2. Screening",
    short: "Screen",
    icon: "▤",
    tone: "red",
    purpose: "Decide on titles and abstracts one by one, and settle conflicts between reviewers.",
    humanGate: "AI suggestions cannot finalize inclusion or exclusion. Human votes control decisions."
  },
  {
    id: "full_text_retrieval",
    title: "3. Full Text Retrieval",
    short: "Retrieve",
    icon: "◰",
    tone: "earth",
    purpose: "Track PDFs, missing documents, DOI lookups, upload status, and retrieval attempts.",
    humanGate: "A reviewer confirms the attached PDF is the correct article."
  },
  {
    id: "full_text_screening",
    title: "4. Full Text Screening",
    short: "Full Text",
    icon: "☑",
    tone: "gold",
    purpose: "Assess full texts against eligibility criteria and resolve full-text conflicts.",
    humanGate: "A person makes the final full-text inclusion decision."
  },
  {
    id: "data_extraction",
    title: "5. Data Extraction",
    short: "Extract",
    icon: "▦",
    tone: "green",
    purpose: "Capture study characteristics, outcomes, methods, excerpts, and reviewer checks.",
    humanGate: "Extracted values are reviewer-entered or reviewer-approved."
  },
  {
    id: "synthesis_qa",
    title: "6. Synthesis & QA",
    short: "QA",
    icon: "◇",
    tone: "amber",
    purpose: "Quality appraisal, bias checks, synthesis notes, and evidence tables.",
    humanGate: "Interpretation and certainty judgements remain human responsibilities."
  },
  {
    id: "report",
    title: "7. Report Writing",
    short: "Report",
    icon: "✎",
    tone: "clay",
    purpose: "Draft report sections, PRISMA summary, appendices, and exports.",
    humanGate: "The final report requires human approval before export."
  }
];
