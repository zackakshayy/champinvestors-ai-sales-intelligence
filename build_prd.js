/**
 * ChampInvestors LLP — AI Sales Intelligence Loop
 * PRD Generator  (docx v9.x)
 */

"use strict";
const fs   = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, AlignmentType, HeadingLevel, BorderStyle, WidthType,
  ShadingType, VerticalAlign, PageNumber, PageBreak,
  LevelFormat,
} = require("docx");

// ── colours ──────────────────────────────────────────────────────────
const C = {
  navy   : "1B3A6B",
  blue   : "2E86DE",
  lblue  : "D5E8F0",
  mblue  : "2563A4",
  silver : "F0F4F8",
  border : "CBD5E0",
  white  : "FFFFFF",
  black  : "000000",
  amber  : "B45309",
  green  : "166534",
};

// ── page geometry (US Letter) ─────────────────────────────────────────
const PW   = 12240;   // page width  DXA
const PH   = 15840;   // page height DXA
const MARG = 1260;    // 0.875 in margins
const CW   = PW - 2 * MARG;  // 9720 content width

// ── border helpers ────────────────────────────────────────────────────
const bdr = (color = C.border, sz = 4) => ({ style: BorderStyle.SINGLE, size: sz, color });
const noBdr = () => ({ style: BorderStyle.NONE, size: 0, color: C.white });
const allBdr = (color, sz) => ({ top: bdr(color, sz), bottom: bdr(color, sz), left: bdr(color, sz), right: bdr(color, sz) });

// ── spacing helpers ───────────────────────────────────────────────────
const sp  = (bef, aft, line = 276) => ({ spacing: { before: bef, after: aft, line } });
const pad = (t = 80, b = 80, l = 140, r = 140) => ({ top: t, bottom: b, left: l, right: r });

// ── text run helpers ──────────────────────────────────────────────────
const run = (text, opts = {}) => new TextRun({ text, font: "Calibri", ...opts });
const bold  = (text, sz = 22, color = C.black) => run(text, { bold: true, size: sz, color });
const muted = (text, sz = 18) => run(text, { size: sz, color: "64748B" });

// ── paragraph helpers ─────────────────────────────────────────────────
const para = (children, opts = {}) => new Paragraph({ children: Array.isArray(children) ? children : [children], ...opts });
const blank = (sz = 120) => new Paragraph({ children: [new TextRun({ text: "", size: sz })], spacing: { before: 0, after: 0 } });

// ── heading factory ───────────────────────────────────────────────────
function h1(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_1,
    outlineLevel: 0,
    children: [new TextRun({ text, bold: true, font: "Calibri", size: 28, color: C.navy })],
    spacing: { before: 360, after: 120, line: 276 },
    border: { bottom: bdr(C.blue, 8) },
  });
}
function h2(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_2,
    outlineLevel: 1,
    children: [new TextRun({ text, bold: true, font: "Calibri", size: 24, color: C.mblue })],
    spacing: { before: 240, after: 80, line: 276 },
  });
}
function h3(text) {
  return new Paragraph({
    heading: HeadingLevel.HEADING_3,
    outlineLevel: 2,
    children: [new TextRun({ text, bold: true, font: "Calibri", size: 22, color: C.blue })],
    spacing: { before: 160, after: 60, line: 276 },
  });
}
function body(text, opts = {}) {
  return new Paragraph({
    children: [new TextRun({ text, font: "Calibri", size: 20, color: C.black })],
    spacing: { before: 60, after: 60, line: 276 },
    ...opts,
  });
}

// ── bullet / numbered list ────────────────────────────────────────────
const NUMBERING = {
  config: [
    {
      reference: "bullets",
      levels: [{
        level: 0, format: LevelFormat.BULLET, text: "•",
        alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 640, hanging: 320 } } },
      }],
    },
    {
      reference: "subbullets",
      levels: [{
        level: 0, format: LevelFormat.BULLET, text: "◦",
        alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 1080, hanging: 360 } } },
      }],
    },
    {
      reference: "numbered",
      levels: [{
        level: 0, format: LevelFormat.DECIMAL, text: "%1.",
        alignment: AlignmentType.LEFT,
        style: { paragraph: { indent: { left: 720, hanging: 360 } } },
      }],
    },
  ],
};

const bullet = (text, opts = {}) => new Paragraph({
  numbering: { reference: "bullets", level: 0 },
  children: [new TextRun({ text, font: "Calibri", size: 20, color: C.black })],
  spacing: { before: 40, after: 40, line: 276 },
  ...opts,
});

const numbered = (text, opts = {}) => new Paragraph({
  numbering: { reference: "numbered", level: 0 },
  children: [new TextRun({ text, font: "Calibri", size: 20, color: C.black })],
  spacing: { before: 40, after: 40, line: 276 },
  ...opts,
});

// ── callout box ───────────────────────────────────────────────────────
function callout(label, text, bgColor = C.lblue, labelColor = C.navy) {
  return new Table({
    width: { size: CW, type: WidthType.DXA },
    columnWidths: [CW],
    borders: { top: bdr(C.blue, 12), bottom: bdr(C.blue, 4), left: bdr(C.blue, 12), right: bdr(C.blue, 4) },
    rows: [
      new TableRow({ children: [new TableCell({
        width: { size: CW, type: WidthType.DXA },
        margins: pad(120, 120, 180, 180),
        shading: { fill: bgColor, type: ShadingType.CLEAR },
        borders: { top: noBdr(), bottom: noBdr(), left: noBdr(), right: noBdr() },
        children: [
          new Paragraph({ children: [new TextRun({ text: label, bold: true, font: "Calibri", size: 20, color: labelColor })], spacing: { before: 0, after: 60 } }),
          new Paragraph({ children: [new TextRun({ text, font: "Calibri", size: 19, color: C.black })], spacing: { before: 0, after: 0, line: 276 } }),
        ],
      })] }),
    ],
  });
}

// ── standard table builder ────────────────────────────────────────────
function makeTable(headers, rows, colWidths) {
  const total = colWidths.reduce((a, b) => a + b, 0);
  const headerRow = new TableRow({
    tableHeader: true,
    children: headers.map((h, i) => new TableCell({
      width: { size: colWidths[i], type: WidthType.DXA },
      margins: pad(100, 100, 140, 140),
      shading: { fill: C.navy, type: ShadingType.CLEAR },
      borders: allBdr(C.blue, 4),
      children: [new Paragraph({
        children: [new TextRun({ text: h, bold: true, font: "Calibri", size: 19, color: C.white })],
        spacing: { before: 0, after: 0 },
      })],
    })),
  });

  const dataRows = rows.map((row, ri) => new TableRow({
    children: row.map((cell, ci) => new TableCell({
      width: { size: colWidths[ci], type: WidthType.DXA },
      margins: pad(80, 80, 140, 140),
      shading: { fill: ri % 2 === 0 ? C.silver : C.white, type: ShadingType.CLEAR },
      borders: allBdr(C.border, 2),
      children: [new Paragraph({
        children: [new TextRun({ text: cell, font: "Calibri", size: 19, color: C.black })],
        spacing: { before: 0, after: 0, line: 276 },
      })],
    })),
  }));

  return new Table({
    width: { size: total, type: WidthType.DXA },
    columnWidths: colWidths,
    rows: [headerRow, ...dataRows],
  });
}

// ── FR requirement row ────────────────────────────────────────────────
function frTable(rows) {
  return makeTable(["ID", "Requirement"], rows, [1200, 8520]);
}

// ── section divider page break ────────────────────────────────────────
const pgBreak = () => new Paragraph({ children: [new PageBreak()] });

// ══════════════════════════════════════════════════════════════════════
//  COVER PAGE
// ══════════════════════════════════════════════════════════════════════
function coverPage() {
  return [
    blank(600),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "CHAMPIN VESTORS LLP", bold: true, font: "Calibri", size: 28, color: C.mblue, allCaps: true })],
      spacing: { before: 0, after: 80 },
    }),

    // top rule
    new Paragraph({
      alignment: AlignmentType.CENTER,
      border: { bottom: { style: BorderStyle.SINGLE, size: 16, color: C.blue } },
      children: [],
      spacing: { before: 0, after: 0 },
    }),
    blank(120),

    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "AI-Powered Sales Intelligence Loop", bold: true, font: "Calibri", size: 52, color: C.navy })],
      spacing: { before: 240, after: 120 },
    }),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      children: [new TextRun({ text: "Maximising US Market Share Through Continuous Iteration", font: "Calibri", size: 26, color: "4A6FA5", italics: true })],
      spacing: { before: 0, after: 480 },
    }),

    // badge table
    new Table({
      alignment: AlignmentType.CENTER,
      width: { size: 5400, type: WidthType.DXA },
      columnWidths: [5400],
      rows: [new TableRow({ children: [new TableCell({
        width: { size: 5400, type: WidthType.DXA },
        shading: { fill: C.navy, type: ShadingType.CLEAR },
        margins: pad(200, 200, 360, 360),
        borders: allBdr(C.navy, 0),
        children: [
          new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "PRODUCT REQUIREMENTS DOCUMENT", bold: true, font: "Calibri", size: 22, color: C.white, allCaps: true })], spacing: { before: 0, after: 80 } }),
          new Paragraph({ alignment: AlignmentType.CENTER, children: [new TextRun({ text: "Version 1.0  |  Classification: Internal — Confidential", font: "Calibri", size: 18, color: C.lblue })], spacing: { before: 0, after: 0 } }),
        ],
      })] })],
    }),

    blank(480),

    // meta table
    new Table({
      alignment: AlignmentType.CENTER,
      width: { size: 5400, type: WidthType.DXA },
      columnWidths: [2200, 3200],
      rows: [
        metaRow("Document Title", "ChampInvestors AI Sales Intelligence Loop PRD"),
        metaRow("Version", "1.0"),
        metaRow("Date", "June 2026"),
        metaRow("Status", "Draft — For Review"),
        metaRow("Prepared By", "Product & Data Science Team"),
        metaRow("Classification", "Internal — Confidential"),
      ],
    }),

    blank(480),
    new Paragraph({
      alignment: AlignmentType.CENTER,
      border: { top: { style: BorderStyle.SINGLE, size: 8, color: C.blue } },
      children: [new TextRun({ text: "© 2026 ChampInvestors LLP. All rights reserved.", font: "Calibri", size: 16, color: "94A3B8" })],
      spacing: { before: 120, after: 0 },
    }),
    pgBreak(),
  ];
}

function metaRow(label, value) {
  return new TableRow({ children: [
    new TableCell({
      width: { size: 2200, type: WidthType.DXA },
      margins: pad(80, 80, 120, 120),
      shading: { fill: C.silver, type: ShadingType.CLEAR },
      borders: allBdr(C.border, 2),
      children: [new Paragraph({ children: [new TextRun({ text: label, bold: true, font: "Calibri", size: 18, color: C.navy })] })],
    }),
    new TableCell({
      width: { size: 3200, type: WidthType.DXA },
      margins: pad(80, 80, 120, 120),
      borders: allBdr(C.border, 2),
      children: [new Paragraph({ children: [new TextRun({ text: value, font: "Calibri", size: 18, color: C.black })] })],
    }),
  ]});
}

// ══════════════════════════════════════════════════════════════════════
//  MANUAL TABLE OF CONTENTS
// ══════════════════════════════════════════════════════════════════════
function buildTOC() {
  const entries = [
    [1, "Team & Contributions",                                     3 ],
    [0, "PART A — Product & Technical Specification",               4 ],
    [1, "1.   Executive Summary",                                    4 ],
    [1, "2.   Problem Statement",                                    5 ],
    [1, "3.   Goals and Success Metrics",                            6 ],
    [1, "4.   Solution Overview",                                    7 ],
    [1, "5.   Detailed Functional Requirements",                     9 ],
    [1, "6.   Non-Functional Requirements",                         12 ],
    [1, "7.   System Architecture",                                 14 ],
    [1, "8.   User Stories",                                        16 ],
    [1, "9.   Risks and Mitigations",                               18 ],
    [1, "10.  Dependencies and Integrations",                       19 ],
    [1, "11.  Open Questions and Decisions",                        20 ],
    [1, "12.  Product Roadmap",                                     21 ],
    [0, "PART B — Product Strategy, GTM & Responsible AI",          22 ],
    [1, "13.  Business Model & Value Proposition",                  23 ],
    [1, "14.  User Personas",                                       24 ],
    [1, "15.  Agentic AI Architecture",                             25 ],
    [1, "16.  Feature Prioritisation",                              27 ],
    [1, "17.  Lean Model Canvas",                                   28 ],
    [1, "18.  Go-To-Market & STP",                                  29 ],
    [1, "19.  User Flow & Customer Journey",                        30 ],
    [1, "20.  Growth, Retention & Customer Service",                31 ],
    [1, "21.  Responsible & Ethical AI",                            32 ],
    [1, "22.  Wireframes & Prototype",                              33 ],
    [1, "23.  Appendix",                                            34 ],
  ];

  return entries.map(([lvl, title, pg]) => {
    const isPart = lvl === 0;          // PART A / PART B divider
    const isH1   = lvl === 1;
    const sz     = isPart ? 20 : (isH1 ? 22 : 20);
    const color  = isPart ? C.blue : (isH1 ? C.navy : C.mblue);
    const pgColor = "94A3B8";
    const cellBottom = (isH1 || isPart) ? bdr(isPart ? C.blue : "E2E8F0", isPart ? 6 : 2) : { style: BorderStyle.NONE };
    const topMargin  = isPart ? 200 : (isH1 ? 80 : 40);
    return new Table({
      width: { size: CW, type: WidthType.DXA },
      columnWidths: [CW - 600, 600],
      borders: {
        top: { style: BorderStyle.NONE }, bottom: { style: BorderStyle.NONE },
        left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE },
        insideH: { style: BorderStyle.NONE }, insideV: { style: BorderStyle.NONE },
      },
      rows: [new TableRow({ children: [
        new TableCell({
          width: { size: CW - 600, type: WidthType.DXA },
          borders: { top: { style: BorderStyle.NONE }, bottom: cellBottom,
            left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
          margins: { top: topMargin, bottom: isH1 || isPart ? 80 : 40, left: 0, right: 0 },
          children: [new Paragraph({
            children: [new TextRun({ text: title, font: "Calibri", size: sz*2, color,
              bold: isH1 || isPart, allCaps: isPart })],
            spacing: { before: 0, after: 0 },
          })],
        }),
        new TableCell({
          width: { size: 600, type: WidthType.DXA },
          borders: { top: { style: BorderStyle.NONE }, bottom: cellBottom,
            left: { style: BorderStyle.NONE }, right: { style: BorderStyle.NONE } },
          margins: { top: topMargin, bottom: isH1 || isPart ? 80 : 40, left: 0, right: 0 },
          children: [new Paragraph({
            alignment: AlignmentType.RIGHT,
            children: [new TextRun({ text: String(pg), font: "Calibri", size: sz*2, color: pgColor, bold: isH1 || isPart })],
            spacing: { before: 0, after: 0 },
          })],
        }),
      ]})],
    });
  });
}

// ══════════════════════════════════════════════════════════════════════
//  DOCUMENT BODY
// ══════════════════════════════════════════════════════════════════════
function buildBody() {
  return [

    // ── TOC (manually built — always visible, no Word update needed) ──
    h1("Table of Contents"),
    blank(60),
    ...buildTOC(),
    pgBreak(),

    // ── TEAM & CONTRIBUTIONS ─────────────────────────────────────────
    h1("Team & Contributions"),
    body("This capstone was delivered by a five-member team. Each member's core areas of contribution across the project lifecycle are listed below."),
    blank(60),
    makeTable(
      ["Team Member", "Student ID", "Core Contribution Areas"],
      [
        ["Akshay Kumar",    "⟨Student ID⟩", "Ideation, Industry Selection, Brainstorming, Customer Persona & Competitor Analysis, Key Metrics, Revenue Model, System Architecture, Solution Coding, MVP Demo, Wireframes, Project Write-up"],
        ["Nidhi Prashant",  "⟨Student ID⟩", "Ideation, Market Scanning, Demand Forecast, SCAMPER / ERRC, Brainstorming, Revenue Model, PRD Authoring, Project Write-up"],
        ["Varun Hangloo",   "⟨Student ID⟩", "Ideation, Experimental Tasks, Competitor Analysis, Market Scanning, Brainstorming, CVP Canvas, PRD Authoring, Project Write-up"],
        ["Sumit Bhalla",    "⟨Student ID⟩", "Ideation, Brainstorming, Cost Structure, User Interviews & Data Collection, Project Write-up"],
      ],
      [2200, 1800, 5720]
    ),
    blank(60),
    callout("Action Required Before Submission",
      "Replace each ⟨Student ID⟩ placeholder with the member's official BITSoM student code. The guidelines require the team list to include student codes/IDs on every submission.",
      C.lblue, C.navy),

    ...partBanner("PART A", "Product & Technical Specification"),

    // ── 1. EXECUTIVE SUMMARY ─────────────────────────────────────────
    h1("1.  Executive Summary"),
    body("ChampInvestors LLP is building an AI-powered sales intelligence platform to maximise US market share by identifying financial advisors most likely to sell ChampInvestors products and equipping sales representatives with personalised, data-driven pitch emails. The system employs a 5-layer iterative architecture combining machine learning, SHAP interpretability, and LLM-based content generation, integrated with Salesforce CRM and a real-time feedback loop for continuous model improvement."),
    blank(80),
    callout("Key Outcomes Targeted",
      "Score 500+ financial advisors across 52+ products (26,000 advisor-product pairs)\n" +
      "XGBoost propensity model achieving ROC-AUC ≥ 0.95\n" +
      "Generate 500+ personalised pitch emails per cycle\n" +
      "Achieve 80%+ sales rep thumbs-up rate on AI-generated pitches\n" +
      "Drive measurable lift in advisor conversion rates vs. baseline"),
    blank(80),

    // ── 2. PROBLEM STATEMENT ─────────────────────────────────────────
    pgBreak(),
    h1("2.  Problem Statement"),
    h2("2.1  Business Context"),
    body("ChampInvestors LLP operates in the highly competitive US financial products market. The sales team currently relies on manual outreach to financial advisors (FAs), resulting in generic, low-conversion pitches and significant inefficiency in sales rep time allocation. Without a data-driven prioritisation system, reps have no objective way to know which advisor is most likely to sell which product at any given time."),
    blank(60),
    h2("2.2  Pain Points"),
    bullet("No systematic way to prioritise which advisors to approach for which products"),
    bullet("Pitches are generic and not tailored to advisor specialisation or client base"),
    bullet("No feedback mechanism to improve pitch quality over time"),
    bullet("Sales reps spend 60%+ of their time on low-propensity leads"),
    bullet("No interpretability for why a product is recommended — advisors distrust black-box suggestions"),
    bullet("Salesforce data is siloed and not connected to product performance metrics"),
    blank(80),
    h2("2.3  Opportunity"),
    body("Financial advisors who receive a relevant, data-backed pitch with clear rationale convert at 4–5× the rate of generic outreach. A systematic AI scoring and pitch generation system can unlock this conversion multiplier at scale across the full US advisor universe of 50,000+ financial advisors."),
    blank(80),
    callout("⚠  Current State vs. Target State",
      "Current: Manual prioritisation → Generic pitches → ~8% conversion rate → No feedback loop\n" +
      "Target:  AI scoring → SHAP-grounded personalised pitches → 35%+ conversion rate → Continuous improvement"),

    // ── 3. GOALS AND SUCCESS METRICS ─────────────────────────────────
    pgBreak(),
    h1("3.  Goals and Success Metrics"),
    h2("3.1  Business Goals"),
    bullet("Increase advisor conversion rate by ≥ 40% vs. baseline within 2 sprint cycles"),
    bullet("Reduce average time-per-pitch from 45 minutes to under 2 minutes"),
    bullet("Achieve full-cycle feedback loop operational within Sprint Cycle 4"),
    bullet("Scale to full US advisor universe (50,000+ FAs) by Cycle 7"),
    blank(80),
    h2("3.2  Key Performance Indicators"),
    blank(60),
    makeTable(
      ["Metric", "Target", "Measurement Method", "Sprint Cycle"],
      [
        ["Model ROC-AUC",             "≥ 0.95",                "Held-out test set",                  "Cycle 2"],
        ["Lift at Top 10%",           "≥ 3.5× vs. random","Lift curve analysis",                "Cycle 2"],
        ["Pitch Thumbs-Up Rate",      "≥ 80%",                 "Sales rep feedback capture",          "Cycle 4"],
        ["Advisor Conversion Rate",   "≥ 35% on AI leads",     "Salesforce opportunity data",         "Cycle 5"],
        ["Time-to-Pitch",             "≤ 2 minutes",           "Pipeline runtime metrics",            "Cycle 3"],
        ["Model Retraining Cycle",    "≤ 14 days",             "Automated drift detection",           "Cycle 6"],
        ["Data Quality Pass Rate",    "100%",                       "25-point quality monitor",            "Cycle 1"],
        ["Feedback Capture Rate",     "≥ 85%",                 "FeedbackHandler capture log",         "Cycle 4"],
      ],
      [3200, 2200, 2700, 1620]
    ),

    // ── 4. SOLUTION OVERVIEW ─────────────────────────────────────────
    pgBreak(),
    h1("4.  Solution Overview"),
    h2("4.1  Architecture: 5-Layer AI Sales Intelligence Loop"),
    body("The system is organised into five iterative layers, each corresponding to a set of two-week sprint cycles. Layers are not strictly sequential — later layers feed data back to earlier ones, creating a continuous improvement loop."),
    blank(80),

    ...layerDesc("Layer 1 — Foundations & Architecture", "Iterative Cycles 1–3",
      "Establishes the technical foundation: stakeholder alignment, MVP scope definition, cloud architecture design, DevOps/CI-CD pipeline setup (Jira-integrated), and data inventory & governance policy."),
    ...layerDesc("Layer 2 — Multi-Source Data Acquisition", "Loop-enabled",
      "Ingests data from three sources: internal SQL tables (customer and asset data), external financial data APIs (product performance), and a targeted LinkedIn scraper (advisor profiles). A DataNormalizer produces a unified schema and a DataQualityMonitor runs 25 automated checks."),
    ...layerDesc("Layer 3 — Core ML Models & Interpretability", "Model Improvement Loop",
      "Feature engineering on 34 advisor behavioural and product performance signals feeds an XGBoost propensity-to-sell model, a product recommendation model optimised for maximum conversion, and a SHAP/LIME interpretability layer that produces human-readable explanations for every prediction."),
    ...layerDesc("Layer 4 — AI Agent & Salesforce Integration", "Prompt Engineering Loop",
      "A Sales Pitch LLM Generation Engine (Anthropic Claude API) uses SHAP explanations to craft persona-aware pitch emails across three templates. Pitches and propensity scores are pushed to a Salesforce dashboard. Sales reps provide thumbs-up/down + Likert score feedback via an Admin Configuration Panel."),
    ...layerDesc("Layer 5 — Pilot, Feedback & Continuous Improvement", "The Continuous Loop",
      "A 10-rep pilot deploys AI pitches over 30 days. Feedback is collected on script and product quality. SHAP analysis identifies which features drive pitch quality. Models and prompts are retrained and refined. The system then scales to the full US market with impact analysis."),

    blank(80),
    h2("4.2  Iterative Sprint Cycles"),
    blank(60),
    makeTable(
      ["Sprint Cycles", "Layers Active", "Primary Focus"],
      [
        ["Cycles 1–3",  "L1, L2",     "Architecture, data ingestion, schema design, governance"],
        ["Cycles 2–5",  "L2, L3",     "ML model training, SHAP interpretability, CV validation"],
        ["Cycles 4–6",  "L3, L4",     "Pitch generation, Salesforce integration, feedback UI"],
        ["Cycles 4–7",  "L4, L5",     "Feedback loop, model retraining, prompt refinement"],
        ["Cycles 6–7",  "L5",         "Full US market scale, impact analysis, ROI measurement"],
      ],
      [1800, 1800, 6120]
    ),

    // ── 5. FUNCTIONAL REQUIREMENTS ───────────────────────────────────
    pgBreak(),
    h1("5.  Detailed Functional Requirements"),
    h2("5.1  Layer 1 — Foundations & Architecture"),
    blank(60),
    frTable([
      ["FR-1.1", "The system shall load all configuration from a central config.yaml file supporting environment variable injection via dotenv."],
      ["FR-1.2", "A DataGovernancePolicy module shall enforce PII pseudonymisation via SHA-256 hashing for all advisor and customer fields before any data enters the ML pipeline."],
      ["FR-1.3", "The system shall validate data use purposes against an approved list (5 purposes) before any data access event."],
      ["FR-1.4", "Retention policies shall be defined per dataset type: raw advisor data 365 days; model artefacts 5 years; audit logs 7 years."],
      ["FR-1.5", "A CI/CD pipeline (Jira-integrated) shall support automated testing and deployment with rollback capability."],
    ]),
    blank(80),
    h2("5.2  Layer 2 — Data Acquisition"),
    blank(60),
    frTable([
      ["FR-2.1", "The system shall ingest advisor data from internal SQL tables including AUM, tenure, specialisation, engagement score, and behavioural signals."],
      ["FR-2.2", "External financial data APIs shall supply product performance data: YTD returns, expense ratios, risk ratings, Morningstar ratings, Sharpe ratio, and distribution yield."],
      ["FR-2.3", "A LinkedIn scraper module shall collect advisor profile data including connections, endorsements, recent activity, and work history."],
      ["FR-2.4", "A DataNormalizer shall produce a unified advisor × product cross-feature table of ≥ 26,000 rows with consistent schema."],
      ["FR-2.5", "A DataQualityMonitor shall run 25 automated checks covering null rates, uniqueness, referential integrity, and range validation."],
      ["FR-2.6", "The system shall flag data quality failures before model training and halt execution if any ERROR-severity check fails."],
    ]),
    blank(80),
    h2("5.3  Layer 3 — ML Models & Interpretability"),
    blank(60),
    frTable([
      ["FR-3.1", "A FeatureEngineer module shall produce a 34-feature ML-ready matrix including advisor behavioural features, product performance features, and derived interaction terms (e.g. AUM × Engagement, Return / Risk Ratio)."],
      ["FR-3.2", "The PropensityModel shall use XGBoost with Platt scaling calibration, trained on advisor × product cross-features with binary sold/not-sold labels."],
      ["FR-3.3", "The model shall be evaluated via 5-fold stratified cross-validation with ROC-AUC and Average Precision as primary metrics."],
      ["FR-3.4", "The ProductRecommendationModel shall return the top-5 products per advisor using propensity scores with a configurable category diversification constraint (default 0.3 penalty per repeated category)."],
      ["FR-3.5", "SHAP TreeExplainer shall compute per-prediction feature importance for the top 100 highest-scoring advisor-product pairs per cycle."],
      ["FR-3.6", "Each SHAP explanation shall include a natural-language narrative (e.g. 'Strong YTD return of 18.3% boosts conversion likelihood') suitable for direct injection into pitch templates."],
      ["FR-3.7", "Model artefacts shall be serialised to disk (joblib) with an associated metadata JSON file recording feature names, threshold, and metrics for versioning."],
    ]),
    blank(80),
    h2("5.4  Layer 4 — AI Agent & Salesforce Integration"),
    blank(60),
    frTable([
      ["FR-4.1", "The PitchGenerator shall support three prompt templates: standard (default), follow_up (for previously interested advisors), and high_conviction (propensity score ≥ 75%)."],
      ["FR-4.2", "Templates shall be dynamically populated with advisor persona data, product metrics, and the top-4 SHAP drivers rendered as natural-language bullet points."],
      ["FR-4.3", "The system shall support both mock mode (deterministic template-based) and live mode (Anthropic Claude API) configurable via config.yaml without code changes."],
      ["FR-4.4", "The SalesforceClient shall create a Lead record in Salesforce for each pitch, including propensity score, pitch subject line, advisor metadata, and pitch ID."],
      ["FR-4.5", "The FeedbackHandler shall capture thumbs-up/down and 1–5 Likert score from sales reps with a target capture rate of 85%."],
      ["FR-4.6", "All generated pitches shall include a mandatory risk disclosure statement as the final paragraph, compliant with FINRA communication standards."],
    ]),
    blank(80),
    h2("5.5  Layer 5 — Continuous Improvement"),
    blank(60),
    frTable([
      ["FR-5.1", "The PilotRunner shall simulate 10 named sales reps over 30 business days, tracking pitches sent, outcomes (Converted / Interested / No Response / Skipped), and per-rep conversion rates."],
      ["FR-5.2", "The FeedbackLoopAnalyzer shall identify model retraining triggers when: thumbs-up rate < 50%, average pitch score < 3.0/5, or calibration error > 25%."],
      ["FR-5.3", "The ModelRetrainer shall augment training data with feedback-derived labels, upweighted 3× over historical data to prioritise recent signal."],
      ["FR-5.4", "Kolmogorov-Smirnov test (p < 0.05) shall be used to detect feature distribution drift between baseline training data and current scoring data."],
      ["FR-5.5", "The system shall produce a Cycle Report JSON per sprint documenting pilot results, feedback summary, model health status, and recommended action (CONTINUE or RETRAIN_MODEL)."],
    ]),

    // ── 6. NON-FUNCTIONAL REQUIREMENTS ───────────────────────────────
    pgBreak(),
    h1("6.  Non-Functional Requirements"),
    h2("6.1  Performance"),
    bullet("Full pipeline (all 5 layers) shall complete in under 60 seconds for 500 advisors / 52 products"),
    bullet("Dashboard API endpoints shall respond in under 200 ms at p95 under normal load"),
    bullet("SHAP computation shall complete in under 30 seconds for 200 background samples"),
    bullet("Page load for the FastAPI dashboard shall be under 2 seconds on a standard broadband connection"),
    blank(60),
    h2("6.2  Scalability"),
    bullet("Architecture shall support scaling to 50,000+ advisors without code changes — scale governed by config.yaml"),
    bullet("Salesforce integration shall support batch sizes of up to 10,000 Lead records per API call"),
    bullet("Cross-feature matrix generation shall use fully vectorised pandas operations with no row-level Python loops"),
    blank(60),
    h2("6.3  Security"),
    bullet("All API keys and credentials shall be loaded from environment variables (.env), never hardcoded in source"),
    bullet("The data/ directory shall be fully gitignored; no PII shall ever reach source control"),
    bullet("ANTHROPIC_API_KEY shall be masked/redacted in all log outputs"),
    bullet("Salesforce OAuth tokens shall expire and be refreshed automatically via the REST API flow"),
    blank(60),
    h2("6.4  Reliability"),
    bullet("The pipeline shall be idempotent: re-running at any time shall overwrite previous outputs cleanly"),
    bullet("Data quality failures at ERROR severity shall halt execution with a structured error message and exit code 1"),
    bullet("Model training shall fall back gracefully to uncalibrated XGBoost if Platt scaling calibration fails"),
    blank(60),
    h2("6.5  Maintainability"),
    bullet("All modules shall follow the single-responsibility principle with fully typed function signatures (PEP 484)"),
    bullet("All configuration shall be externalised to config.yaml — no magic numbers in source code"),
    bullet("Each layer shall be independently importable, testable, and runnable without side effects"),
    blank(60),
    h2("6.6  Compliance & Privacy"),
    bullet("All data used in the POC is 100% synthetic; production deployment requires FINRA and SOC 2 Type II compliance review"),
    bullet("PII pseudonymisation via SHA-256 shall be applied before any data leaves the governance boundary"),
    bullet("Data retention policies shall be enforced programmatically, not just documented"),

    // ── 7. SYSTEM ARCHITECTURE ───────────────────────────────────────
    pgBreak(),
    h1("7.  System Architecture"),
    h2("7.1  Technology Stack"),
    blank(60),
    makeTable(
      ["Component", "Technology", "Justification"],
      [
        ["ML Framework",        "XGBoost 1.7+",                   "Best-in-class tabular data performance; native SHAP TreeExplainer support"],
        ["Interpretability",    "SHAP 0.42+",                     "Industry standard; TreeExplainer is exact (not approximate) for tree models"],
        ["LLM Engine",          "Anthropic Claude (claude-sonnet-4-6)", "Best-in-class instruction following; persona-aware content generation"],
        ["Data Processing",     "Pandas 2.0 + NumPy",             "Standard data science stack; fully vectorised for scale"],
        ["API Server",          "FastAPI + Uvicorn",              "Async, high-performance; OpenAPI docs auto-generated; SSE support"],
        ["Frontend",            "Vanilla JS + Chart.js",          "Zero-dependency SPA; no build step; fast load; Chart.js for visualisations"],
        ["CRM Integration",     "Salesforce REST API v58.0",      "Industry standard for financial services sales teams"],
        ["Data Generation",     "Faker 19+",                      "Realistic synthetic PII generation for POC with locale support"],
        ["Model Serialisation", "joblib",                         "Fast, numpy-compatible model persistence; sklearn standard"],
      ],
      [2000, 2800, 4920]
    ),
    blank(80),
    h2("7.2  End-to-End Data Flow"),
    blank(60),
    numbered("SyntheticDataGenerator → Raw CSVs: advisors (500), products (52), customers (5,505), sales history (25,970 rows), market data (387 trading days)"),
    numbered("DataNormalizer → Unified cross-feature matrix of 26,000 advisor × product pairs with 34 features"),
    numbered("FeatureEngineer → ML-ready feature matrix with derived interaction terms and risk compatibility signals"),
    numbered("PropensityModel → Calibrated probability scores for all 26,000 pairs, tiered Low / Medium / High / Very High"),
    numbered("ProductRecommendationModel → Top-5 personalised product recommendations per advisor with diversification"),
    numbered("ModelInterpretability → SHAP TreeExplainer explanations + natural-language narratives for top 100 pairs"),
    numbered("PitchGenerator → 500 personalised email pitches (CSV + JSON) using SHAP-grounded prompt templates"),
    numbered("SalesforceClient → 500 Lead records created/updated in Salesforce with propensity scores and pitch metadata"),
    numbered("FeedbackHandler → Thumbs + Likert score capture → FeedbackLoopAnalyzer → Retraining signal decision"),
    numbered("PilotRunner → 30-day simulation across 10 reps → Cycle Report JSON with recommended action"),
    blank(80),
    h2("7.3  Dashboard UI Sections"),
    blank(60),
    makeTable(
      ["Tab Name", "Business Function", "Key Visualisations"],
      [
        ["Dashboard",            "Executive overview",        "6 KPI cards, SHAP bar chart, propensity tier donut, market charts"],
        ["Advisor Intelligence", "Data explorer",             "Searchable/paginated advisor table (500 rows), product cards (52 products)"],
        ["Propensity Engine",    "Model performance",         "ROC-AUC, F1, Precision, Recall, lift curve, feedback score distribution"],
        ["Pitch Studio",         "Pitch management",          "500 pitch cards, tier filter, full pitch modal with SHAP narrative"],
        ["Sales Performance",    "Pilot analytics",           "Daily conversion chart, rep leaderboard, product conversion rates"],
        ["Pipeline Runner",      "Operational control",       "One-click full pipeline re-run with live SSE terminal output stream"],
      ],
      [2400, 2400, 4920]
    ),

    // ── 8. USER STORIES ──────────────────────────────────────────────
    pgBreak(),
    h1("8.  User Stories"),
    h2("8.1  Epic 1 — Sales Representative"),
    blank(60),
    makeTable(
      ["Story ID", "As a...", "I want to...", "So that..."],
      [
        ["US-1.1", "Sales rep", "See a ranked list of advisors most likely to buy each product", "I can prioritise my outreach efficiently"],
        ["US-1.2", "Sales rep", "Receive a pre-written, personalised email pitch for each advisor-product pair", "I can send it with minimal editing in under 2 minutes"],
        ["US-1.3", "Sales rep", "Rate each AI-generated pitch with thumbs up/down and a 1–5 score", "The system can learn and improve over time"],
        ["US-1.4", "Sales rep", "See why a product is recommended (SHAP explanation)", "I can confidently answer advisor questions about the recommendation"],
      ],
      [1200, 1400, 3600, 3520]
    ),
    blank(80),
    h2("8.2  Epic 2 — Sales Manager"),
    blank(60),
    makeTable(
      ["Story ID", "As a...", "I want to...", "So that..."],
      [
        ["US-2.1", "Sales manager", "See conversion rates by rep, product, and territory on a single dashboard", "I can identify coaching opportunities and top performers"],
        ["US-2.2", "Sales manager", "See the model's confidence level (propensity score) for each pitch", "I can validate and calibrate trust in AI recommendations"],
        ["US-2.3", "Sales manager", "Receive automatic alerts when the model needs retraining", "I do not need to monitor model health manually"],
      ],
      [1200, 1600, 3600, 3320]
    ),
    blank(80),
    h2("8.3  Epic 3 — Data Scientist"),
    blank(60),
    makeTable(
      ["Story ID", "As a...", "I want to...", "So that..."],
      [
        ["US-3.1", "Data scientist", "Run the full pipeline with python main.py and see structured layer-by-layer output", "I can validate each layer independently"],
        ["US-3.2", "Data scientist", "View SHAP global feature importance charts in the Propensity Engine tab", "I can validate model behaviour and communicate it to stakeholders"],
        ["US-3.3", "Data scientist", "Use KS drift detection between training and current data", "I know precisely when and why to retrain"],
        ["US-3.4", "Data scientist", "Receive a cycle_report.json after each sprint", "I have a structured audit trail for model governance"],
      ],
      [1200, 1600, 3600, 3320]
    ),
    blank(80),
    h2("8.4  Epic 4 — Compliance Officer"),
    blank(60),
    makeTable(
      ["Story ID", "As a...", "I want to...", "So that..."],
      [
        ["US-4.1", "Compliance officer", "Have all PII pseudonymised before it enters the ML pipeline", "We meet data protection requirements under FINRA and applicable US law"],
        ["US-4.2", "Compliance officer", "See a mandatory risk disclosure appended to every generated pitch", "Every communication meets FINRA Rule 2210 standards"],
        ["US-4.3", "Compliance officer", "Access an audit log of every data access event with user, purpose, and timestamp", "We have a complete, defensible data lineage trail"],
      ],
      [1200, 1600, 3600, 3320]
    ),

    // ── 9. RISKS AND MITIGATIONS ─────────────────────────────────────
    pgBreak(),
    h1("9.  Risks and Mitigations"),
    blank(60),
    makeTable(
      ["Risk", "Probability", "Impact", "Mitigation"],
      [
        ["Model overfit to synthetic data",     "High (POC)",  "High",     "Replace with real sales history in production; enforce held-out test set at all times"],
        ["LLM pitch hallucination",             "Medium",      "High",     "SHAP-grounded templates constrain output; human review gate before send; compliance pre-approval"],
        ["Salesforce API rate limits",          "Medium",      "Medium",   "Exponential backoff; batch inserts capped at 200 records; async queuing for large batches"],
        ["Advisor data staleness",              "Medium",      "Medium",   "Real-time quality monitoring; automatic data refresh triggers per schedule"],
        ["FINRA compliance gap",                "Low",         "Critical", "Legal review of all pitch templates before production; mandatory risk disclosure in every pitch"],
        ["Feature distribution drift",          "Medium",      "High",     "KS test drift detection (p < 0.05); automated retraining trigger; monthly drift reports"],
        ["LinkedIn scraper blocking",           "High",        "Medium",   "Rotate user agents; use LinkedIn Sales Navigator API in production; fallback to manual import"],
        ["Cold-start (new products)",           "Low",         "Medium",   "Use content-based product features as fallback when no sales history exists for a product"],
      ],
      [2800, 1400, 1200, 4320]
    ),

    // ── 10. DEPENDENCIES ─────────────────────────────────────────────
    pgBreak(),
    h1("10.  Dependencies and Integrations"),
    h2("10.1  External Dependencies"),
    blank(60),
    makeTable(
      ["System", "Purpose", "Dependency Type"],
      [
        ["Anthropic Claude API (claude-sonnet-4-6)", "LLM pitch generation",                     "External API — requires ANTHROPIC_API_KEY"],
        ["Salesforce REST API v58.0",                "CRM lead and opportunity management",       "External API — requires OAuth credentials"],
        ["LinkedIn API / Scraper",                   "Advisor profile enrichment",               "External — production: Sales Navigator API"],
        ["Internal SQL Database",                    "Customer AUM and asset data",              "Internal — requires DB_CONNECTION_STRING"],
        ["External Financial Data APIs",             "Product performance metrics",              "External API — requires API_KEY per provider"],
      ],
      [3600, 3000, 3120]
    ),
    blank(80),
    h2("10.2  Internal Dependencies"),
    blank(60),
    makeTable(
      ["Dependency", "Required By", "Notes"],
      [
        ["config.yaml present at project root",           "All modules",         "Must exist before any module initialises"],
        ["python main.py executed",                       "UI (ui/app.py)",      "Dashboard serves no data until pipeline has run once"],
        ["Propensity model saved to data/output/models/", "PitchGenerator",      "SHAP explanations require trained model artefact"],
        ["SHAP explanations generated",                   "PitchGenerator",      "Batch explanations pre-computed for top 100 pairs"],
        ["Advisors and products data available",          "ProductRecommendationModel", "Cross-join requires both datasets normalised"],
      ],
      [3600, 2600, 3520]
    ),

    // ── 11. OPEN QUESTIONS ───────────────────────────────────────────
    pgBreak(),
    h1("11.  Open Questions and Decisions"),
    blank(60),
    makeTable(
      ["ID", "Question", "Owner", "Target Resolution"],
      [
        ["OQ-1", "Which Salesforce object type (Lead vs. Custom Object) for pitch storage and tracking?",  "Salesforce Admin",       "Cycle 3"],
        ["OQ-2", "Should pitch emails be sent directly from the system, or queued for rep review first?",  "Sales Leadership",       "Cycle 4"],
        ["OQ-3", "What is the minimum advisor AUM threshold for recommending accredited investor products?","Compliance",             "Cycle 2"],
        ["OQ-4", "Will LinkedIn scraping be replaced by the official LinkedIn Sales Navigator API?",       "Engineering",            "Cycle 3"],
        ["OQ-5", "Should model retraining be triggered automatically or require manual approval?",         "Data Science + Sales Ops","Cycle 5"],
        ["OQ-6", "What is the target production cloud infrastructure: AWS SageMaker vs. Azure ML?",        "Platform Engineering",   "Cycle 4"],
      ],
      [800, 4200, 2400, 2320]
    ),

    // ── 12. ROADMAP ──────────────────────────────────────────────────
    pgBreak(),
    h1("12.  Product Roadmap"),
    blank(60),
    makeTable(
      ["Phase", "Sprint Cycles", "Timeline", "Deliverables"],
      [
        ["Phase 1 — Foundation & POC",        "Cycles 1–3", "Months 1–6",  "Synthetic data pipeline, XGBoost model v1, SHAP interpretability, mock pitch generation, FastAPI dashboard UI"],
        ["Phase 2 — Integration & Pilot",     "Cycles 4–5", "Months 7–10", "Real data integration, live Claude API pitches, Salesforce sync, 10-rep pilot launch, feedback collection operational"],
        ["Phase 3 — Continuous Improvement",  "Cycles 5–6", "Months 9–12", "Automated retraining pipeline, prompt refinement from feedback, drift detection, admin configuration panel"],
        ["Phase 4 — US Market Scale",         "Cycle 7",         "Months 11–14","Scale to 50,000 advisors, full Salesforce production integration, FINRA compliance sign-off, ROI measurement"],
      ],
      [2400, 1600, 1600, 4120]
    ),

    // ════════════════════════════════════════════════════════════════
    //  PART B — PRODUCT STRATEGY, GO-TO-MARKET & RESPONSIBLE AI
    // ════════════════════════════════════════════════════════════════
    pgBreak(),
    ...partBanner("PART B", "Product Strategy, Go-To-Market & Responsible AI"),

    // ── 13. BUSINESS MODEL & VALUE PROPOSITION ───────────────────────
    h1("13.  Business Model & Value Proposition"),
    h2("13.1  Customer Value Proposition (CVP)"),
    body("ChampInvestors equips wholesalers and internal sales representatives with an AI co-pilot that tells them precisely which financial advisor is most likely to sell which product right now, and hands them a ready-to-send, evidence-backed pitch. We convert a manual, intuition-led outreach process into a data-driven, explainable, and continuously improving revenue engine."),
    blank(40),
    callout("One-line CVP",
      "“Know exactly which advisor to call, which product to pitch, and why — in under two minutes, with a compliant email already written.”",
      C.lblue, C.navy),
    h2("13.2  Value Proposition Canvas"),
    blank(60),
    makeTable(
      ["Customer Profile", "Value Map"],
      [
        ["Jobs: prioritise outreach; personalise pitches; hit quota; stay compliant", "Products & Services: propensity scores, top-5 recommendations, SHAP-grounded pitch emails, Salesforce sync, agentic follow-ups"],
        ["Pains: wasted time on cold leads; generic pitches; black-box distrust; manual CRM entry", "Pain Relievers: 3.9× lift targeting; persona-aware copy; SHAP explanations; auto Lead creation"],
        ["Gains: higher conversion; faster cycles; advisor trust; manager visibility", "Gain Creators: 35%+ conversion on AI leads; <2 min per pitch; explainable rationale; live dashboards"],
      ],
      [4860, 4860]
    ),
    blank(80),
    h2("13.3  Revenue Model"),
    blank(60),
    makeTable(
      ["Stream", "Description", "Pricing Basis"],
      [
        ["SaaS Platform Licence",   "Per-seat subscription for sales reps and managers",               "$150–$400 / seat / month"],
        ["Usage-Based AI Tier",     "Metered LLM pitch generation + agentic actions above a base quota", "$0.10–$0.30 / generated pitch"],
        ["Enterprise Analytics",    "Org-wide dashboards, model governance, custom integrations",       "Annual contract ($50K–$250K)"],
        ["Professional Services",   "Data integration, model tuning, compliance onboarding",            "Fixed-fee engagement"],
      ],
      [2600, 4720, 2400]
    ),
    blank(80),
    h2("13.4  Unit of Sale, Cost Structure & Demand Forecast"),
    bullet("Unit of sale: one seat-month of platform access (primary); one generated-and-actioned pitch (usage tier)."),
    bullet("Cost structure: LLM API inference (variable), cloud compute & storage, data acquisition/licensing, ML engineering, compliance & security, customer success."),
    bullet("Demand forecast: bottom-up from addressable seats (50,000+ US FAs ÷ advisor:rep ratio) × adoption curve; validated against pilot conversion uplift and seat expansion within design-partner firms."),

    // ── 14. USER PERSONAS ────────────────────────────────────────────
    pgBreak(),
    h1("14.  User Personas"),
    body("Four primary personas drive the product requirements. Each maps directly to a dashboard surface and a set of user stories (Section 12)."),
    blank(60),
    makeTable(
      ["Persona", "Role & Goals", "Frustrations", "What the Product Gives Them"],
      [
        ["Sarah — Sales Representative", "Hit monthly quota; personalise outreach at scale", "Wastes hours on cold leads; pitches feel generic", "Ranked call list + ready pitch + SHAP rationale (Pitch Studio)"],
        ["Marcus — Sales Manager",       "Coach team; forecast pipeline; defend AI use",     "No visibility into rep activity or model trust",   "Rep leaderboard, conversion analytics, model confidence (Sales Performance)"],
        ["Priya — Data Scientist",        "Ship & monitor models; prove value to stakeholders","Manual retraining; opaque model behaviour",        "One-command pipeline, SHAP charts, drift detection, cycle reports (Propensity Engine)"],
        ["David — Compliance Officer",    "Ensure FINRA-compliant, fair, auditable outreach", "PII exposure risk; un-reviewed AI communications", "PII pseudonymisation, mandatory risk disclosure, audit log (Responsible AI controls)"],
      ],
      [2300, 2500, 2360, 2560]
    ),

    // ── 15. AGENTIC AI ARCHITECTURE ──────────────────────────────────
    pgBreak(),
    h1("15.  Agentic AI Architecture"),
    h2("15.1  Why Agentic, Not Just Generative"),
    body("A single LLM call that fills a template is generative but not agentic. ChampInvestors' Layer 4 is built around an autonomous Sales Agent that, for every advisor, runs a closed decision loop, chooses among several possible actions, and invokes real tools to execute its decision. The agent decides not only what to say, but whether to act at all, which product to choose, which template tier to use, whether to follow up, and when to hand off to a human."),
    blank(40),
    callout("Agentic Loop",
      "PERCEIVE → REASON → DECIDE → ACT (tool use) → REFLECT, executed autonomously per advisor (~6.6 tool calls each across 500 advisors).",
      C.lblue, C.navy),
    h2("15.2  Tool Registry"),
    blank(60),
    makeTable(
      ["Tool", "Purpose"],
      [
        ["perceive_advisor",    "Read advisor profile, AUM, engagement, risk preference, channel"],
        ["list_recommendations","Fetch top-K propensity-ranked products for the advisor"],
        ["get_explanation",     "Retrieve SHAP drivers for an advisor-product pair"],
        ["check_pitch_history", "Inspect prior pitches, fatigue signals, held products, last outcome"],
        ["generate_pitch",      "Produce a persona-aware, SHAP-grounded pitch (template chosen by the agent)"],
        ["push_to_salesforce",  "Create the Salesforce Lead for the generated pitch"],
        ["schedule_followup",   "Queue a future follow-up with a reason"],
        ["escalate_to_human",   "Route a risky/conflicting pairing to a human for suitability sign-off"],
      ],
      [2600, 7120]
    ),
    blank(80),
    h2("15.3  Autonomous Decision Policy"),
    blank(60),
    makeTable(
      ["Observed Condition", "Autonomous Action"],
      [
        ["Conservative advisor paired with a 5/5-risk product", "ESCALATE to human for suitability review"],
        ["Top adjusted score below action floor (0.40)",        "DEFER — no outreach this cycle (protect goodwill)"],
        ["Warm lead pitched within 21 days",                    "FOLLOW_UP — concise note with one new data point"],
        ["Adjusted score ≥ 0.75",                          "PITCH with high-conviction template"],
        ["Otherwise actionable opportunity",                    "PITCH with standard SHAP-grounded template"],
        ["Low engagement (<40) after pitch",                    "Auto-schedule a 7-day proactive follow-up"],
      ],
      [4860, 4860]
    ),
    blank(60),
    body("Two interchangeable reasoning back-ends share the identical tool-using loop: a deterministic policy reasoner (mock mode, runs with no API key for the demo) and an Anthropic Claude tool-calling reasoner (live mode). Every decision emits a full, auditable trace — making the agent both autonomous and explainable."),
    h2("15.4  Guardrails & Human-in-the-Loop"),
    bullet("Bounded loop: a hard cap on tool calls per advisor prevents runaway execution."),
    bullet("Compliance escalation: risk-suitability conflicts are never auto-sent — they route to a human."),
    bullet("Mandatory disclosure: every generated pitch carries a FINRA-compliant risk statement."),
    bullet("Full traceability: each action records perceive/reason/decide/act/reflect for audit."),

    // ── 16. FEATURE PRIORITISATION ───────────────────────────────────
    pgBreak(),
    h1("16.  Feature Prioritisation"),
    h2("16.1  MoSCoW"),
    blank(60),
    makeTable(
      ["Priority", "Features"],
      [
        ["Must Have",   "Propensity scoring, SHAP explanations, pitch generation, Salesforce sync, feedback capture, agentic decision loop"],
        ["Should Have", "Product recommendation diversification, pilot simulation, drift detection, dashboard analytics"],
        ["Could Have",  "Admin configuration panel, A/B testing of templates, multi-language pitches"],
        ["Won't Have (now)", "Autonomous send without human review, real-money transactions, mobile-native app"],
      ],
      [2200, 7520]
    ),
    blank(80),
    h2("16.2  RICE Scoring (Top Candidates)"),
    blank(60),
    makeTable(
      ["Feature", "Reach", "Impact", "Confidence", "Effort", "RICE"],
      [
        ["Propensity scoring engine",  "All reps", "3 (massive)", "90%", "M", "High"],
        ["Agentic pitch orchestration","All reps", "3 (massive)", "80%", "L", "High"],
        ["SHAP explanations",          "All reps", "2 (high)",    "90%", "S", "High"],
        ["Salesforce integration",     "All reps", "2 (high)",    "85%", "M", "Medium"],
        ["Automated retraining",       "Data Sci", "2 (high)",    "70%", "L", "Medium"],
      ],
      [3120, 1300, 1700, 1400, 900, 1300]
    ),

    // ── 17. LEAN MODEL CANVAS ────────────────────────────────────────
    pgBreak(),
    h1("17.  Lean Model Canvas"),
    blank(60),
    makeTable(
      ["Block", "Content"],
      [
        ["Problem",            "Manual, intuition-led advisor outreach; generic low-conversion pitches; no model trust; siloed CRM data"],
        ["Customer Segments",  "B2B asset managers' sales/wholesaler teams; early adopters = mid-size US fund distributors"],
        ["Unique Value Prop",  "Know which advisor to call, which product to pitch, and why — with a compliant email pre-written"],
        ["Solution",           "Propensity ML + SHAP + agentic LLM pitch generation + Salesforce sync + continuous feedback loop"],
        ["Channels",           "Direct enterprise sales, Salesforce AppExchange, design-partner referrals"],
        ["Revenue Streams",    "Per-seat SaaS, usage-based AI tier, enterprise analytics, professional services"],
        ["Cost Structure",     "LLM inference, cloud compute, data licensing, ML engineering, compliance & security"],
        ["Key Metrics",        "ROC-AUC, lift@10%, pitch thumbs-up rate, advisor conversion rate, seat expansion"],
        ["Unfair Advantage",   "Proprietary advisor-behaviour signal + explainable agentic loop + compliance-by-design"],
      ],
      [2400, 7320]
    ),

    // ── 18. GO-TO-MARKET & STP ───────────────────────────────────────
    pgBreak(),
    h1("18.  Go-To-Market & STP"),
    h2("18.1  Segmentation, Targeting & Positioning"),
    blank(60),
    makeTable(
      ["Dimension", "Definition"],
      [
        ["Segmentation", "By firm size (boutique / mid-size / national), by product complexity, by sales-team AI maturity"],
        ["Targeting",    "Beachhead = mid-size US fund distributors (10–200 wholesalers) with Salesforce already deployed"],
        ["Positioning",  "“The explainable AI co-pilot for asset-management sales teams” — vs. generic CRM AI add-ons and manual BI"],
      ],
      [2200, 7520]
    ),
    blank(80),
    h2("18.2  The 7Ms"),
    blank(60),
    makeTable(
      ["M", "Approach"],
      [
        ["Market",   "US asset-management distribution sales teams (50,000+ advisor relationships)"],
        ["Mission",  "Maximise US market share via explainable, agentic advisor engagement"],
        ["Message",  "Right advisor, right product, right now — with the reasoning shown"],
        ["Media",    "Industry conferences, LinkedIn thought leadership, Salesforce AppExchange listing"],
        ["Money",    "Land-and-expand: pilot seats → team rollout → enterprise analytics contract"],
        ["Measure",  "Activation (seats live), conversion uplift, seat expansion, net revenue retention"],
        ["Manpower", "Enterprise AE + sales engineer + customer success + compliance specialist"],
      ],
      [1800, 7920]
    ),
    blank(80),
    h2("18.3  Channel Strategy & Launch"),
    bullet("Primary channel: direct enterprise sales (owned) — complex, compliance-sensitive B2B sale needs a consultative motion."),
    bullet("Secondary: Salesforce AppExchange (omnichannel discovery) for inbound and lower-friction trials."),
    bullet("Channel parity: identical model outputs and audit trail whether accessed via dashboard or embedded Salesforce panel."),
    bullet("Launch: 10-rep design-partner pilot → publish conversion-uplift case study → expand within firm → AppExchange GA."),

    // ── 19. USER FLOW & JOURNEY ──────────────────────────────────────
    pgBreak(),
    h1("19.  User Flow & Customer Journey"),
    h2("19.1  Core User Flow (Sales Rep)"),
    blank(40),
    numbered("Rep logs into the dashboard and opens Sales Performance / Pitch Studio."),
    numbered("Reviews the ranked, propensity-scored advisor list for the day."),
    numbered("Opens a high-propensity advisor; reads the SHAP rationale for the recommendation."),
    numbered("Reviews the agent-generated pitch; edits if needed."),
    numbered("Sends the pitch; Salesforce Lead is auto-created."),
    numbered("Rates the pitch (thumbs + score); feedback flows back to the model."),
    numbered("Agent schedules a follow-up if the advisor is a warm/low-engagement lead."),
    blank(60),
    h2("19.2  Customer Journey Map"),
    blank(60),
    makeTable(
      ["Stage", "Rep Action", "Emotion", "Product Opportunity"],
      [
        ["Plan",     "Decide who to contact today",          "Overwhelmed by list size",   "AI-ranked priority list"],
        ["Research", "Understand the advisor & product fit", "Uncertain, time-pressed",    "SHAP rationale + advisor profile"],
        ["Engage",   "Write & send the pitch",               "Anxious about quality",      "Agent-generated, compliant pitch"],
        ["Follow-up","Track responses & nudge",              "Forgetful, reactive",        "Auto-scheduled follow-ups"],
        ["Improve",  "Learn what worked",                    "Wants to get better",        "Feedback loop + manager analytics"],
      ],
      [1600, 2900, 2300, 2920]
    ),

    // ── 20. GROWTH, RETENTION & CUSTOMER SERVICE ─────────────────────
    pgBreak(),
    h1("20.  Growth, Retention & Customer Service"),
    h2("20.1  Increasing CLV & Renewal"),
    bullet("Prove ROI early: surface conversion-uplift vs. baseline in the manager dashboard within the first cycle."),
    bullet("Expand seats: land with a pilot team, expand across territories as conversion gains compound."),
    bullet("Deepen lock-in: the feedback loop makes the model better the more the firm uses it (data network effect)."),
    bullet("Reduce churn drivers: address the model-trust objection with SHAP explainability and the compliance objection with audit trails."),
    blank(60),
    h2("20.2  Growth Loops"),
    bullet("Data loop: more usage → more feedback → better model → higher conversion → more usage."),
    bullet("Champion loop: pilot success → internal champion → team rollout → reference case study → new logos."),
    blank(60),
    h2("20.3  Customer Service Strategy"),
    bullet("Tiered support: in-app help + knowledge base (self-serve) → customer success manager (enterprise) → compliance specialist (regulatory queries)."),
    bullet("Proactive health monitoring: flag firms with declining activation or model thumbs-up rate for CSM outreach."),
    bullet("Quarterly model-governance review with each enterprise account."),

    // ── 21. RESPONSIBLE & ETHICAL AI ─────────────────────────────────
    pgBreak(),
    h1("21.  Responsible & Ethical AI"),
    blank(60),
    makeTable(
      ["Dimension", "Risk", "Mitigation in the Product"],
      [
        ["Fairness & Bias", "Propensity model could systematically under-serve certain advisor segments", "Monitor score distributions by segment; SHAP audits; retrain on balanced data"],
        ["Explainability",  "Black-box recommendations erode trust & accountability",                    "SHAP rationale on every prediction and pitch; full agent decision trace"],
        ["Privacy",         "Advisor/customer PII exposure",                                              "SHA-256 pseudonymisation before ML; data/ never in source control; purpose validation"],
        ["Suitability",     "AI recommends an unsuitable product for an advisor's clients",               "Risk-compatibility filter + autonomous escalation to human sign-off"],
        ["Communication",   "Non-compliant or misleading pitch content",                                 "Mandatory FINRA risk disclosure; human review gate before send"],
        ["Autonomy",        "Agent acts beyond intended scope",                                           "Bounded tool-call loop; no autonomous send of money or un-reviewed comms"],
      ],
      [2200, 3560, 3960]
    ),

    // ── 22. WIREFRAMES ───────────────────────────────────────────────
    pgBreak(),
    h1("22.  Wireframes & Prototype"),
    body("The MVP ships with a working, high-fidelity prototype (the FastAPI + Chart.js dashboard) that doubles as the wireframe reference. Each screen below is live and demo-able; lo-fi wireframes were used to validate layout before build."),
    blank(60),
    makeTable(
      ["Screen", "Wireframe Intent", "Built State"],
      [
        ["Dashboard",            "At-a-glance KPIs + model & market context",        "6 KPI cards, SHAP chart, propensity donut, market charts"],
        ["Advisor Intelligence", "Searchable data explorer for advisors & products", "Paginated 500-advisor table + 52 product cards"],
        ["Propensity Engine",    "Model transparency & performance",                 "ROC-AUC/F1/precision/recall, lift curve, SHAP, feedback dist."],
        ["AI Agent",             "Show the autonomous decision loop",                "Per-advisor perceive→reason→decide→act→reflect traces + action mix"],
        ["Pitch Studio",         "Browse & inspect generated pitches",               "Tier-filtered pitch cards + full pitch modal with SHAP narrative"],
        ["Sales Performance",    "Pilot analytics & rep leaderboard",                "Daily conversion chart, rep table, product conversion rates"],
        ["Pipeline Runner",      "One-click operational control",                    "Live SSE-streamed full-pipeline execution"],
      ],
      [2300, 3500, 3920]
    ),
    blank(60),
    callout("Live Demo",
      "Run  python main.py  then  uvicorn ui.app:app --port 8000  and open http://localhost:8000. The MVP demo recording link should be inserted here before submission.",
      C.lblue, C.navy),

    // ── 23. APPENDIX ─────────────────────────────────────────────────
    pgBreak(),
    h1("23.  Appendix"),
    h2("Appendix A — Glossary"),
    blank(60),
    makeTable(
      ["Term", "Definition"],
      [
        ["AUM",             "Assets Under Management — total market value of assets a financial advisor manages on behalf of clients"],
        ["FA",              "Financial Advisor — licensed individual who provides financial planning and investment management services"],
        ["SHAP",            "SHapley Additive exPlanations — game-theoretic method for explaining individual ML model predictions"],
        ["LIME",            "Local Interpretable Model-Agnostic Explanations — alternative per-prediction interpretability method"],
        ["Propensity Score","Probability (0–1) that a given advisor will sell a given product in the current sprint cycle"],
        ["ROC-AUC",         "Area Under the Receiver Operating Characteristic Curve — primary model discrimination metric"],
        ["Lift",            "Ratio of model conversion rate to random baseline conversion rate at a given score percentile"],
        ["KS Test",         "Kolmogorov-Smirnov Test — non-parametric statistical test for detecting feature distribution drift"],
        ["LLM",             "Large Language Model — AI model (Anthropic Claude) used for natural language pitch generation"],
        ["CRM",             "Customer Relationship Management system — Salesforce in this implementation"],
        ["FINRA",           "Financial Industry Regulatory Authority — US regulator governing broker-dealer communications"],
        ["SOC 2",           "Service Organisation Control 2 — security and availability trust services criteria audit"],
        ["SSE",             "Server-Sent Events — one-way HTTP stream used to push live pipeline logs to the dashboard UI"],
      ],
      [2000, 7720]
    ),
    blank(80),
    h2("Appendix B — Module Reference"),
    blank(60),
    makeTable(
      ["Module", "Layer", "File Path", "Responsibility"],
      [
        ["ConfigManager",              "L1", "src/layer1_foundations/config_manager.py",     "YAML config + .env injection + validation"],
        ["DataGovernancePolicy",       "L1", "src/layer1_foundations/governance.py",         "PII masking, retention policies, purpose validation"],
        ["SyntheticDataGenerator",     "L2", "src/layer2_data/synthetic_data_generator.py",  "Generate all realistic synthetic datasets"],
        ["DataNormalizer",             "L2", "src/layer2_data/data_normalizer.py",            "Unified schema + cross-feature join (26,000 rows)"],
        ["DataQualityMonitor",         "L2", "src/layer2_data/quality_monitor.py",            "25 automated data quality checks"],
        ["FeatureEngineer",            "L3", "src/layer3_models/feature_engineer.py",         "34-feature ML matrix + interaction terms"],
        ["PropensityModel",            "L3", "src/layer3_models/propensity_model.py",         "XGBoost + Platt calibration + 5-fold CV"],
        ["ProductRecommendationModel", "L3", "src/layer3_models/recommendation_model.py",     "Top-K products with diversification constraint"],
        ["ModelInterpretability",      "L3", "src/layer3_models/interpretability.py",         "SHAP TreeExplainer + natural-language narratives"],
        ["ModelMetricsReporter",       "L3", "src/layer3_models/model_metrics.py",            "ROC-AUC, AP, lift curves, score distribution"],
        ["SalesAgent",                 "L4", "src/layer4_agent/sales_agent.py",               "Autonomous agent: perceive→reason→decide→act→reflect + tool use"],
        ["PitchGenerator",             "L4", "src/layer4_agent/pitch_generator.py",           "LLM pitch engine (mock + live Claude API)"],
        ["PromptTemplates",            "L4", "src/layer4_agent/prompt_templates.py",          "3 persona-aware pitch templates"],
        ["SalesforceClient",           "L4", "src/layer4_agent/salesforce_client.py",         "Mock / live Salesforce REST integration"],
        ["FeedbackHandler",            "L4", "src/layer4_agent/feedback_handler.py",          "Thumbs + Likert score collection"],
        ["PilotRunner",                "L5", "src/layer5_improvement/pilot_runner.py",        "10-rep × 30-day pilot simulation"],
        ["FeedbackLoopAnalyzer",       "L5", "src/layer5_improvement/feedback_loop.py",       "Retraining signals + SHAP quality analysis"],
        ["ModelRetrainer",             "L5", "src/layer5_improvement/retrainer.py",           "KS drift detection + data augmentation"],
      ],
      [2800, 600, 3600, 2720]
    ),
  ];
}

// ── part divider banner ───────────────────────────────────────────────
function partBanner(tag, title) {
  return [
    blank(200),
    new Table({
      width: { size: CW, type: WidthType.DXA },
      columnWidths: [CW],
      rows: [new TableRow({ children: [new TableCell({
        width: { size: CW, type: WidthType.DXA },
        margins: pad(220, 220, 280, 280),
        shading: { fill: C.navy, type: ShadingType.CLEAR },
        borders: allBdr(C.navy, 0),
        children: [
          new Paragraph({ alignment: AlignmentType.CENTER,
            children: [new TextRun({ text: tag, bold: true, font: "Calibri", size: 22, color: C.lblue, allCaps: true })],
            spacing: { before: 0, after: 100 } }),
          new Paragraph({ alignment: AlignmentType.CENTER,
            children: [new TextRun({ text: title, bold: true, font: "Calibri", size: 36, color: C.white })],
            spacing: { before: 0, after: 0 } }),
        ],
      })] })],
    }),
    pgBreak(),
  ];
}

// ── layer description helper ──────────────────────────────────────────
function layerDesc(title, badge, desc) {
  return [
    new Table({
      width: { size: CW, type: WidthType.DXA },
      columnWidths: [CW],
      rows: [new TableRow({ children: [new TableCell({
        width: { size: CW, type: WidthType.DXA },
        margins: pad(100, 100, 160, 160),
        shading: { fill: C.navy, type: ShadingType.CLEAR },
        borders: allBdr(C.navy, 0),
        children: [new Paragraph({
          children: [
            new TextRun({ text: title + "  ", bold: true, font: "Calibri", size: 21, color: C.white }),
            new TextRun({ text: badge, font: "Calibri", size: 18, color: C.lblue, italics: true }),
          ],
          spacing: { before: 0, after: 0 },
        })],
      })] })],
    }),
    new Table({
      width: { size: CW, type: WidthType.DXA },
      columnWidths: [CW],
      rows: [new TableRow({ children: [new TableCell({
        width: { size: CW, type: WidthType.DXA },
        margins: pad(100, 100, 160, 160),
        shading: { fill: C.silver, type: ShadingType.CLEAR },
        borders: { top: noBdr(), bottom: bdr(C.border, 2), left: bdr(C.blue, 8), right: noBdr() },
        children: [new Paragraph({
          children: [new TextRun({ text: desc, font: "Calibri", size: 19, color: C.black })],
          spacing: { before: 0, after: 0, line: 276 },
        })],
      })] })],
    }),
    blank(100),
  ];
}

// ── header / footer ───────────────────────────────────────────────────
function makeHeader() {
  return new Header({
    children: [new Paragraph({
      children: [
        new TextRun({ text: "ChampInvestors LLP  ", bold: true, font: "Calibri", size: 18, color: C.navy }),
        new TextRun({ text: "|  AI-Powered Sales Intelligence Loop PRD", font: "Calibri", size: 18, color: "64748B" }),
      ],
      border: { bottom: bdr(C.blue, 6) },
      spacing: { before: 0, after: 120 },
    })],
  });
}

function makeFooter() {
  return new Footer({
    children: [new Paragraph({
      border: { top: bdr(C.border, 4) },
      spacing: { before: 120, after: 0 },
      children: [
        new TextRun({ text: "Confidential  |  Version 1.0  |  June 2026", font: "Calibri", size: 16, color: "94A3B8" }),
        new TextRun({ text: "     Page ", font: "Calibri", size: 16, color: "94A3B8" }),
        new TextRun({ children: [PageNumber.CURRENT], font: "Calibri", size: 16, color: "94A3B8" }),
        new TextRun({ text: " of ", font: "Calibri", size: 16, color: "94A3B8" }),
        new TextRun({ children: [PageNumber.TOTAL_PAGES], font: "Calibri", size: 16, color: "94A3B8" }),
      ],
      alignment: AlignmentType.CENTER,
    })],
  });
}

// ══════════════════════════════════════════════════════════════════════
//  ASSEMBLE DOCUMENT
// ══════════════════════════════════════════════════════════════════════
const doc = new Document({
  numbering: NUMBERING,
  styles: {
    default: { document: { run: { font: "Calibri", size: 20 } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
        run:       { size: 28, bold: true, font: "Calibri", color: C.navy },
        paragraph: { spacing: { before: 360, after: 120 }, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
        run:       { size: 24, bold: true, font: "Calibri", color: C.mblue },
        paragraph: { spacing: { before: 240, after: 80 }, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true,
        run:       { size: 22, bold: true, font: "Calibri", color: C.blue },
        paragraph: { spacing: { before: 160, after: 60 }, outlineLevel: 2 } },
    ],
  },
  sections: [
    // ── Cover page (no header/footer) ─────────────────────────────────
    {
      properties: {
        page: { size: { width: PW, height: PH }, margin: { top: MARG, right: MARG, bottom: MARG, left: MARG } },
      },
      children: coverPage(),
    },
    // ── Main content (with header/footer) ────────────────────────────
    {
      properties: {
        page: { size: { width: PW, height: PH }, margin: { top: 1080, right: MARG, bottom: 1080, left: MARG } },
      },
      headers: { default: makeHeader() },
      footers: { default: makeFooter() },
      children: buildBody(),
    },
  ],
});

Packer.toBuffer(doc).then(buf => {
  const out = path.join(__dirname, "ChampInvestors_PRD.docx");
  fs.writeFileSync(out, buf);
  console.log("✓ PRD written to:", out, "(" + (buf.length / 1024).toFixed(0) + " KB)");
}).catch(err => { console.error("Error:", err); process.exit(1); });
