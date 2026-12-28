import zipfile

import pytest
from lxml import etree

from smt2uni import encoding as enc
from smt2uni.docx import TO_SAMBHOTA, TO_UNICODE, W, convert_docx

Q = "{%s}" % W
DOC = '<w:document xmlns:w="%s"><w:body>%s</w:body></w:document>'
STYLES = ('<w:styles xmlns:w="%s"><w:docDefaults><w:rPrDefault><w:rPr><w:sz w:val="21"/><w:szCs w:val="24"/>'
          '</w:rPr></w:rPrDefault></w:docDefaults><w:style w:type="paragraph" w:styleId="S"><w:rPr>'
          '<w:rFonts w:ascii="Dedris-a" w:hAnsi="Dedris-a"/><w:sz w:val="50"/></w:rPr></w:style></w:styles>') % W


def run(font, text, extra=""):
    return (f'<w:r><w:rPr><w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:eastAsia="宋体"/>{extra}</w:rPr>'
            f'<w:t xml:space="preserve">{text}</w:t></w:r>')


def convert(tmp_path, body, mode):
    src, dst = tmp_path / "a.docx", tmp_path / "b.docx"
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("word/document.xml", DOC % (W, body))
        z.writestr("word/styles.xml", STYLES)
    result = convert_docx(src, dst, mode)
    if not dst.exists():
        return result, []
    root = etree.fromstring(zipfile.ZipFile(dst).read("word/document.xml"))
    out = []
    for r in root.iter(Q + "r"):
        get = lambda n: (lambda e: e.get(Q + "val") if e is not None else None)(r.find(f"{Q}rPr/{Q}{n}"))
        font = r.find(f"{Q}rPr/{Q}rFonts")
        out.append(("".join(t.text or "" for t in r.iter(Q + "t")), font.get(Q + "ascii") if font is not None else None,
                    get("sz"), get("szCs"), get("color")))
    return result, out


def encode(text):
    return [enc.to_sambhota(m[0]) for m in enc.CLUSTER.finditer(text)]


def decode(codes):
    out = ""
    for font, ch in (c for cl in codes for c in cl):
        out += enc.to_unicode(enc.font_group("Dedris-" + font), ch)
    return "".join(enc.normalize(m[0]) for m in enc.CLUSTER.finditer(out))


def test_every_dedris_glyph_round_trips():
    bad = []
    for group in list("abcdefg") + ["vowa", "syma"]:
        for code in enc.TABLE[group]:
            for suffix in ("", "1", "2", "3") if len(group) == 1 else ("",):
                text = enc.to_unicode((group, suffix), chr(code))
                if text is None or enc.MARKS_ONLY.match(text):
                    continue
                back = decode(encode(text)) if all(encode(text)) else None
                if back != text:
                    bad.append((group + suffix, chr(code), text, back))
    assert not bad


@pytest.mark.parametrize("text", [
    "བཀྲ་ཤིས་བདེ་ལེགས།", "སངས་རྒྱས་ཆོས་དང་ཚོགས་ཀྱི་མཆོག་རྣམས་ལ། །", "༄༅། །ཨོཾ་ཨཱཿཧཱུྃ་བཛྲ་གུ་རུ་པདྨ་སིདྡྷི་ཧཱུྃ༔",
    "༡༢༣༤༥༦༧༨༩༠", "ཀྲྀཥྞ་ཤཱནྟིཾ་མཻ་ཏྲཱི་ཀཽ་ཤི་ཀ"])
def test_text_round_trip(text):
    codes = encode(text.replace(" ", ""))
    assert all(codes)
    assert decode(codes) == text.replace(" ", "")


def test_known_encoding():
    # ཆོས་ = Dedris-a "(" + vowa "R" + Dedris-a "?-"
    assert encode("ཆོས་") == [[("a", "("), ("vowa", "R")], [("a", "?")], [("a", "-")]]
    assert enc.to_unicode(("a", "1"), "$") == "གུ"
    assert enc.to_unicode(("esama", ""), "\uf0a0") == "སྐ"
    assert enc.font_group("DEDRIS-VOWA") == ("vowa", "") and enc.font_group("Dedris") is None


def test_to_unicode_keeps_size_and_color(tmp_path):
    fmt = '<w:color w:val="FF0000"/><w:sz w:val="44"/><w:szCs w:val="20"/>'
    body = ("<w:p>" + run("Dedris-a", "(", fmt) + run("Dedris-vowa", "R", fmt) + run("Dedris-a", "?-", fmt)
            + run("Dedris-a", "漢 !", '<w:color w:val="00FF00"/>') + run("Arial", "abc") + "</w:p>")
    result, runs = convert(tmp_path, body, TO_UNICODE)
    assert runs[0] == ("ཆོས་", "Microsoft Himalaya", "44", "44", "FF0000")
    assert runs[1][:2] == ("漢", "Dedris-a")
    assert runs[2] == ("ཀ", "Microsoft Himalaya", "21", "21", "00FF00")
    assert runs[3][:2] == ("abc", "Arial")
    assert not result.unmapped


def test_style_inherited_font(tmp_path):
    body = '<w:p><w:pPr><w:pStyle w:val="S"/></w:pPr><w:r><w:t>!-</w:t></w:r></w:p>'
    _, runs = convert(tmp_path, body, TO_UNICODE)
    assert runs == [("ཀ་", "Microsoft Himalaya", "50", "50", None)]


def test_to_sambhota_uses_displayed_size(tmp_path):
    fmt = '<w:color w:val="0000FF"/><w:sz w:val="20"/><w:szCs w:val="36"/>'
    _, runs = convert(tmp_path, "<w:p>" + run("Microsoft Himalaya", "ཆོས། abc", fmt) + "</w:p>", TO_SAMBHOTA)
    assert [r[:2] for r in runs] == [("(", "Dedris-a"), ("R", "Dedris-vowa"), ("?", "Dedris-a"), (", ", "Dedris-vowa"),
                                     ("abc", "Microsoft Himalaya")]
    assert all(r[2:] == ("36", "36", "0000FF") for r in runs[:4])
    assert runs[4][2:] == ("20", "36", "0000FF")


def test_unmapped_is_kept_and_reported(tmp_path):
    result, runs = convert(tmp_path, "<w:p>" + run("X", "ཀ་ཧྐྵྨླྭྱ") + "</w:p>", TO_SAMBHOTA)
    assert runs[-1][:2] == ("ཧྐྵྨླྭྱ", "X") and result.unmapped


def test_nothing_to_convert_writes_no_file(tmp_path):
    result, runs = convert(tmp_path, "<w:p>" + run("Arial", "abc") + "</w:p>", TO_UNICODE)
    assert result.converted == 0 and runs == []


def test_progress_moves_inside_one_long_paragraph(tmp_path):
    src, seen = tmp_path / "a.docx", []
    with zipfile.ZipFile(src, "w") as z:
        z.writestr("word/document.xml", DOC % (W, "<w:p>" + run("Dedris-a", "!") * 3000 + "</w:p>"))
    convert_docx(src, tmp_path / "b.docx", TO_UNICODE, seen.append)
    assert len(seen) > 8 and seen == sorted(seen) and seen[-1] <= 1


def test_damaged_docx_is_an_error(tmp_path):
    from smt2uni.doc import kind_of
    bad = tmp_path / "x.docx"
    bad.write_text("bad")
    with pytest.raises(ValueError):
        kind_of(bad)


def test_zero_width_break_after_tsheg(tmp_path):
    # Dedris-a 的空格是零寬換行點；Dedris-vowa 的才是真正的空格
    body = "<w:p>" + run("Dedris-a", "!- #-") + run("Dedris-vowa", ", ,") + "</w:p>"
    _, runs = convert(tmp_path, body, TO_UNICODE)
    assert [r[0] for r in runs] == ["ཀ་ཁ་། །"]
    _, runs = convert(tmp_path, "<w:p>" + run("X", "ཀ་ཁ་། །") + "</w:p>", TO_SAMBHOTA)
    assert [r[:2] for r in runs] == [("!- #-", "Dedris-a"), (", ,", "Dedris-vowa")]
