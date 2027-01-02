// Mapping between Sambhota font codes and Unicode Tibetan. Line-by-line port of smt2uni/encoding.py; results must match.
//
// Supported Sambhota fonts:
//   Dedris / Ededris / Drutsa / Khamdris (30 font files each: a–g, a1–g3, vowa, syma)
//   Sama–Samc / Esama–Esamc (older versions, conversion to Unicode only)
// A trailing 1, 2 or 3 on a font name means the same stack with an added ུ, ཱ or ཱུ.
//
// Note: Python indexes strings by code point, JS by UTF-16 unit. Tibetan is all in the BMP, so the regexes
// below behave the same; callers split text into code points first (Array.from).

export const BELOW = { "": "", "1": "ུ", "2": "ཱ", "3": "ཱུ" };
export const TSHEG = "་";

const FONT_RE = /^@?(?:(?:e?dedris|drutsa|khamdris)-(?:([a-g])([123]?)|(vowa)|(syma?))|e?(sam[abc]))$/i;

const MARKS = "ཱ༹༵༷-ཾྀ-྄྆྇ྍ-ྼ";
export const MARKS_ONLY = new RegExp(`^[${MARKS}]+$`);
export const CLUSTER_END = new RegExp(`[ཀ-ཬྈ-ྌ${MARKS}]$`);
// sticky (y): like Python re.match(text, pos), matches only at pos
export const CLUSTER = new RegExp(
  "༄༅༅|༄༅|༁ྃ|ཨཱཿ" +
  `|[ༀཀ-ཬྈ-ྌ][${MARKS}]*|[ༀ-࿿]`, "y");

// Order of marks after a stack: subscript vowel → superscript vowel → virama → nasals etc. → marks below
const RANK = new Map([[0x0F39, 0], [0x0F71, 1], [0x0F74, 2], [0x0F72, 3], [0x0F80, 3], [0x0F7A, 3], [0x0F7B, 3],
  [0x0F7C, 3], [0x0F7D, 3], [0x0F84, 4], [0x0F7E, 5], [0x0F82, 5], [0x0F83, 5],
  [0x0F35, 6], [0x0F37, 6]]);

// Decompose precomposed characters first, so both spellings map to the same stack
const DECOMPOSE = new Map([
  [0x0F00, "ཨོཾ"], [0x0F0C, TSHEG], [0x0F0E, "།།"],
  [0x0F43, "གྷ"], [0x0F4D, "ཌྷ"], [0x0F52, "དྷ"],
  [0x0F57, "བྷ"], [0x0F5C, "ཛྷ"], [0x0F69, "ཀྵ"],
  [0x0F73, "ཱི"], [0x0F75, "ཱུ"], [0x0F76, "ྲྀ"],
  [0x0F77, "ྲཱྀ"], [0x0F78, "ླྀ"], [0x0F79, "ླཱྀ"],
  [0x0F81, "ཱྀ"], [0x0F93, "ྒྷ"], [0x0F9D, "ྜྷ"],
  [0x0FA2, "ྡྷ"], [0x0FA7, "ྦྷ"], [0x0FAC, "ྫྷ"],
  [0x0FB9, "ྐྵ"],
]);
const LOOSE_MAP = new Map([[0x0F6A, "ར"], [0x0FBA, "ྭ"], [0x0FBB, "ྱ"], [0x0FBC, "ྲ"]]);
const TALL_TOP = new Set("ཙཚཛ"); // letters with a small flag at the top right take the narrower set of vowels above

/** Python str.translate */
function translate(s, map) {
  let out = "";
  for (const ch of s) {
    const v = map.get(ch.codePointAt(0));
    out += v === undefined ? ch : v;
  }
  return out;
}

/** Font name → [font group, suffix]; null for non-Sambhota fonts. */
export function fontGroup(name) {
  const m = name ? FONT_RE.exec(name.trim()) : null;
  if (!m) return null;
  if (m[1]) return [m[1].toLowerCase(), m[2]];
  if (m[3]) return ["vowa", ""];
  if (m[4]) return ["syma", ""];
  return ["e" + m[5].toLowerCase(), ""];
}

export let TABLE = null;
let WHOLE, STACK, LOOSE, VOWEL;

/** Load table.tsv (same file as the Python version) and build the reverse table. */
export function loadTable(text) {
  const table = {};
  for (const line of text.split(/\r\n|\r|\n/)) {
    if (line && !line.startsWith("#")) {
      const [group, code, value] = line.split("\t");
      (table[group] ||= new Map()).set(parseInt(code, 10), value);
    }
  }
  TABLE = table;
  [WHOLE, STACK, LOOSE, VOWEL] = buildReverse();
}

/** Put the marks of one stack into canonical order (subjoined letters keep their order). */
export function normalize(cluster) {
  const s = Array.from(translate(cluster, DECOMPOSE));
  let i = s.length;
  while (i > 0 && RANK.has(s[i - 1].codePointAt(0))) i--;
  const tail = s.slice(i).sort((a, b) => RANK.get(a.codePointAt(0)) - RANK.get(b.codePointAt(0)));
  return s.slice(0, i).join("") + tail.join("");
}

// Characters that Python cp1252 encodes to 0x80–0x9F
const CP1252 = new Map([[0x20AC, 0x80], [0x201A, 0x82], [0x0192, 0x83], [0x201E, 0x84], [0x2026, 0x85],
  [0x2020, 0x86], [0x2021, 0x87], [0x02C6, 0x88], [0x2030, 0x89], [0x0160, 0x8A], [0x2039, 0x8B],
  [0x0152, 0x8C], [0x017D, 0x8E], [0x2018, 0x91], [0x2019, 0x92], [0x201C, 0x93], [0x201D, 0x94],
  [0x2022, 0x95], [0x2013, 0x96], [0x2014, 0x97], [0x02DC, 0x98], [0x2122, 0x99], [0x0161, 0x9A],
  [0x203A, 0x9B], [0x0153, 0x9C], [0x017E, 0x9E], [0x0178, 0x9F]]);

/** Character in the document → font code (0–255); null if it cannot be a font code. */
export function charCode(ch) {
  const n = ch.codePointAt(0);
  if (n >= 0xF000 && n <= 0xF0FF) return n - 0xF000; // how Word stores symbol fonts
  if (n < 0x100) return n;
  return CP1252.has(n) ? CP1252.get(n) : null;
}

/** One Sambhota character → Unicode; null if there is no mapping, "" if it should be dropped. */
export function toUnicode(group, ch) {
  const code = charCode(ch);
  if (ch === " " && (group[0] === "a" || group[0] === "b")) {
    return ""; // the space in these two font groups is almost zero-width: a line-break point after a tsheg, not a real space
  }
  if ((code === 0x20 || code === 0xA0) && !(code === 0xA0 && group[0].startsWith("esam"))) return " ";
  if (code === null) return null;
  const t = TABLE[group[0]];
  if (!t) throw new Error(`KeyError: '${group[0]}'`);
  let value = t.get(code);
  if (value && group[1] && value !== TSHEG) {
    if (value.endsWith("།")) return null;
    value = normalize(value + BELOW[group[1]]);
  }
  return value === undefined ? null : value;
}

function buildReverse() {
  const whole = new Map(), stack = new Map(), vowel = new Map();
  const setdefault = (m, k, v) => { if (!m.has(k)) m.set(k, v); };
  for (const group of "abcdefg") {
    for (const [code, value] of TABLE[group]) {
      if (value === TSHEG && group !== "a") continue;
      if (value.endsWith("།")) continue;
      for (const [suffix, below] of Object.entries(BELOW)) {
        if (value === TSHEG && suffix) continue;
        setdefault(stack, value + below, [group + suffix, String.fromCharCode(code)]);
      }
    }
  }
  for (const group of ["vowa", "syma"]) {
    for (const [code, value] of TABLE[group]) {
      const item = [group, String.fromCharCode(code)];
      if (MARKS_ONLY.test(value)) {
        if (!vowel.has(value)) vowel.set(value, []);
        vowel.get(value).push(item);
      } else if (value !== TSHEG) { // the tsheg always comes from the a font
        setdefault(whole, value, item);
      }
    }
  }
  // ཪ/ར, ྺ/ྭ etc. differ only in glyph shape: when there is no exact stack, use the other spelling instead
  const loose = new Map();
  for (const [key, item] of stack) setdefault(loose, translate(key, LOOSE_MAP), item);
  return [whole, stack, loose, vowel];
}

const BRACKETS = new Map([["༼", ["syma", "("]], ["༽", ["syma", ")"]]]);

function pick(mark, narrow, deep) {
  const items = VOWEL.get(mark);
  if ("༵༷".includes(mark)) return items[deep ? 1 : 0];
  if ("ཾྃ".includes(mark)) return items[items.length - 1];
  if (mark === "྄") return items[0];
  return items[narrow && items.length > 1 ? 1 : 0];
}

/** One Unicode stack → [[font suffix, character], …]; null if the font lacks this stack. */
export function toSambhota(cluster) {
  const s = normalize(cluster);
  if (s === "།།") return [WHOLE.get("།"), WHOLE.get("།")];
  if (BRACKETS.has(s)) return [BRACKETS.get(s)];
  if (WHOLE.has(s)) return [WHOLE.get(s)];
  const cps = Array.from(s);
  let end = cps.length, head = null;
  while (end > 0) {
    const part = cps.slice(0, end).join("");
    head = STACK.get(part) || WHOLE.get(part) || LOOSE.get(translate(part, LOOSE_MAP));
    if (head) break;
    end--;
  }
  if (!head) return null;
  const out = [head];
  let rest = cps.slice(end).join("");
  const narrow = TALL_TOP.has(cps[0]);
  const deep = s.includes("ུ") && cps.some((c) => c >= "ྐ" && c <= "ྼ");
  while (rest) {
    let found = false;
    for (const n of [2, 1]) {
      const m = Array.from(rest).slice(0, n).join("");
      if (VOWEL.has(m)) {
        out.push(pick(m, narrow, deep));
        rest = Array.from(rest).slice(n).join("");
        found = true;
        break;
      }
    }
    if (!found) return null;
  }
  return out;
}
