import re
import string

import pytest

from smt2uni import lang


def fields(s):
    return {name for _, name, _, _ in string.Formatter().parse(s) if name}


@pytest.mark.parametrize("key", lang.TEXTS)
def test_every_text_has_all_languages(key):
    entry = lang.TEXTS[key]
    assert set(entry) == set(lang.LANGUAGES)
    assert all(fields(s) == fields(entry["zh"]) for s in entry.values())
    if key != "comma" and key != "failed_item":
        assert re.search("[\u0f40-\u0fbc]", entry["bo"])
        assert not re.search("[\u4e00-\u9fff]", entry["en"] + entry["bo"])


def test_problem_is_shown_in_current_language():
    why = lang.Problem("not_word")
    assert lang.text("en", "failed_item", name="{a}.doc", why=why) == "{a}.doc: This is not a Word document"
    assert str(why) == lang.TEXTS["not_word"]["zh"]


def test_remember_language(tmp_path, monkeypatch):
    file = tmp_path / "x" / "settings.json"
    monkeypatch.setattr(lang, "_settings_file", lambda: file)
    assert lang.load_language() == lang.DEFAULT
    lang.save_language("bo")
    assert lang.load_language() == "bo"
    file.write_text('{"language": "??"}')
    assert lang.load_language() == lang.DEFAULT
    file.write_text("[]")
    assert lang.load_language() == lang.DEFAULT
