// Utilidades compartidas para generar los entregables en Word (docx-js).
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, ImageRun, Table, TableRow, TableCell, AlignmentType,
  HeadingLevel, WidthType, ShadingType, BorderStyle, LevelFormat, Footer, PageNumber,
} = require("docx");

const ROOT = path.resolve(__dirname, "..", "..");
const FIG = path.join(ROOT, "reports", "figures");
const FONT = "Calibri";
const BLUE = "1F4E79";
const PAGE_W = 12240, MARGIN = 1080; // carta, márgenes de 0.75"
const CONTENT_W = PAGE_W - 2 * MARGIN;

// texto con **negritas** y *cursivas* simples
function runs(text, opts = {}) {
  const parts = text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).filter(Boolean);
  return parts.map((p) => {
    if (p.startsWith("**")) return new TextRun({ text: p.slice(2, -2), bold: true, font: FONT, size: opts.size || 21 });
    if (p.startsWith("*") && p.endsWith("*") && p.length > 2)
      return new TextRun({ text: p.slice(1, -1), italics: true, font: FONT, size: opts.size || 21 });
    return new TextRun({ text: p, font: FONT, size: opts.size || 21, italics: opts.italics });
  });
}

const P = (text, opts = {}) => new Paragraph({
  children: runs(text, opts), spacing: { after: opts.after ?? 100, line: 264 },
  alignment: opts.align || AlignmentType.JUSTIFIED,
});
const H1 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun({ text, font: FONT })],
  spacing: { before: 200, after: 100 } });
const H2 = (text) => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun({ text, font: FONT })],
  spacing: { before: 140, after: 60 } });
const B = (text, level = 0) => new Paragraph({ numbering: { reference: "bullets", level }, children: runs(text),
  spacing: { after: 50, line: 252 } });
const N = (text) => new Paragraph({ numbering: { reference: "numbers", level: 0 }, children: runs(text),
  spacing: { after: 50, line: 252 } });

function figure(file, caption, widthIn = 6.2) {
  const p = path.join(FIG, file);
  const buf = fs.readFileSync(p);
  // dimensiones del PNG (bytes 16-23 del encabezado IHDR)
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20);
  const width = widthIn * 96, height = (width * h) / w;
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { before: 80, after: 40 },
      children: [new ImageRun({ type: "png", data: buf, transformation: { width, height } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 140 },
      children: [new TextRun({ text: caption, italics: true, size: 18, font: FONT, color: "555555" })] }),
  ];
}

const border = { style: BorderStyle.SINGLE, size: 4, color: "BFBFBF" };
const borders = { top: border, bottom: border, left: border, right: border };

function table(header, rows, widths, opts = {}) {
  const total = widths.reduce((a, b) => a + b, 0);
  const cell = (t, i, head) => new TableCell({
    borders, width: { size: widths[i], type: WidthType.DXA },
    shading: head ? { fill: "DCE6F2", type: ShadingType.CLEAR, color: "auto" } : undefined,
    margins: { top: 40, bottom: 40, left: 80, right: 80 },
    children: [new Paragraph({ alignment: (i === 0 || opts.left) ? AlignmentType.LEFT : AlignmentType.CENTER,
      children: runs(String(t), { size: opts.size || 18 }) })],
  });
  const headRow = new TableRow({ tableHeader: true,
    children: header.map((h, i) => new TableCell({
      borders, width: { size: widths[i], type: WidthType.DXA },
      shading: { fill: "DCE6F2", type: ShadingType.CLEAR, color: "auto" },
      margins: { top: 40, bottom: 40, left: 80, right: 80 },
      children: [new Paragraph({ alignment: i === 0 ? AlignmentType.LEFT : AlignmentType.CENTER,
        children: [new TextRun({ text: h, bold: true, size: opts.size || 18, font: FONT })] })],
    })) });
  const body = rows.map((r) => new TableRow({ children: r.map((t, i) => cell(t, i, false)) }));
  return [
    new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths, rows: [headRow, ...body] }),
    new Paragraph({ spacing: { after: 60 }, children: opts.caption
      ? [new TextRun({ text: opts.caption, italics: true, size: 18, font: FONT, color: "555555" })] : [] }),
  ];
}

function doc(children, title) {
  return new Document({
    creator: "Equipo Cañones", title,
    styles: {
      default: { document: { run: { font: FONT, size: 21 } } },
      paragraphStyles: [
        { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { size: 28, bold: true, font: FONT, color: BLUE }, paragraph: { spacing: { before: 200, after: 100 }, outlineLevel: 0 } },
        { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true,
          run: { size: 23, bold: true, font: FONT, color: BLUE }, paragraph: { spacing: { before: 140, after: 60 }, outlineLevel: 1 } },
      ],
    },
    numbering: { config: [
      { reference: "bullets", levels: [
        { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 540, hanging: 270 } } } },
        { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 1080, hanging: 270 } } } }] },
      { reference: "numbers", levels: [
        { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT,
          style: { paragraph: { indent: { left: 540, hanging: 300 } } } }] },
    ] },
    sections: [{
      properties: { page: { size: { width: PAGE_W, height: 15840 },
        margin: { top: MARGIN, right: MARGIN, bottom: MARGIN, left: MARGIN } } },
      footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER,
        children: [new TextRun({ text: `${title} · Equipo Cañones · `, size: 16, font: FONT, color: "777777" }),
          new TextRun({ children: [PageNumber.CURRENT], size: 16, font: FONT, color: "777777" })] })] }) },
      children,
    }],
  });
}

async function save(d, file) {
  const buf = await Packer.toBuffer(d);
  fs.writeFileSync(path.join(ROOT, "reports", file), buf);
  console.log("escrito", file);
}

module.exports = { P, H1, H2, B, N, figure, table, doc, save, runs, CONTENT_W, FONT, BLUE, TextRun, Paragraph, AlignmentType };
