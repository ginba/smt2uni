"""轉換 docx 內的藏文：只換文字與字型，字號、顏色和其他格式照舊。"""
import os
import zipfile
from collections import Counter
from copy import deepcopy

from lxml import etree

from . import encoding as enc
from .lang import Problem

UNICODE_FONT = "Microsoft Himalaya"
SAMBHOTA_FONT = "Dedris"

TO_UNICODE = "to_unicode"
TO_SAMBHOTA = "to_sambhota"

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
W_STRICT = "http://purl.oclc.org/ooxml/wordprocessingml/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"
BARRIER = "\ufffc"

# rPr 子元素在規格中的次序，插入新元素時要遵守，否則 Word 會說檔案損壞
_ORDER = ("rStyle rFonts b bCs i iCs caps smallCaps strike dstrike outline shadow emboss "
          "imprint noProof snapToGrid vanish webHidden color spacing w kern position sz szCs "
          "highlight u effect bdr shd fitText vertAlign rtl cs em lang eastAsianLayout "
          "specVanish oMath").split()
_SLOTS = ("ascii", "hAnsi", "eastAsia", "cs")


class Result:
    def __init__(self):
        self.converted = 0          # 換了內碼的字元數
        self.unmapped = Counter()   # 沒有對應、保留原樣的字


class _Styles:
    """查出一段文字實際生效的字型與字號（含樣式繼承）。"""

    def __init__(self, root, ns):
        self.q = lambda tag: f"{{{ns}}}{tag}"
        self.styles, self.default_par, self.doc_default = {}, None, {}
        self.cache, self.runs = {}, {}
        if root is None:
            return
        rpr = root.find(f"{self.q('docDefaults')}/{self.q('rPrDefault')}/{self.q('rPr')}")
        self.doc_default = self.props(rpr)
        for st in root.iter(self.q("style")):
            sid = st.get(self.q("styleId"))
            based = st.find(self.q("basedOn"))
            self.styles[sid] = (based.get(self.q("val")) if based is not None else None,
                                self.props(st.find(self.q("rPr"))))
            if st.get(self.q("type")) == "paragraph" and st.get(self.q("default")) in ("1", "true", "on"):
                self.default_par = sid

    def props(self, rpr):
        out = {}
        if rpr is None:
            return out
        fonts = rpr.find(self.q("rFonts"))
        if fonts is not None:
            for slot in _SLOTS:
                theme = "cstheme" if slot == "cs" else slot + "Theme"
                if fonts.get(self.q(theme)):
                    out[slot] = ""      # 佈景主題字型，不會是桑布扎
                elif fonts.get(self.q(slot)):
                    out[slot] = fonts.get(self.q(slot))
            if fonts.get(self.q("hint")):
                out["hint"] = fonts.get(self.q("hint"))
        for name in ("sz", "szCs"):
            el = rpr.find(self.q(name))
            if el is not None:
                out[name] = el.get(self.q("val"))
        for name in ("b", "bCs", "i", "iCs"):
            el = rpr.find(self.q(name))
            if el is not None:
                out[name] = el.get(self.q("val")) not in ("0", "false", "off")
        return out

    def chain(self, sid):
        layers, seen = [], set()
        while sid in self.styles and sid not in seen:
            seen.add(sid)
            sid, props = self.styles[sid][0], self.styles[sid][1]
            layers.append(props)
        out = {}
        for props in reversed(layers):
            out.update(props)
        return out

    def effective(self, par_style, rpr):
        raw = etree.tostring(rpr) if rpr is not None else b""
        if (par_style, raw) in self.runs:
            return self.runs[par_style, raw]
        char_style = None
        if rpr is not None:
            el = rpr.find(self.q("rStyle"))
            char_style = el.get(self.q("val")) if el is not None else None
        key = (par_style, char_style)
        if key not in self.cache:
            base = dict(self.doc_default)
            base.update(self.chain(par_style or self.default_par))
            base.update(self.chain(char_style))
            self.cache[key] = base
        eff = self.runs[par_style, raw] = {**self.cache[key], **self.props(rpr), "raw": raw}
        return eff


def _is_tibetan(ch):
    return "\u0f00" <= ch <= "\u0fff"


class _Part:
    def __init__(self, root, styles, mode, result):
        self.root, self.styles, self.mode, self.result = root, styles, mode, result
        self.q = styles.q
        self.t_tags = {self.q("t"), self.q("delText")}
        self.formats = {}
        self.ticks, self.progress = 0, None

    def tick(self):
        """每個 run 讀、寫各算一次；超長段落也能持續回報進度、及時取消。"""
        self.ticks += 1
        if self.progress and self.ticks % 500 == 0:
            self.progress(min(self.ticks / self.total, 1))

    # ---------- 讀取 ----------
    def font_for(self, ch, eff):
        """這個字元若用桑布扎字型顯示，傳回字型組；否則 None。"""
        n = ord(ch)
        if n < 0x80:
            return enc.font_group(eff.get("ascii"))
        if 0x2E80 <= n < 0xE000 or n > 0xF0FF:
            return None                     # 漢字等一律不動
        if eff.get("hint") == "eastAsia":
            return enc.font_group(eff.get("eastAsia"))
        return enc.font_group(eff.get("hAnsi") or eff.get("ascii"))

    def read(self, par):
        """段落 → 字元清單 [(run 序號, 字元或 None, 元素)]，元素為非文字內容。"""
        runs, items = [], []
        q = self.q
        ppr = par.find(q("pPr"))
        el = ppr.find(q("pStyle")) if ppr is not None else None
        par_style = el.get(q("val")) if el is not None else None
        for run in par.iter(q("r")):
            anc = run.getparent()
            while anc is not par and anc.tag != q("p"):
                anc = anc.getparent()
            if anc is not par:
                continue                    # 文字方塊內的段落另外處理
            self.tick()
            rpr = run.find(q("rPr"))
            eff = self.styles.effective(par_style, rpr)
            idx = len(runs)
            runs.append((run, rpr, eff))
            for child in run:
                if child is rpr:
                    continue
                if child.tag in self.t_tags:
                    items += [(idx, ch, child.tag) for ch in child.text or ""]
                elif child.tag == q("sym"):
                    items.append(self.read_sym(idx, child))
                else:
                    items.append((idx, None, child))
        return runs, items

    def read_sym(self, idx, child):
        group = enc.font_group(child.get(self.q("font")))
        if group and self.mode == TO_UNICODE:
            text = enc.to_unicode(group, chr(int(child.get(self.q("char")), 16)))
            if text:
                return (idx, ("sym", text), self.q("t"))
        return (idx, None, child)

    # ---------- 轉換：傳回 [run 序號, 文字, 字型(None=不變), 標籤或元素] ----------
    def convert_to_unicode(self, runs, items):
        out, changed = [], False
        for idx, ch, tag in items:
            if ch is None:
                out.append([idx, None, None, tag])
                continue
            if isinstance(ch, tuple):
                text = ch[1]
            else:
                group = self.font_for(ch, runs[idx][2])
                if group is None:
                    out.append([idx, ch, None, tag])
                    continue
                if _is_tibetan(ch):         # 已是 Unicode，只是字型名仍為桑布扎
                    text = ch
                else:
                    text = enc.to_unicode(group, ch)
                    if text is None:
                        if ord(ch) < 0x100 or enc.char_code(ch) in enc.TABLE[group[0]]:
                            self.result.unmapped[f"{runs[idx][2].get('ascii')} {ch}"] += 1
                        out.append([idx, ch, None, tag])
                        continue
            changed = True
            self.result.converted += 1
            prev = out[-1] if out else None
            if not text or (ch == " " and prev and prev[1] == enc.TSHEG and group[0] in "cdefg"):
                continue
            if enc.MARKS_ONLY.match(text) and prev and prev[1] and enc.CLUSTER_END.search(prev[1]):
                prev[2] = UNICODE_FONT
                prev[1] = enc.normalize(prev[1] + text)   # 元音併入前面的字，跨 run 也一樣
            else:
                out.append([idx, text, UNICODE_FONT, tag])
        return out if changed else None

    def convert_to_sambhota(self, runs, items):
        text = "".join(BARRIER if ch is None or isinstance(ch, tuple) else ch for _, ch, _ in items)
        out, changed, pos = [], False, 0
        while pos < len(text):
            idx, ch, tag = items[pos]
            m = enc.CLUSTER.match(text, pos)
            if m:
                codes = enc.to_sambhota(m[0])
                if codes is None:
                    self.result.unmapped[m[0]] += 1
                    out += [[i, c, None, t] for i, c, t in items[pos:m.end()]]
                else:
                    changed = True
                    self.result.converted += len(m[0])
                    out += [[idx, c, f"{SAMBHOTA_FONT}-{font}", tag] for font, c in codes]
                    # 桑布扎靠音節點後的零寬空格換行；垂符或空格之前不加
                    if m[0] == enc.TSHEG and text[m.end():m.end() + 1] not in ("", " ", "\u0f0d", "\u0f0e", BARRIER):
                        out.append([idx, " ", f"{SAMBHOTA_FONT}-a", tag])
                pos = m.end()
                continue
            prev = out[-1] if out else None
            if ch == " " and prev and prev[2]:
                out.append([idx, " ", f"{SAMBHOTA_FONT}-vowa", tag])   # 有寬度的空格在 vowa
            else:
                out.append([idx, ch, None, tag])
            pos += 1
        return out if changed else None

    # ---------- 寫回 ----------
    def put(self, rpr, name, **attrs):
        el = rpr.find(self.q(name))
        if el is None:
            el = etree.Element(self.q(name))
            later = {self.q(n) for n in _ORDER[_ORDER.index(name) + 1:]} | {self.q("rPrChange")}
            at = next((i for i, c in enumerate(rpr) if c.tag in later), len(rpr))
            rpr.insert(at, el)
        for key, value in attrs.items():
            el.set(self.q(key), value)
        return el

    def styled(self, rpr, eff, font):
        """複製原格式並換字型；讓一般與複雜文種兩套字號、粗斜體一致。

        Word 用 szCs／bCs／iCs 顯示 Unicode 藏文，用 sz／b／i 顯示桑布扎，
        不同步的話轉換後字號就會變。
        """
        key = (eff["raw"], eff.get("sz"), eff.get("szCs"), *(eff.get(n) for n in ("b", "bCs", "i", "iCs")), font)
        if key not in self.formats:
            new = self.make_format(rpr, eff, font)
            self.formats[key] = (new, etree.tostring(new))
        new, sig = self.formats[key]
        return deepcopy(new), sig

    def make_format(self, rpr, eff, font):
        new = deepcopy(rpr) if rpr is not None else etree.Element(self.q("rPr"))
        old = new.find(self.q("rFonts"))
        if old is not None:
            new.remove(old)
        self.put(new, "rFonts", **{slot: font for slot in _SLOTS})
        to_uni = self.mode == TO_UNICODE
        size = eff.get("sz" if to_uni else "szCs") or "20"
        self.put(new, "sz", val=size)
        self.put(new, "szCs", val=size)
        for a, b in (("b", "bCs"), ("i", "iCs")):
            on = eff.get(a if to_uni else b, False)
            if on or eff.get(a) or eff.get(b):
                for name in (a, b):
                    self.put(new, name, val="1" if on else "0")
        if to_uni:
            self.put(new, "lang", bidi="bo-CN")
        return new

    def write(self, runs, out):
        by_run = {}
        for item in out:
            by_run.setdefault(item[0], []).append(item)
        last = None     # 上一個只含藏文的 run：(元素, 格式)，用來合併相同格式的相鄰文字
        merged = []
        for idx, (run, rpr, eff) in enumerate(runs):
            self.tick()
            pieces = by_run.get(idx, [])
            if not any(p[2] for p in pieces):
                # 沒有轉換的 run 保持原樣；元音已併到前一字而變空的 run 要刪掉
                if not pieces and any(c.tag in self.t_tags and c.text for c in run):
                    run.getparent().remove(run)
                else:
                    last = None
                continue
            new_runs, i = [], 0
            while i < len(pieces):
                font = pieces[i][2]
                j = i
                while j < len(pieces) and pieces[j][2] == font:
                    j += 1
                new = etree.Element(run.tag, run.attrib)
                sig = None
                if font:
                    fmt, sig = self.styled(rpr, eff, font)
                else:
                    fmt = deepcopy(rpr)
                if fmt is not None:
                    new.append(fmt)
                text_only = self.fill(new, pieces[i:j])
                new_runs.append((new, sig if text_only else None))
                i = j
            prev = run.getprevious()
            for new, sig in new_runs:
                if sig and last and prev is last[0] and last[1] == sig and new[-1].tag == last[2].tag:
                    last[3].append(new[-1].text)
                    continue
                run.addprevious(new)
                prev = new
                last = (new, sig, new[-1], [new[-1].text]) if sig else None
                if last:
                    merged.append(last)
            run.getparent().remove(run)
        for _, _, el, texts in merged:
            el.text = "".join(texts)

    def fill(self, run, pieces):
        text_only, el = True, None
        for _, text, _, tag in pieces:
            if text is None:
                run.append(tag)
                text_only, el = False, None
                continue
            if el is None or el.tag != tag:
                text_only = text_only and el is None
                el = etree.SubElement(run, tag)
                el.text = ""
                el.set(XML_SPACE, "preserve")
            el.text += text
        return text_only

    def run(self, progress=None):
        convert = self.convert_to_unicode if self.mode == TO_UNICODE else self.convert_to_sambhota
        self.progress = progress
        self.total = 2 * sum(1 for _ in self.root.iter(self.q("r"))) or 1
        for par in list(self.root.iter(self.q("p"))):
            runs, items = self.read(par)
            out = convert(runs, items) if items else None
            if out:
                self.write(runs, out)
            else:
                self.ticks += len(runs)


def convert_docx(src, dst, mode, progress=None):
    """轉換 src 到 dst。沒有需要轉換的文字時不會產生 dst。"""
    result = Result()
    parser = etree.XMLParser(resolve_entities=False, huge_tree=True, no_network=True)
    with zipfile.ZipFile(src) as zin:
        names = [n for n in zin.namelist() if n.startswith("word/") and n.endswith(".xml") and n.count("/") == 1]
        if "word/document.xml" not in names:
            raise Problem("not_word")
        head = zin.read("word/document.xml")
        ns = W_STRICT if W_STRICT.encode() in head[:5000] else W
        styles_root = etree.fromstring(zin.read("word/styles.xml"), parser) if "word/styles.xml" in names else None
        styles = _Styles(styles_root, ns)
        total = sum(zin.getinfo(n).file_size for n in names) or 1
        changed, done = {}, 0
        for name in names:
            size = zin.getinfo(name).file_size
            data = head if name == "word/document.xml" else zin.read(name)
            if name != "word/styles.xml" and b"<w:p" in data or b":p>" in data or b":p " in data:
                root = etree.fromstring(data, parser)
                before = result.converted
                start = done
                _Part(root, styles, mode, result).run(
                    progress and (lambda f: progress((start + f * size) / total)))
                if result.converted != before:
                    changed[name] = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
            done += size
        if not result.converted:
            return result
        tmp = f"{dst}.part"
        try:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
                for info in zin.infolist():
                    zout.writestr(info, changed.get(info.filename) or zin.read(info.filename),
                                  compress_type=zipfile.ZIP_DEFLATED)
            os.replace(tmp, dst)
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    return result
