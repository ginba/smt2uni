"""藏文桑布扎內碼與 Unicode 互轉：圖形界面。"""
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from smt2uni.batch import SEPARATOR, collect, convert_all, parse_paths
from smt2uni.docx import TO_SAMBHOTA, TO_UNICODE

TITLE = "藏文桑布扎與 Unicode 互轉"
FILE_TYPES = [("Word 文件", "*.doc *.docx")]


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.worker = None
        self.closing = False

        root.title(TITLE)
        root.protocol("WM_DELETE_WINDOW", self.close)
        frame = ttk.Frame(root, padding=16)
        frame.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        # 第一行：路徑與選取
        self.path = tk.StringVar()
        self.entry = ttk.Entry(frame, textvariable=self.path, width=64)
        self.entry.grid(row=0, column=0, sticky="ew")
        self.pick_file = ttk.Button(frame, text="選擇文件", command=self.choose_files)
        self.pick_file.grid(row=0, column=1, padx=(10, 0))
        self.pick_dir = ttk.Button(frame, text="選擇文件夾", command=self.choose_folder)
        self.pick_dir.grid(row=0, column=2, padx=(8, 0))

        # 第二行：方向
        self.mode = tk.StringVar(value=TO_UNICODE)
        modes = ttk.Frame(frame)
        modes.grid(row=1, column=0, columnspan=3, sticky="w", pady=16)
        self.radios = [ttk.Radiobutton(modes, text=text, value=value, variable=self.mode)
                       for text, value in (("桑布扎轉成 Unicode", TO_UNICODE), ("Unicode 轉成桑布扎", TO_SAMBHOTA))]
        for n, radio in enumerate(self.radios):
            radio.grid(row=0, column=n, padx=(0, 28))

        # 第三行：進度與狀態，右邊是開始與關閉
        left = ttk.Frame(frame)
        left.grid(row=2, column=0, sticky="ew")
        left.columnconfigure(0, weight=1)
        self.bar = ttk.Progressbar(left, maximum=100)
        self.bar.grid(row=0, column=0, sticky="ew")
        self.status = tk.StringVar(value="請選擇文件或文件夾")
        ttk.Label(left, textvariable=self.status, width=40, anchor="w").grid(row=1, column=0, sticky="ew", pady=(6, 0))
        self.start_button = ttk.Button(frame, text="開始", command=self.start, default="active")
        self.start_button.grid(row=2, column=1, padx=(10, 0), sticky="new")
        ttk.Button(frame, text="關閉", command=self.close).grid(row=2, column=2, padx=(8, 0), sticky="new")

        root.bind("<Return>", lambda _: self.start())
        root.update_idletasks()
        root.minsize(root.winfo_reqwidth(), root.winfo_reqheight())
        root.resizable(True, False)
        self.entry.focus_set()

    def choose_files(self):
        files = filedialog.askopenfilenames(parent=self.root, title="選擇文件", filetypes=FILE_TYPES)
        if files:
            self.path.set(SEPARATOR.join(files))

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title="選擇文件夾", mustexist=True)
        if folder:
            self.path.set(folder)

    def set_busy(self, busy):
        state = ["disabled"] if busy else ["!disabled"]
        for widget in (self.entry, self.pick_file, self.pick_dir, self.start_button, *self.radios):
            widget.state(state)

    def start(self):
        if self.worker:
            return
        try:
            paths = parse_paths(self.path.get())
            if not paths:
                raise ValueError("請先選擇文件或文件夾")
            mode = self.mode.get()
            jobs = collect(paths, mode)
            if not jobs:
                raise ValueError("文件夾裡沒有 doc 或 docx 文件")
        except (ValueError, OSError) as e:
            self.status.set(str(e))
            return
        self.cancel.clear()
        self.bar["value"] = 0
        self.set_busy(True)

        def work():
            try:
                summary = convert_all(jobs, mode, lambda f, s: self.events.put(("step", f, s)), self.cancel)
                self.events.put(("end", summary, jobs))
            except Exception as e:
                self.events.put(("error", str(e), None))

        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()
        self.root.after(80, self.poll)

    def poll(self):
        while True:
            try:
                kind, a, b = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "step":
                self.bar["value"] = a * 100
                if not self.closing:
                    self.status.set(b)
                continue
            self.worker = None
            if self.closing:
                self.root.destroy()
                return
            self.set_busy(False)
            if kind == "error":
                self.status.set(f"轉換中斷：{a}")
            else:
                self.finish(a, b)
            return
        self.root.after(80, self.poll)

    def finish(self, summary, jobs):
        self.bar["value"] = 100
        parts = [f"完成 {len(summary.done)} 個"]
        if summary.skipped:
            parts.append(f"無需轉換 {len(summary.skipped)} 個")
        if summary.failed:
            parts.append(f"失敗 {len(summary.failed)} 個")
        self.status.set("，".join(parts))

        notes = []
        if summary.failed:
            lines = [f"{src.name}：{why}" for src, why in summary.failed[:8]]
            notes.append("以下文件沒有轉換：\n" + "\n".join(lines) + ("\n……" if len(summary.failed) > 8 else ""))
        if summary.unmapped:
            chars = "　".join(f"{c}×{n}" for c, n in summary.unmapped.most_common(12))
            notes.append(f"有 {sum(summary.unmapped.values())} 處沒有對應的字，已保留原樣：\n{chars}")
        if summary.basic:
            notes.append(f"有 {len(summary.basic)} 個 .doc 是用系統內建工具讀取，頁首頁尾、腳註、圖片等可能遺失。\n"
                         "安裝 LibreOffice 後再轉換，就能完整保留。")
        if notes:
            messagebox.showwarning(TITLE, "\n\n".join(notes), parent=self.root)

    def close(self):
        if not self.worker:
            self.root.destroy()
        elif not self.closing and messagebox.askyesno(
                TITLE, "正在轉換，要停止並關閉嗎？\n已完成的文件會保留。", parent=self.root):
            self.closing = True
            self.cancel.set()
            self.status.set("正在停止……")
            if not self.worker:         # 詢問期間剛好轉換完畢
                self.root.destroy()


def locate_tcl():
    """虛擬環境裡的 Python 有時找不到 Tcl/Tk 的檔案，視窗會打不開，所以明確指定位置。"""
    for var, name, probe in (("TCL_LIBRARY", "tcl8.6", "init.tcl"), ("TK_LIBRARY", "tk8.6", "tk.tcl")):
        for folder in ("lib", "tcl"):       # macOS、Windows
            path = Path(sys.base_prefix, folder, name)
            if var not in os.environ and (path / probe).exists():
                os.environ[var] = str(path)


def main():
    locate_tcl()
    if sys.platform == "win32":
        import ctypes
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
