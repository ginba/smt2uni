"""介面文字：中文、英文、藏文。所有給使用者看的文字都放在這裡。"""
import json
import os
import sys
from pathlib import Path

LANGUAGES = {"zh": "中文", "en": "English", "bo": "བོད་ཡིག"}      # 選單上的名稱
DEFAULT = "zh"

TEXTS = {
    "title": {
        "zh": "藏文桑布扎與 Unicode 互轉",
        "en": "Tibetan Sambhota ⇄ Unicode Converter",
        "bo": "བོད་ཡིག་སམ་བྷོ་ཊ་དང་ཡུ་ནི་ཀོཌ་ཕན་ཚུན་བརྗེ་སྒྱུར།"},
    "word_files": {
        "zh": "Word 文件",
        "en": "Word documents",
        "bo": "Word ཡིག་ཆ།"},
    "pick_file": {
        "zh": "選擇文件",
        "en": "Choose Files",
        "bo": "ཡིག་ཆ་འདེམས།"},
    "pick_folder": {
        "zh": "選擇文件夾",
        "en": "Choose Folder",
        "bo": "ཡིག་སྣོད་འདེམས།"},
    "to_unicode": {
        "zh": "桑布扎轉成 Unicode",
        "en": "Sambhota to Unicode",
        "bo": "སམ་བྷོ་ཊ་ནས་ཡུ་ནི་ཀོཌ་ལ།"},
    "to_sambhota": {
        "zh": "Unicode 轉成桑布扎",
        "en": "Unicode to Sambhota",
        "bo": "ཡུ་ནི་ཀོཌ་ནས་སམ་བྷོ་ཊ་ལ།"},
    "start": {
        "zh": "開始",
        "en": "Start",
        "bo": "འགོ་འཛུགས།"},
    "close": {
        "zh": "關閉",
        "en": "Close",
        "bo": "ཁ་རྒྱག"},
    # 狀態列
    "ready": {
        "zh": "請選擇文件或文件夾",
        "en": "Choose files or a folder",
        "bo": "ཡིག་ཆའམ་ཡིག་སྣོད་ཅིག་འདེམས་རོགས།"},
    "converting": {
        "zh": "正在轉換（{n}/{total}）{name}",
        "en": "Converting ({n}/{total}) {name}",
        "bo": "བརྗེ་སྒྱུར་བྱེད་བཞིན་པ། ({n}/{total}) {name}"},
    "reading": {
        "zh": "正在讀取（{n}/{total}）{name}",
        "en": "Reading ({n}/{total}) {name}",
        "bo": "ཀློག་བཞིན་པ། ({n}/{total}) {name}"},
    "reading_time": {
        "zh": "正在讀取（{n}/{total}）{name}，已用 {time}",
        "en": "Reading ({n}/{total}) {name}, {time} elapsed",
        "bo": "ཀློག་བཞིན་པ། ({n}/{total}) {name} འགོར་བའི་དུས་ཚོད། {time}"},
    "stopping": {
        "zh": "正在停止……",
        "en": "Stopping…",
        "bo": "མཚམས་འཇོག་བཞིན་པ།"},
    "interrupted": {
        "zh": "轉換中斷：{why}",
        "en": "Conversion stopped: {why}",
        "bo": "བརྗེ་སྒྱུར་བར་མཚམས་ཆད་སོང་། {why}"},
    "done": {
        "zh": "完成 {n} 個",
        "en": "Converted: {n}",
        "bo": "ལེགས་གྲུབ། {n}"},
    "skipped": {
        "zh": "無需轉換 {n} 個",
        "en": "Nothing to convert: {n}",
        "bo": "བརྗེ་སྒྱུར་མི་དགོས་པ། {n}"},
    "failed": {
        "zh": "失敗 {n} 個",
        "en": "Failed: {n}",
        "bo": "མ་གྲུབ་པ། {n}"},
    "comma": {
        "zh": "，",
        "en": ", ",
        "bo": "  "},
    # 對話框
    "confirm_stop": {
        "zh": "正在轉換，要停止並關閉嗎？\n已完成的文件會保留。",
        "en": "A conversion is running. Stop and close?\nFiles already converted will be kept.",
        "bo": "བརྗེ་སྒྱུར་བྱེད་བཞིན་ཡོད། མཚམས་བཞག་ནས་ཁ་རྒྱག་གམ།\nབརྗེ་སྒྱུར་ཚར་བའི་ཡིག་ཆ་རྣམས་ཉར་ངེས།"},
    "failed_list": {
        "zh": "以下文件沒有轉換：",
        "en": "These files were not converted:",
        "bo": "གཤམ་གྱི་ཡིག་ཆ་རྣམས་བརྗེ་སྒྱུར་བྱེད་མ་ཐུབ།"},
    "failed_item": {
        "zh": "{name}：{why}",
        "en": "{name}: {why}",
        "bo": "{name}: {why}"},
    "unmapped": {
        "zh": "有 {n} 處沒有對應的字，已保留原樣：",
        "en": "Characters with no equivalent, left unchanged ({n}):",
        "bo": "ཡིག་འབྲུ་ {n} ལ་ཆ་མཚུངས་མ་རྙེད་པས་སྔར་བཞིན་བཞག་ཡོད།"},
    "basic": {
        "zh": "有 {n} 個 .doc 是用系統內建工具讀取，頁首頁尾、腳註、圖片等可能遺失。\n"
              "安裝 LibreOffice 後再轉換，就能完整保留。",
        "en": "Read with the basic system tool: {n} .doc file(s). Headers, footers, footnotes and images may be missing.\n"
              "Install LibreOffice and convert again to keep everything.",
        "bo": ".doc ཡིག་ཆ་ {n} ནི་མ་ལག་ནང་གི་ལག་ཆས་ཀྱིས་བཀླགས་པས། ཤོག་ངོའི་མགོ་མཇུག་དང་། ཞབས་མཆན། པར་རིས་སོགས་ཆད་སྲིད།\n"
              "LibreOffice སྒྲིག་འཇུག་བྱས་རྗེས་ཡང་བསྐྱར་བརྗེ་སྒྱུར་བྱས་ན་ཆ་ཚང་ཉར་ཐུབ།"},
    # 錯誤
    "need_path": {
        "zh": "請先選擇文件或文件夾",
        "en": "Please choose files or a folder first",
        "bo": "སྔོན་ལ་ཡིག་ཆའམ་ཡིག་སྣོད་ཅིག་འདེམས་རོགས།"},
    "no_files": {
        "zh": "文件夾裡沒有 doc 或 docx 文件",
        "en": "No doc or docx files in this folder",
        "bo": "ཡིག་སྣོད་ནང་ doc དང་ docx ཡིག་ཆ་མི་འདུག"},
    "not_found": {
        "zh": "找不到：{path}",
        "en": "Not found: {path}",
        "bo": "མ་རྙེད། {path}"},
    "not_word_name": {
        "zh": "不是 doc 或 docx：{name}",
        "en": "Not a doc or docx file: {name}",
        "bo": "doc དང་ docx ཡིག་ཆ་མིན། {name}"},
    "not_word": {
        "zh": "這不是 Word 文件",
        "en": "This is not a Word document",
        "bo": "འདི་ Word ཡིག་ཆ་མིན།"},
    "password": {
        "zh": "文件有密碼，請先在 Word 取消密碼",
        "en": "The file is password-protected; remove the password in Word first",
        "bo": "ཡིག་ཆར་གསང་ཨང་འདུག སྔོན་ལ་ Word ནང་གསང་ཨང་མེད་པར་བཟོ་རོགས།"},
    "damaged": {
        "zh": "文件已損壞，不是有效的 docx",
        "en": "The file is damaged and is not a valid docx",
        "bo": "ཡིག་ཆ་སྐྱོན་ཤོར་འདུག docx ཡང་དག་ཅིག་མིན།"},
    "no_reader": {
        "zh": "無法讀取 .doc：請安裝 LibreOffice（Windows 也可用 Word 或 WPS），或先另存為 docx",
        "en": "Cannot read .doc: install LibreOffice (on Windows, Word or WPS also works), or save it as docx first",
        "bo": ".doc ཀློག་མི་ཐུབ། LibreOffice སྒྲིག་འཇུག་བྱེད་རོགས། (Windows ཐོག་ Word དང་ WPS ཀྱང་ཆོག) "
              "ཡང་ན་སྔོན་ལ་ docx ལ་ཉར་རོགས།"},
}


class Problem(ValueError):
    """給使用者看的錯誤：只記錄是哪一句，顯示時才決定語言。"""

    def __init__(self, key, **args):
        super().__init__(key)
        self.key, self.args_ = key, args

    def __str__(self):
        return text(DEFAULT, self.key, **self.args_)


def text(lang, key, **args):
    args = {k: text(lang, v.key, **v.args_) if isinstance(v, Problem) else v for k, v in args.items()}
    return TEXTS[key][lang].format(**args)


def _settings_file():
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData/Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library/Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "smt2uni" / "settings.json"


def load_language():
    try:
        lang = json.loads(_settings_file().read_text(encoding="utf-8"))["language"]
        return lang if lang in LANGUAGES else DEFAULT
    except (OSError, ValueError, KeyError, TypeError):
        return DEFAULT


def save_language(lang):
    try:
        file = _settings_file()
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(json.dumps({"language": lang}), encoding="utf-8")
    except OSError:
        pass        # 記不住也不影響使用
