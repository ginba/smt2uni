"""桑布扎字型碼與 Unicode 藏文的對照。

支援的桑布扎字型：
  Dedris / Ededris / Drutsa / Khamdris（各 30 個字型檔：a～g、a1～g3、vowa、syma）
  Sama～Samc / Esama～Esamc（舊版，只支援轉成 Unicode）

字型名後面的 1、2、3 表示同一個疊字另外帶 ུ、ཱ、ཱུ。
"""
import re
from pathlib import Path

BELOW = {"": "", "1": "\u0f74", "2": "\u0f71", "3": "\u0f71\u0f74"}
TSHEG = "\u0f0b"

_FONT_RE = re.compile(
    r"^@?(?:(?:e?dedris|drutsa|khamdris)-(?:([a-g])([123]?)|(vowa)|(syma?))|e?(sam[abc]))$", re.I)

MARKS = "\u0f35\u0f37\u0f39\u0f71-\u0f7e\u0f80-\u0f84\u0f86\u0f87\u0f8d-\u0fbc"
MARKS_ONLY = re.compile(f"^[{MARKS}]+$")
CLUSTER_END = re.compile(f"[\u0f40-\u0f6c\u0f88-\u0f8c{MARKS}]$")
CLUSTER = re.compile(
    "\u0f04\u0f05\u0f05|\u0f04\u0f05|\u0f01\u0f83|\u0f68\u0f71\u0f7f"
    f"|[\u0f00\u0f40-\u0f6c\u0f88-\u0f8c][{MARKS}]*|[\u0f00-\u0fff]")

# 疊字後的符號次序：下加元音 → 上加元音 → 止音符 → 鼻音等 → 下方記號
_RANK = {0x0F39: 0, 0x0F71: 1, 0x0F74: 2, 0x0F72: 3, 0x0F80: 3, 0x0F7A: 3, 0x0F7B: 3,
         0x0F7C: 3, 0x0F7D: 3, 0x0F84: 4, 0x0F7E: 5, 0x0F82: 5, 0x0F83: 5,
         0x0F35: 6, 0x0F37: 6}

# 預組字先拆開，兩種寫法才能對到同一個字
_DECOMPOSE = {
    0x0F00: "ཨོཾ", 0x0F0C: TSHEG, 0x0F0E: "\u0f0d\u0f0d",
    0x0F43: "\u0f42\u0fb7", 0x0F4D: "\u0f4c\u0fb7", 0x0F52: "\u0f51\u0fb7",
    0x0F57: "\u0f56\u0fb7", 0x0F5C: "\u0f5b\u0fb7", 0x0F69: "\u0f40\u0fb5",
    0x0F73: "\u0f71\u0f72", 0x0F75: "\u0f71\u0f74", 0x0F76: "\u0fb2\u0f80",
    0x0F77: "\u0fb2\u0f71\u0f80", 0x0F78: "\u0fb3\u0f80", 0x0F79: "\u0fb3\u0f71\u0f80",
    0x0F81: "\u0f71\u0f80", 0x0F93: "\u0f92\u0fb7", 0x0F9D: "\u0f9c\u0fb7",
    0x0FA2: "\u0fa1\u0fb7", 0x0FA7: "\u0fa6\u0fb7", 0x0FAC: "\u0fab\u0fb7",
    0x0FB9: "\u0f90\u0fb5",
}
_LOOSE = str.maketrans({0x0F6A: "\u0f62", 0x0FBA: "\u0fad", 0x0FBB: "\u0fb1", 0x0FBC: "\u0fb2"})
_TALL_TOP = set("ཙཚཛ")  # 右上角有小旗的字母，上加元音要用偏窄的一套


def font_group(name):
    """字型名 → (字型組, 尾碼)；不是桑布扎字型時傳回 None。"""
    m = _FONT_RE.match(name.strip()) if name else None
    if not m:
        return None
    if m[1]:
        return m[1].lower(), m[2]
    if m[3]:
        return "vowa", ""
    if m[4]:
        return "syma", ""
    return "e" + m[5].lower(), ""


def _load():
    table = {}
    text = (Path(__file__).parent / "table.tsv").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line and not line.startswith("#"):
            group, code, value = line.split("\t")
            table.setdefault(group, {})[int(code)] = value
    return table


TABLE = _load()


def normalize(cluster):
    """把一個疊字的符號排成標準次序（下加字母維持原次序）。"""
    s = cluster.translate(_DECOMPOSE)
    i = len(s)
    while i > 0 and ord(s[i - 1]) in _RANK:
        i -= 1
    return s[:i] + "".join(sorted(s[i:], key=lambda c: _RANK[ord(c)]))


def char_code(ch):
    """文件裡的字元 → 字型碼（0～255）；不可能是字型碼時傳回 None。"""
    n = ord(ch)
    if 0xF000 <= n <= 0xF0FF:  # 符號字型在 Word 裡的存法
        return n - 0xF000
    if n < 0x100:
        return n
    try:
        return ch.encode("cp1252")[0]
    except UnicodeEncodeError:
        return None


def to_unicode(group, ch):
    """一個桑布扎字元 → Unicode；沒有對應時傳回 None，不該留下的傳回空字串。"""
    code = char_code(ch)
    if ch == " " and group[0] in ("a", "b"):
        return ""       # 這兩組字型的空格幾乎零寬，只是音節點後的換行點，不是真正的空格
    if code in (0x20, 0xA0) and not (code == 0xA0 and group[0].startswith("esam")):
        return " "
    if code is None:
        return None
    value = TABLE[group[0]].get(code)
    if value and group[1] and value != TSHEG:
        if value.endswith("\u0f0d"):
            return None
        value = normalize(value + BELOW[group[1]])
    return value


def _build_reverse():
    whole, stack, vowel = {}, {}, {}
    for group in "abcdefg":
        for code, value in TABLE[group].items():
            if value == TSHEG and group != "a":
                continue
            if value.endswith("\u0f0d"):
                continue
            for suffix, below in BELOW.items():
                if value == TSHEG and suffix:
                    continue
                stack.setdefault(value + below, (group + suffix, chr(code)))
    for group in ("vowa", "syma"):
        for code, value in TABLE[group].items():
            item = (group, chr(code))
            if MARKS_ONLY.match(value):
                vowel.setdefault(value, []).append(item)
            elif value != TSHEG:    # 音節點一律用 a 字型裡的
                whole.setdefault(value, item)
    # ཪ/ར、ྺ/ྭ 等只有字形之別：沒有完全相同的疊字時，用另一種寫法代替
    loose = {}
    for key, item in stack.items():
        loose.setdefault(key.translate(_LOOSE), item)
    return whole, stack, loose, vowel


WHOLE, STACK, LOOSE, VOWEL = _build_reverse()
_BRACKETS = {"\u0f3c": ("syma", "("), "\u0f3d": ("syma", ")")}


def _pick(mark, narrow, deep):
    items = VOWEL[mark]
    if mark in "\u0f35\u0f37":
        return items[1 if deep else 0]
    if mark in "\u0f7e\u0f83":
        return items[-1]
    if mark == "\u0f84":
        return items[0]
    return items[1 if narrow and len(items) > 1 else 0]


def to_sambhota(cluster):
    """一個 Unicode 疊字 → [(字型尾名, 字元), …]；字型裡沒有這個字時傳回 None。"""
    s = normalize(cluster)
    if s == "\u0f0d\u0f0d":
        return [WHOLE["\u0f0d"]] * 2
    if s in _BRACKETS:
        return [_BRACKETS[s]]
    if s in WHOLE:
        return [WHOLE[s]]
    end = len(s)
    while end > 0:
        head = STACK.get(s[:end]) or WHOLE.get(s[:end]) or LOOSE.get(s[:end].translate(_LOOSE))
        if head:
            break
        end -= 1
    else:
        return None
    out, rest = [head], s[end:]
    narrow = s[0] in _TALL_TOP
    deep = "\u0f74" in s and any("\u0f90" <= c <= "\u0fbc" for c in s)
    while rest:
        for n in (2, 1):
            if rest[:n] in VOWEL:
                out.append(_pick(rest[:n], narrow, deep))
                rest = rest[n:]
                break
        else:
            return None
    return out
