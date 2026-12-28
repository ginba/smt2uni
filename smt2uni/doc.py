"""把舊版 .doc 轉成 .docx。

.doc 是封閉的二進位格式，要靠其他軟體轉存才能完整保留版面：
Windows 用 Word、WPS 或 LibreOffice；macOS 用 LibreOffice，沒有時改用系統內建的
textutil（只保留基本格式）。
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

OLE = b"\xd0\xcf\x11\xe0"


class Cancelled(Exception):
    pass


def kind_of(path):
    """看檔案內容判斷格式：副檔名有時與內容不符。"""
    with open(path, "rb") as f:
        head = f.read(4)
        if head[:2] == b"PK":
            return "docx"
        if head == OLE:
            f.seek(0)
            if "EncryptedPackage".encode("utf-16-le") in f.read():
                raise ValueError("文件有密碼，請先在 Word 取消密碼")
        elif str(path).lower().endswith(".docx"):
            raise ValueError("文件已損壞，不是有效的 docx")
    return "doc"    # 真正的 .doc，或副檔名為 .doc 的 RTF、HTML


class Watch:
    """等待外部程式時：檢查是否取消，並每秒回報已用秒數。"""

    def __init__(self, cancel=None, on_wait=None):
        self.cancel, self.on_wait, self.start, self.last = cancel, on_wait, time.monotonic(), 0

    def check(self):
        seconds = int(time.monotonic() - self.start)
        if self.on_wait and seconds != self.last:
            self.last = seconds
            self.on_wait(seconds)
        return self.cancel is not None and self.cancel.is_set()


def _run(cmd, watch, timeout, env=None):
    """執行外部程式，可中途取消。"""
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    with tempfile.TemporaryFile() as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                env={**os.environ, **(env or {})}, creationflags=flags)
        end = time.monotonic() + timeout
        while proc.poll() is None:
            stopped = watch.check()
            if stopped or time.monotonic() > end:
                proc.kill()
                proc.wait()
                if stopped:
                    raise Cancelled
                return False
            time.sleep(0.1)
        return proc.returncode == 0


def find_soffice():
    places = [shutil.which("soffice"), shutil.which("libreoffice"),
              "/Applications/LibreOffice.app/Contents/MacOS/soffice",
              os.path.expanduser("~/Applications/LibreOffice.app/Contents/MacOS/soffice")]
    for var in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432"):
        if os.environ.get(var):
            places.append(os.path.join(os.environ[var], "LibreOffice", "program", "soffice.exe"))
    return next((p for p in places if p and os.path.exists(p)), None)


def _libreoffice(src, dst, watch):
    exe = find_soffice()
    if not exe:
        return False
    # 用獨立的設定資料夾，使用者正開著 LibreOffice 時也能轉換
    profile = Path(tempfile.gettempdir(), "smt2uni_lo_profile").as_uri()
    return _run([exe, f"-env:UserInstallation={profile}", "--headless", "--norestore",
                 "--convert-to", "docx", "--outdir", str(dst.parent), str(src)],
                watch, 3600, {"PYTHONDONTWRITEBYTECODE": "1"})


_PS = r"""
$ErrorActionPreference = 'Stop'
$app = New-Object -ComObject $env:SMT_APP
try {
  $app.Visible = $false
  $app.DisplayAlerts = 0
  try { $app.AutomationSecurity = 3 } catch {}
  $doc = $app.Documents.Open($env:SMT_SRC, $false, $true, $false, 'no-password')
  $doc.SaveAs([ref]$env:SMT_DST, [ref]12)
  $doc.Close([ref]0)
} finally { $app.Quit() }
"""


def _windows_com(app):
    def convert(src, dst, watch):
        return _run(["powershell", "-NoProfile", "-NonInteractive", "-Command", _PS], watch, 900,
                    {"SMT_APP": app, "SMT_SRC": str(src), "SMT_DST": str(dst)})
    return convert


def _textutil(src, dst, watch):
    return _run(["textutil", "-convert", "docx", "-output", str(dst), str(src)], watch, 300)


def doc_to_docx(path, folder, cancel=None, on_wait=None):
    """在暫存資料夾 folder 內產生 docx，傳回 (路徑, 是否只保留基本格式)。原檔不會改動。"""
    watch = Watch(cancel, on_wait)
    src = Path(folder, "source.doc")
    shutil.copyfile(path, src)
    dst = Path(folder, "source.docx")
    if sys.platform == "win32":
        ways = [_windows_com("Word.Application"), _windows_com("KWPS.Application"), _libreoffice]
    elif sys.platform == "darwin":
        # Mac 版 Word 每讀一個檔案都要使用者手動授權，所以不用
        ways = [_libreoffice, _textutil]
    else:
        ways = [_libreoffice]
    for way in ways:
        try:
            if way(src, dst, watch) and dst.exists() and dst.stat().st_size:
                return dst, way is _textutil
        except OSError:
            pass
        dst.unlink(missing_ok=True)
    raise ValueError("無法讀取 .doc：請安裝 LibreOffice（Windows 也可用 Word 或 WPS），或先另存為 docx")
