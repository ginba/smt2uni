// Convert the Tibetan inside a docx: only the text and font change; font size, colour and other formatting stay.
// Line-by-line port of smt2uni/docx.py (lxml → the browser's built-in DOM); results must match.
import * as enc from "./encoding.js";

export const UNICODE_FONT = "Microsoft Himalaya";
export const SAMBHOTA_FONT = "Dedris";

export const TO_UNICODE = "to_unicode";
export const TO_SAMBHOTA = "to_sambhota";

const W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main";
const W_STRICT = "http://purl.oclc.org/ooxml/wordprocessingml/main";
const XML_NS = "http://www.w3.org/XML/1998/namespace";
const XMLNS_NS = "http://www.w3.org/2000/xmlns/";
const BARRIER = "￼";

// Order of rPr child elements in the spec; new elements must respect it, or Word reports the file as damaged
const ORDER = ("rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss " +
  "imprint noProof snapToGrid vanish webHidden color spacing w kern position sz szCs " +
  "highlight u effect bdr shd fitText vertAlign rtl cs em lang eastAsianLayout " +
  "specVanish oMath").split(" ");
const SLOTS = ["ascii", "hAnsi", "eastAsia", "cs"];

/** A message for the user: only the key is stored; the language is chosen at display time. */
export class Problem extends Error {
  constructor(key, args = {}) { super(key); this.key = key; this.args = args; }
}

export class Result {
  constructor() {
    this.converted = 0;          // number of characters whose encoding was changed
    this.unmapped = new Map();   // characters with no mapping, left unchanged → count
  }
  addUnmapped(key, n = 1) { this.unmapped.set(key, (this.unmapped.get(key) || 0) + n); }
}

const serializer = new XMLSerializer();
const tostring = (el) => serializer.serializeToString(el);

// ── small DOM helpers replicating lxml behaviour ──────────────────────

/** lxml element.find("a/b"): direct child path only. */
function find(el, ns, path) {
  let cur = el;
  for (const name of path.split("/")) {
    if (!cur) return null;
    let hit = null;
    for (let c = cur.firstElementChild; c; c = c.nextElementSibling) {
      if (c.localName === name && c.namespaceURI === ns) { hit = c; break; }
    }
    cur = hit;
  }
  return cur;
}
const get = (el, ns, name) => (el.hasAttributeNS(ns, name) ? el.getAttributeNS(ns, name) : null);
/** lxml root.iter(tag): root itself and all descendants in document order. */
function iter(root, ns, name) {
  const out = [];
  if (root.localName === name && root.namespaceURI === ns) out.push(root);
  for (const e of root.getElementsByTagNameNS(ns, name)) out.push(e);  // no spread: large documents overflow the stack
  return out;
}
/** lxml iterates child elements, comments and processing instructions, but not text. */
const kids = (el) => Array.from(el.childNodes).filter((n) => n.nodeType !== 3 && n.nodeType !== 4);
/** lxml getprevious(): previous sibling that is not text */
function previous(el) {
  let p = el.previousSibling;
  while (p && (p.nodeType === 3 || p.nodeType === 4)) p = p.previousSibling;
  return p;
}
/** tag comparison: a string (local name) for text pieces, a Node for other content */
const tagOf = (n) => (n.nodeType === 1 ? `{${n.namespaceURI}}${n.localName}` : `#${n.nodeType}`);

// ── styles ───────────────────────────────────────────

/** Work out the font and size actually in effect for a piece of text (including style inheritance). */
class Styles {
  constructor(root, ns) {
    this.ns = ns;
    this.styles = new Map();
    this.defaultPar = null;
    this.docDefault = {};
    this.cache = new Map();
    this.runs = new Map();
    if (!root) return;
    const rpr = find(root, ns, "docDefaults/rPrDefault/rPr");
    this.docDefault = this.props(rpr);
    for (const st of iter(root, ns, "style")) {
      const sid = get(st, ns, "styleId");
      const based = find(st, ns, "basedOn");
      this.styles.set(sid, [based ? get(based, ns, "val") : null, this.props(find(st, ns, "rPr"))]);
      if (get(st, ns, "type") === "paragraph" && ["1", "true", "on"].includes(get(st, ns, "default"))) {
        this.defaultPar = sid;
      }
    }
  }

  props(rpr) {
    const out = {};
    if (!rpr) return out;
    const ns = this.ns;
    const fonts = find(rpr, ns, "rFonts");
    if (fonts) {
      for (const slot of SLOTS) {
        const theme = slot === "cs" ? "cstheme" : slot + "Theme";
        if (get(fonts, ns, theme)) out[slot] = "";      // theme font, never Sambhota
        else if (get(fonts, ns, slot)) out[slot] = get(fonts, ns, slot);
      }
      if (get(fonts, ns, "hint")) out.hint = get(fonts, ns, "hint");
    }
    for (const name of ["sz", "szCs"]) {
      const el = find(rpr, ns, name);
      if (el) out[name] = get(el, ns, "val");
    }
    for (const name of ["b", "bCs", "i", "iCs"]) {
      const el = find(rpr, ns, name);
      if (el) out[name] = !["0", "false", "off"].includes(get(el, ns, "val"));
    }
    return out;
  }

  chain(sid) {
    const layers = [], seen = new Set();
    while (this.styles.has(sid) && !seen.has(sid)) {
      seen.add(sid);
      const [based, props] = this.styles.get(sid);
      sid = based;
      layers.push(props);
    }
    const out = {};
    for (const props of layers.reverse()) Object.assign(out, props);
    return out;
  }

  effective(parStyle, rpr) {
    const raw = rpr ? tostring(rpr) : "";
    const runKey = JSON.stringify([parStyle, raw]);
    if (this.runs.has(runKey)) return this.runs.get(runKey);
    let charStyle = null;
    if (rpr) {
      const el = find(rpr, this.ns, "rStyle");
      charStyle = el ? get(el, this.ns, "val") : null;
    }
    const key = JSON.stringify([parStyle, charStyle]);
    if (!this.cache.has(key)) {
      const base = { ...this.docDefault };
      Object.assign(base, this.chain(parStyle || this.defaultPar));
      Object.assign(base, this.chain(charStyle));
      this.cache.set(key, base);
    }
    const eff = { ...this.cache.get(key), ...this.props(rpr), raw };
    this.runs.set(runKey, eff);
    return eff;
  }
}

const isTibetan = (ch) => ch >= "ༀ" && ch <= "࿿";

// ── conversion (shared by documents and the paste box) ──────────────────────
// items: [[run index, character | ["sym", text] | null, tag]]; runs: [[run, rpr, eff]]
// returns [[run index, text, font (null = unchanged), tag]]

/** If this character is shown in a Sambhota font, return its font group; otherwise null. */
export function fontFor(ch, eff) {
  const n = ch.codePointAt(0);
  if (n < 0x80) return enc.fontGroup(eff.ascii);
  if ((n >= 0x2E80 && n < 0xE000) || n > 0xF0FF) return null; // Chinese etc. are never touched
  if (eff.hint === "eastAsia") return enc.fontGroup(eff.eastAsia);
  return enc.fontGroup(eff.hAnsi || eff.ascii);
}

export function convertToUnicode(runs, items, result) {
  const out = [];
  let changed = false;
  let group = null;
  for (const [idx, ch, tag] of items) {
    if (ch === null) { out.push([idx, null, null, tag]); continue; }
    let text;
    if (Array.isArray(ch)) {
      text = ch[1];
    } else {
      group = fontFor(ch, runs[idx][2]);
      if (group === null) { out.push([idx, ch, null, tag]); continue; }
      if (isTibetan(ch)) {            // already Unicode, only the font name is still Sambhota
        text = ch;
      } else {
        text = enc.toUnicode(group, ch);
        if (text === null) {
          const code = enc.charCode(ch);
          if (ch.codePointAt(0) < 0x100 || (code !== null && enc.TABLE[group[0]].has(code))) {
            result.addUnmapped(`${runs[idx][2].ascii ?? "None"} ${ch}`);
          }
          out.push([idx, ch, null, tag]);
          continue;
        }
      }
    }
    changed = true;
    result.converted += 1;
    const prev = out.length ? out[out.length - 1] : null;
    if (!text || (ch === " " && prev && prev[1] === enc.TSHEG && "cdefg".includes(group[0]))) continue;
    if (enc.MARKS_ONLY.test(text) && prev && prev[1] && enc.CLUSTER_END.test(prev[1])) {
      prev[2] = UNICODE_FONT;
      prev[1] = enc.normalize(prev[1] + text);   // a vowel joins the letter before it, across runs too
    } else {
      out.push([idx, text, UNICODE_FONT, tag]);
    }
  }
  return changed ? out : null;
}

export function convertToSambhota(runs, items, result) {
  // One character per code point; anything outside the BMP gets a placeholder of length 1 so positions match Python
  const text = items.map(([, ch]) => (ch === null || Array.isArray(ch) ? BARRIER
    : ch.length > 1 ? "�" : ch)).join("");
  const out = [];
  let changed = false, pos = 0;
  while (pos < text.length) {
    const [idx, ch, tag] = items[pos];
    enc.CLUSTER.lastIndex = pos;
    const m = enc.CLUSTER.exec(text);
    if (m) {
      const end = pos + m[0].length;
      const codes = enc.toSambhota(m[0]);
      if (codes === null) {
        result.addUnmapped(m[0]);
        for (const [i, c, t] of items.slice(pos, end)) out.push([i, c, null, t]);
      } else {
        changed = true;
        result.converted += Array.from(m[0]).length;
        for (const [font, c] of codes) out.push([idx, c, `${SAMBHOTA_FONT}-${font}`, tag]);
        // Sambhota breaks lines at a zero-width space after the tsheg; not before a shad or a space
        if (m[0] === enc.TSHEG && !["", " ", "།", "༎", BARRIER].includes(text.slice(end, end + 1))) {
          out.push([idx, " ", `${SAMBHOTA_FONT}-a`, tag]);
        }
      }
      pos = end;
      continue;
    }
    const prev = out.length ? out[out.length - 1] : null;
    if (ch === " " && prev && prev[2]) {
      out.push([idx, " ", `${SAMBHOTA_FONT}-vowa`, tag]);   // the space with real width is in vowa
    } else {
      out.push([idx, ch, null, tag]);
    }
    pos += 1;
  }
  return changed ? out : null;
}

// ── one XML part ─────────────────────────────────────────

class Part {
  constructor(root, styles, mode, result) {
    Object.assign(this, { root, styles, mode, result });
    this.ns = styles.ns;
    this.doc = root.ownerDocument;
    this.prefix = root.lookupPrefix(this.ns) ?? root.prefix;
    this.formats = new Map();
    this.ticks = 0;
    this.progress = null;
  }

  el(name) {
    return this.doc.createElementNS(this.ns, this.prefix ? `${this.prefix}:${name}` : name);
  }
  set(el, name, value) {
    el.setAttributeNS(this.ns, this.prefix ? `${this.prefix}:${name}` : name, value);
  }
  isT(n) { return n.nodeType === 1 && n.namespaceURI === this.ns && (n.localName === "t" || n.localName === "delText"); }

  tick() {
    // each run counts once when read and once when written, so very long paragraphs still report progress
    this.ticks += 1;
    if (this.progress && this.ticks % 500 === 0) this.progress(Math.min(this.ticks / this.total, 1));
  }

  // ---------- reading ----------
  read(par) {
    const ns = this.ns;
    const runs = [], items = [];
    const ppr = find(par, ns, "pPr");
    const el = ppr ? find(ppr, ns, "pStyle") : null;
    const parStyle = el ? get(el, ns, "val") : null;
    for (const run of par.getElementsByTagNameNS(ns, "r")) {
      let anc = run.parentNode;
      while (anc !== par && !(anc.localName === "p" && anc.namespaceURI === ns)) anc = anc.parentNode;
      if (anc !== par) continue;           // paragraphs inside text boxes are handled separately
      this.tick();
      const rpr = find(run, ns, "rPr");
      const eff = this.styles.effective(parStyle, rpr);
      const idx = runs.length;
      runs.push([run, rpr, eff]);
      for (const child of kids(run)) {
        if (child === rpr) continue;
        if (this.isT(child)) {
          for (const ch of child.textContent) items.push([idx, ch, child.localName]);
        } else if (child.nodeType === 1 && child.namespaceURI === ns && child.localName === "sym") {
          items.push(this.readSym(idx, child));
        } else {
          items.push([idx, null, child]);
        }
      }
    }
    return [runs, items];
  }

  readSym(idx, child) {
    const group = enc.fontGroup(get(child, this.ns, "font"));
    if (group && this.mode === TO_UNICODE) {
      const text = enc.toUnicode(group, String.fromCodePoint(parseInt(get(child, this.ns, "char"), 16)));
      if (text) return [idx, ["sym", text], "t"];
    }
    return [idx, null, child];
  }

  // ---------- writing ----------
  put(rpr, name, attrs) {
    let el = find(rpr, this.ns, name);
    if (!el) {
      el = this.el(name);
      const later = new Set([...ORDER.slice(ORDER.indexOf(name) + 1), "rPrChange"]);
      const at = kids(rpr).find((c) => c.nodeType === 1 && c.namespaceURI === this.ns && later.has(c.localName));
      rpr.insertBefore(el, at || null);
    }
    for (const [key, value] of Object.entries(attrs)) this.set(el, key, value);
    return el;
  }

  /**
   * Copy the original formatting and swap the font; make the two sets of size and bold/italic
   * (normal and complex script) agree. Word shows Unicode Tibetan with szCs/bCs/iCs and Sambhota
   * with sz/b/i; if they differ, the size changes after conversion.
   */
  styled(rpr, eff, font) {
    const key = JSON.stringify([eff.raw, eff.sz, eff.szCs, eff.b, eff.bCs, eff.i, eff.iCs, font]);
    if (!this.formats.has(key)) {
      const made = this.makeFormat(rpr, eff, font);
      this.formats.set(key, [made, tostring(made)]);
    }
    const [made, sig] = this.formats.get(key);
    return [made.cloneNode(true), sig];
  }

  makeFormat(rpr, eff, font) {
    const made = rpr ? rpr.cloneNode(true) : this.el("rPr");
    const old = find(made, this.ns, "rFonts");
    if (old) made.removeChild(old);
    this.put(made, "rFonts", Object.fromEntries(SLOTS.map((s) => [s, font])));
    const toUni = this.mode === TO_UNICODE;
    const size = eff[toUni ? "sz" : "szCs"] || "20";
    this.put(made, "sz", { val: size });
    this.put(made, "szCs", { val: size });
    for (const [a, b] of [["b", "bCs"], ["i", "iCs"]]) {
      const on = eff[toUni ? a : b] ?? false;
      if (on || eff[a] || eff[b]) {
        for (const name of [a, b]) this.put(made, name, { val: on ? "1" : "0" });
      }
    }
    if (toUni) this.put(made, "lang", { bidi: "bo-CN" });
    return made;
  }

  newRunLike(run) {
    const made = this.doc.createElementNS(run.namespaceURI, run.tagName);
    for (const a of run.attributes) {
      if (a.namespaceURI === XMLNS_NS) continue;   // lxml attrib does not include namespace declarations
      made.setAttributeNS(a.namespaceURI, a.name, a.value);
    }
    return made;
  }

  write(runs, out) {
    const byRun = new Map();
    for (const item of out) {
      if (!byRun.has(item[0])) byRun.set(item[0], []);
      byRun.get(item[0]).push(item);
    }
    let last = null;   // previous Tibetan-only run: [element, format, t element, texts], to merge adjacent text with the same format
    const merged = [];
    runs.forEach(([run, rpr, eff], idx) => {
      this.tick();
      const pieces = byRun.get(idx) || [];
      if (!pieces.some((p) => p[2])) {
        // runs with nothing converted stay as they are; a run emptied because its vowel moved to the previous letter is deleted
        if (!pieces.length && kids(run).some((c) => this.isT(c) && c.textContent)) run.parentNode.removeChild(run);
        else last = null;
        return;
      }
      const newRuns = [];
      let i = 0;
      while (i < pieces.length) {
        const font = pieces[i][2];
        let j = i;
        while (j < pieces.length && pieces[j][2] === font) j++;
        const made = this.newRunLike(run);
        let sig = null, fmt;
        if (font) [fmt, sig] = this.styled(rpr, eff, font);
        else fmt = rpr ? rpr.cloneNode(true) : null;
        if (fmt) made.appendChild(fmt);
        const textOnly = this.fill(made, pieces.slice(i, j));
        newRuns.push([made, textOnly ? sig : null]);
        i = j;
      }
      let prev = previous(run);
      for (const [made, sig] of newRuns) {
        if (sig && last && prev === last[0] && last[1] === sig && tagOf(made.lastChild) === tagOf(last[2])) {
          last[3].push(made.lastChild.textContent);
          continue;
        }
        run.parentNode.insertBefore(made, run);
        prev = made;
        last = sig ? [made, sig, made.lastChild, [made.lastChild.textContent]] : null;
        if (last) merged.push(last);
      }
      run.parentNode.removeChild(run);
    });
    for (const [, , el, texts] of merged) el.textContent = texts.join("");
  }

  fill(run, pieces) {
    let textOnly = true, el = null;
    for (const [, text, , tag] of pieces) {
      if (text === null) {
        run.appendChild(tag);
        textOnly = false;
        el = null;
        continue;
      }
      if (el === null || el.localName !== tag) {
        textOnly = textOnly && el === null;
        el = this.el(tag);
        run.appendChild(el);
        el.textContent = "";
        el.setAttributeNS(XML_NS, "xml:space", "preserve");
      }
      el.textContent += text;
    }
    return textOnly;
  }

  run(progress = null) {
    const convert = this.mode === TO_UNICODE ? convertToUnicode : convertToSambhota;
    this.progress = progress;
    this.total = 2 * iter(this.root, this.ns, "r").length || 1;
    for (const par of iter(this.root, this.ns, "p")) {
      const [runs, items] = this.read(par);
      const out = items.length ? convert(runs, items, this.result) : null;
      if (out) this.write(runs, out);
      else this.ticks += runs.length;
    }
  }
}

// ── the whole file ─────────────────────────────────────────

const OLE = [0xd0, 0xcf, 0x11, 0xe0];
const ascii = (s) => Uint8Array.from(s, (c) => c.charCodeAt(0));

function indexOf(bytes, pattern, start = 0, end = bytes.length) {
  const first = pattern[0];
  const last = Math.min(end, bytes.length) - pattern.length;
  outer: for (let i = bytes.indexOf(first, start); i !== -1 && i <= last; i = bytes.indexOf(first, i + 1)) {
    for (let k = 1; k < pattern.length; k++) if (bytes[i + k] !== pattern[k]) continue outer;
    return i;
  }
  return -1;
}
const contains = (bytes, s, end) => indexOf(bytes, typeof s === "string" ? ascii(s) : s, 0, end) !== -1;

/** Check the format from the content (the extension sometimes doesn't match); same as kind_of in doc.py. */
export function kindOf(bytes, name) {
  if (bytes[0] === 0x50 && bytes[1] === 0x4b) return "docx";
  if (OLE.every((b, i) => bytes[i] === b)) {
    const utf16 = Uint8Array.from([..."EncryptedPackage"].flatMap((c) => [c.charCodeAt(0), 0]));
    if (contains(bytes, utf16)) throw new Problem("password");
  } else if (name.toLowerCase().endsWith(".docx")) {
    throw new Problem("damaged");
  }
  return "doc";   // a real .doc, or RTF/HTML with a .doc extension
}

function parse(bytes) {
  const doc = new DOMParser().parseFromString(new TextDecoder().decode(bytes), "application/xml");
  // On a parse error the browser inserts a <parsererror> element (XHTML namespace) instead of throwing
  if (doc.getElementsByTagNameNS("http://www.w3.org/1999/xhtml", "parsererror").length) {
    throw new Problem("damaged");
  }
  return doc;
}

const DECLARATION = "<?xml version='1.0' encoding='UTF-8' standalone='yes'?>\n";

/**
 * Convert a docx. bytes: Uint8Array. Returns { result, output }; output is null when there is nothing to
 * convert (Python writes no file then).
 * JSZip must be loaded (global window.JSZip).
 */
export async function convertDocx(bytes, mode, progress = null) {
  const result = new Result();
  let zin;
  try {
    zin = await JSZip.loadAsync(bytes);
  } catch {
    throw new Problem("damaged");
  }
  const names = Object.keys(zin.files).filter((n) => !zin.files[n].dir &&
    n.startsWith("word/") && n.endsWith(".xml") && n.split("/").length === 2);
  if (!names.includes("word/document.xml")) throw new Problem("not_word");
  const head = await zin.file("word/document.xml").async("uint8array");
  const ns = contains(head, W_STRICT, 5000) ? W_STRICT : W;
  const stylesDoc = names.includes("word/styles.xml")
    ? parse(await zin.file("word/styles.xml").async("uint8array")) : null;
  const styles = new Styles(stylesDoc ? stylesDoc.documentElement : null, ns);
  const data = new Map();
  for (const name of names) data.set(name, name === "word/document.xml" ? head : await zin.file(name).async("uint8array"));
  const total = [...data.values()].reduce((s, d) => s + d.length, 0) || 1;
  const changed = new Map();
  let done = 0;
  for (const name of names) {
    const d = data.get(name);
    const size = d.length;
    // same condition as Python: (not styles.xml and "<w:p") or ":p>" or ":p "
    if ((name !== "word/styles.xml" && contains(d, "<w:p")) || contains(d, ":p>") || contains(d, ":p ")) {
      const doc = parse(d);
      const before = result.converted;
      const start = done;
      new Part(doc.documentElement, styles, mode, result).run(
        progress && ((f) => progress((start + f * size) / total)));
      if (result.converted !== before) changed.set(name, DECLARATION + tostring(doc.documentElement));
    }
    done += size;
  }
  if (!result.converted) return { result, output: null };
  // createFolders: false, otherwise JSZip adds folder entries such as "word/" that Python doesn't write
  for (const [name, xml] of changed) zin.file(name, xml, { createFolders: false });
  const output = await zin.generateAsync({ type: "uint8array", compression: "DEFLATE" });
  return { result, output };
}
