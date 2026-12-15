#!/usr/bin/env node
// Renders every `visual` of a questions file exactly as the voting page shows it,
// measures legibility and writes one screenshot per visual, theme and width.
//
// Usage: node check_visuals.mjs QUESTIONS.json [--playwright DIR] [--out DIR] [--sheet]
// Exit: 0 clean · 1 findings · 2 tool error · 3 no Playwright (then: no visuals).
import { createRequire } from "module";
import { spawn } from "child_process";
import fs from "fs";
import os from "os";
import path from "path";
import { fileURLToPath } from "url";

const HERE = path.dirname(fileURLToPath(import.meta.url));
const VOTE = path.join(HERE, "vote.py");
const args = process.argv.slice(2);
const opt = name => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : null; };
const questionsFile = args.find(a => a.endsWith(".json") && args[args.indexOf(a) - 1] !== "--out");
if (!questionsFile) { console.error("FEHLER: Aufruf: check_visuals.mjs FRAGEN.json [--playwright DIR] [--out DIR]"); process.exit(2); }

function findPlaywright() {
  const tried = [];
  const candidates = [opt("--playwright"), process.env.PW_DIR, process.cwd(), HERE].filter(Boolean);
  const npx = path.join(os.homedir(), ".npm/_npx");
  if (fs.existsSync(npx)) for (const d of fs.readdirSync(npx)) candidates.push(path.join(npx, d));
  for (const dir of candidates) {
    tried.push(dir);
    try {
      const req = createRequire(path.join(dir, "node_modules") + "/");
      const pw = req("playwright");
      if (fs.existsSync(pw.chromium.executablePath())) return pw;
    } catch {}
  }
  console.error("SKIP: kein Playwright mit Chromium gefunden. Ohne Prüfung keine Grafiken: Fragen-Datei ohne `visual` verwenden.");
  console.error("      Abgesucht: " + tried.slice(0, 6).join(" | ") + (tried.length > 6 ? " …" : ""));
  process.exit(3);
}

const pw = findPlaywright();
const data = JSON.parse(fs.readFileSync(questionsFile, "utf8"));
const outDir = path.resolve(opt("--out") || path.join(path.dirname(path.resolve(questionsFile)), "visual-check"));
fs.mkdirSync(outDir, { recursive: true });

// Run a private copy so drafts of the real round are never touched.
const work = fs.mkdtempSync(path.join(os.tmpdir(), "vote-check-"));
// Without `media`: its files lie next to the real questions file, not in this copy, and
// media are real footage that needs no legibility check.
const copy = JSON.parse(JSON.stringify(data));
delete copy.media;
for (const q of Array.isArray(copy.questions) ? copy.questions : []) if (q && typeof q === "object") delete q.media;
fs.writeFileSync(path.join(work, "q.json"), JSON.stringify(copy));
const server = spawn(process.env.PYTHON || (process.platform === "win32" ? "python" : "python3"), [VOTE, path.join(work, "q.json"), "--timeout", "600"]);
let out = ""; server.stdout.on("data", d => out += d); server.stderr.on("data", d => out += d);
const sleep = ms => new Promise(r => setTimeout(r, ms));
for (let i = 0; i < 60 && !/URL: (\S+)/.test(out); i++) await sleep(100);
const url = (out.match(/URL: (\S+)/) || [])[1];
if (!url) { console.error("FEHLER: Seite startet nicht:\n" + out); server.kill(); process.exit(2); }

// Runs inside each visual's document: every text box against every other shape.
function measure() {
  const findings = [];
  const r = el => el.getBoundingClientRect();
  const label = el => (el.textContent || el.getAttribute("aria-label") || el.tagName).trim().slice(0, 40);
  const inter = (a, b, pad = 0) => a.left < b.right - pad && b.left < a.right - pad && a.top < b.bottom - pad && b.top < a.bottom - pad;
  const inside = (a, b) => a.left >= b.left - 0.5 && a.right <= b.right + 0.5 && a.top >= b.top - 0.5 && a.bottom <= b.bottom + 0.5;
  const segHitsRect = (x1, y1, x2, y2, b) => {
    // Liang-Barsky clip of the segment against the text box.
    let t0 = 0, t1 = 1; const dx = x2 - x1, dy = y2 - y1;
    for (const [p, q] of [[-dx, x1 - b.left], [dx, b.right - x1], [-dy, y1 - b.top], [dy, b.bottom - y1]]) {
      if (p === 0) { if (q < 0) return false; continue; }
      const t = q / p; if (p < 0) { if (t > t1) return false; if (t > t0) t0 = t; } else { if (t < t0) return false; if (t < t1) t1 = t; }
    }
    return true;
  };
  const view = document.documentElement;
  const vw = view.clientWidth;
  for (const svg of document.querySelectorAll("svg")) {
    const sb = r(svg);
    const texts = [...svg.querySelectorAll("text")].filter(t => t.textContent.trim());
    const tb = texts.map(t => { const b = r(t); return { el: t, b: { left: b.left + 1, right: b.right - 1, top: b.top + 1, bottom: b.bottom - 1 } }; });
    for (const { el, b } of tb) {
      if (b.left < sb.left - 1 || b.right > sb.right + 1 || b.top < sb.top - 1 || b.bottom > sb.bottom + 1)
        findings.push(`Text ragt aus der Grafik: „${label(el)}“`);
    }
    for (let i = 0; i < tb.length; i++) for (let j = i + 1; j < tb.length; j++)
      if (inter(tb[i].b, tb[j].b)) findings.push(`Texte überlappen: „${label(tb[i].el)}“ und „${label(tb[j].el)}“`);
    const ctm = el => el.getScreenCTM();
    const opaque = el => { const cs = getComputedStyle(el); return cs.fill !== "none" && cs.fillOpacity === "1" && cs.opacity === "1" && !/rgba\([^)]*,\s*0\)/.test(cs.fill); };
    const boxes = [...svg.querySelectorAll("rect, circle, ellipse, polygon, path")].filter(opaque).map(el => ({ el, b: r(el) }));
    for (const shape of svg.querySelectorAll("line, polyline, path, rect, circle, ellipse, polygon")) {
      const cs = getComputedStyle(shape);
      const stroked = cs.stroke !== "none" && parseFloat(cs.strokeWidth) > 0;
      const filled = cs.fill !== "none" && cs.fillOpacity !== "0";
      const sbx = r(shape);
      for (const { el, b } of tb) {
        if (shape.tagName === "line") {
          const m = ctm(shape); if (!m) continue;
          const p = (x, y) => new DOMPoint(x, y).matrixTransform(m);
          const a = p(+shape.getAttribute("x1"), +shape.getAttribute("y1")), c = p(+shape.getAttribute("x2"), +shape.getAttribute("y2"));
          if (!segHitsRect(a.x, a.y, c.x, c.y, b)) continue;
          // Hidden if an opaque box painted after the line holds the whole text.
          const covered = boxes.some(o => (shape.compareDocumentPosition(o.el) & Node.DOCUMENT_POSITION_FOLLOWING) && inside(b, o.b));
          if (!covered) findings.push(`Linie läuft durch Text: „${label(el)}“`);
        } else if (shape.tagName === "rect") {
          if (!inter(sbx, b)) continue;
          if (inside(b, sbx)) continue;                       // label sitting in its box: fine
          if (stroked || filled) findings.push(`Text kreuzt den Rand eines Kastens: „${label(el)}“`);
        } else if (["circle", "ellipse"].includes(shape.tagName)) {
          if (inter(sbx, b)) findings.push(`Markierung liegt auf Text: „${label(el)}“`);
        } else if (stroked && inter(sbx, b) && !inside(b, sbx)) {
          findings.push(`Form kreuzt Text: „${label(el)}“`);
        }
      }
    }
    // A filled box must hold its text: text that starts inside but spills out.
  }
  if (view.scrollWidth > vw + 1) findings.push(`Inhalt breiter als der Platz (${view.scrollWidth}px statt ${vw}px)`);
  for (const t of document.querySelectorAll("td, th, p, div, span")) {
    if (t.scrollWidth > t.clientWidth + 1 && getComputedStyle(t).overflow !== "visible") findings.push(`Text abgeschnitten: „${label(t)}“`);
  }
  return [...new Set(findings)];
}

const browser = await pw.chromium.launch();
let total = 0, shots = 0;
const byVisual = [];  // per visual: its title and the four screenshots, for --sheet
try {
  for (const [width, wname] of [[1280, "breit"], [375, "schmal"]]) {
    for (const theme of ["light", "dark"]) {
      const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme: theme });
      const page = await ctx.newPage();
      await page.addInitScript(t => { try { localStorage.setItem("vote:theme", t); } catch {} }, theme);
      await page.goto(url); await page.waitForSelector("section.q"); await sleep(500);
      // Sticky header, tab bar and footer would paint over a visual taller than the window.
      await page.addStyleTag({ content: "header,nav,footer,.head,.bar{visibility:hidden!important}" });
      const frames = await page.$$("iframe.visual");
      for (const [i, handle] of frames.entries()) {
        const title = await handle.getAttribute("title");
        const frame = await handle.contentFrame();
        const findings = await frame.evaluate(measure);
        await handle.scrollIntoViewIfNeeded();
        const file = path.join(outDir, `${String(i + 1).padStart(2, "0")}_${wname}_${theme === "light" ? "hell" : "dunkel"}.png`);
        await handle.screenshot({ path: file });
        shots++;
        (byVisual[i] ||= { title, files: [] }).files.push({ file, tag: `${wname} · ${theme === "light" ? "hell" : "dunkel"}` });
        for (const f of findings) { console.log(`BEFUND ${wname}/${theme === "light" ? "hell" : "dunkel"} · ${title}: ${f}`); total++; }
      }
      await ctx.close();
    }
  }
  // One image per visual with all four variants, so a reviewer reads one file instead of four.
  if (args.includes("--sheet")) {
    const page = await (await browser.newContext({ viewport: { width: 1400, height: 600 } })).newPage();
    for (const [i, v] of byVisual.entries()) {
      const cells = v.files.map(f => `<figure><figcaption>${f.tag}</figcaption><img src="data:image/png;base64,${fs.readFileSync(f.file).toString("base64")}"></figure>`).join("");
      await page.setContent(`<style>body{margin:0;padding:12px;background:#888;font:13px sans-serif}h1{font-size:15px;margin:0 0 8px}` +
        `main{display:grid;grid-template-columns:auto auto;gap:12px;align-items:start;justify-content:start}figure{margin:0}figcaption{margin-bottom:4px}img{display:block;max-width:680px}</style>` +
        `<h1>${String(i + 1).padStart(2, "0")} · ${v.title.replace(/</g, "&lt;")}</h1><main>${cells}</main>`);
      await page.screenshot({ path: path.join(outDir, `${String(i + 1).padStart(2, "0")}_blatt.png`), fullPage: true });
    }
  }
} catch (e) {
  console.error("FEHLER: " + e.message); server.kill(); await browser.close(); process.exit(2);
}
await browser.close(); server.kill();
fs.rmSync(work, { recursive: true, force: true });
const sheets = args.includes("--sheet") ? `, je Grafik ein Sammelbild NN_blatt.png` : "";
console.log(`BILDER ${outDir} (${shots} Stück${sheets}): jedes ansehen, bevor die Seite geöffnet wird.`);
console.log(`SUMMARY grafiken=${shots / 4} befunde=${total} exit=${total ? 1 : 0}`);
process.exit(total ? 1 : 0);
