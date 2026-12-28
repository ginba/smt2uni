"""批次轉換：收集檔案、決定輸出位置、逐一處理。輸出一律為 docx，原檔不動。"""
import os
import re
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlparse

from .doc import Cancelled, doc_to_docx, kind_of
from .docx import TO_UNICODE, convert_docx
from .lang import Problem

SUFFIX = {True: "_Unicode", False: "_桑布扎"}
SEPARATOR = "; "


def parse_paths(text):
    """解析輸入框：多個路徑以分號隔開，容許引號、file:// 與從終端機拖來的跳脫字元。"""
    text = text.strip()
    if not text:
        return []
    if Path(os.path.expanduser(text)).exists():     # 檔名本身含分號
        return [Path(os.path.expanduser(text))]
    paths = []
    for part in re.split(r"[;\n]", text):
        part = part.strip().strip("\"'")
        if not part:
            continue
        if part.startswith("file://"):
            part = unquote(urlparse(part).path)
            if os.name == "nt":
                part = part.lstrip("/")
        path = Path(os.path.expanduser(part))
        if not path.exists() and os.name != "nt":
            plain = Path(os.path.expanduser(re.sub(r"\\(.)", r"\1", part)))
            path = plain if plain.exists() else path
        paths.append(path)
    return paths


def _is_word(path):
    return path.suffix.lower() in (".doc", ".docx") and not path.name.startswith(("~$", "."))


def collect(paths, mode):
    """傳回 [(來源, 輸出資料夾, 輸出主檔名)]。

    選文件：輸出在原檔旁，檔名加 _Unicode 或 _桑布扎。
    選文件夾：輸出到旁邊的「原名_Unicode」等資料夾，保留子資料夾結構。
    """
    suffix, jobs, seen = SUFFIX[mode == TO_UNICODE], [], set()
    for path in paths:
        path = path.absolute()
        if path.is_dir():
            out_root = path.parent / (path.name + suffix)
            for src in sorted(p for p in path.rglob("*") if p.is_file() and _is_word(p)):
                if src not in seen:
                    seen.add(src)
                    jobs.append((src, out_root / src.parent.relative_to(path), src.stem))
        elif not path.exists():
            raise Problem("not_found", path=path)
        elif not _is_word(path):
            raise Problem("not_word_name", name=path.name)
        elif path not in seen:
            seen.add(path)
            jobs.append((path, path.parent, path.stem + suffix))
    return jobs


def _free_name(folder, stem):
    dst, n = folder / f"{stem}.docx", 2
    while dst.exists():
        dst, n = folder / f"{stem} ({n}).docx", n + 1
    return dst


class Summary:
    def __init__(self):
        self.done, self.skipped, self.failed = [], [], []
        self.basic = []             # 只保留基本格式的 .doc
        self.unmapped = Counter()
        self.cancelled = False


def convert_all(jobs, mode, progress, cancel):
    """progress(完成比例, 介面文字的鍵, 參數)；cancel 是 threading.Event。"""
    summary = Summary()
    for n, (src, folder, stem) in enumerate(jobs):
        label = {"n": n + 1, "total": len(jobs), "name": src.name}

        def step(fraction):
            if cancel.is_set():
                raise Cancelled
            progress((n + fraction) / len(jobs), "converting", label)

        try:
            with tempfile.TemporaryDirectory(prefix="smt2uni_", ignore_cleanup_errors=True) as tmp:
                step(0)
                source, base, basic = src, 0, False
                if kind_of(src) == "doc":
                    progress(n / len(jobs), "reading", label)
                    source, basic = doc_to_docx(src, tmp, cancel, lambda s: progress(
                        n / len(jobs), "reading_time", {**label, "time": f"{s // 60}:{s % 60:02d}"}))
                    base = 0.5
                made = not folder.exists()
                folder.mkdir(parents=True, exist_ok=True)
                dst = _free_name(folder, stem)
                result = convert_docx(source, dst, mode, lambda f: step(base + f * (1 - base)))
                if made and not result.converted:
                    folder.rmdir()
            (summary.done if result.converted else summary.skipped).append(src)
            if result.converted:
                summary.unmapped += result.unmapped
                if basic:
                    summary.basic.append(src)
        except Cancelled:
            summary.cancelled = True
            break
        except Exception as e:
            summary.failed.append((src, e if isinstance(e, Problem) else str(e) or type(e).__name__))
    return summary
