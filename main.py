"""藏文桑布扎內碼與 Unicode 互轉：圖形界面。"""
import os
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox, ttk

from smt2uni.batch import SEPARATOR, collect, convert_all, parse_paths
from smt2uni.docx import TO_SAMBHOTA, TO_UNICODE
from smt2uni.lang import LANGUAGES, Problem, load_language, save_language, text


def big_button_styles(root):
    """macOS 原生按鈕的高度固定，不能拉大，所以大按鈕用可拉伸的純色圖片當底。"""
    style = ttk.Style(root)
    root.big_button_fonts = []
    root.big_button_refs = refs = []        # 保留參照，否則字型和圖片會被回收

    def fill(color, ring=None):
        image = tk.PhotoImage(master=root, width=16, height=16)
        image.put(color, to=(0, 0, 16, 16))
        if ring:        # 鍵盤焦點：內側一圈白線
            image.put(ring, to=(3, 3, 13, 13))
            image.put(color, to=(5, 5, 11, 11))
        refs.append(image)
        return image

    for name, size, normal, active, pressed in (("Start", 32, "#2563eb", "#3b76f0", "#1d4ed8"),
                                                ("Close", 18, "#6b7280", "#7c8390", "#565c68")):
        font = tkfont.nametofont("TkDefaultFont").copy()
        font.configure(size=size, weight="bold")
        root.big_button_fonts.append(font)
        style.element_create(f"{name}.fill", "image", fill(normal), ("disabled", fill("#8b9099")),
                             ("pressed", fill(pressed)), ("focus", fill(normal, "white")),
                             ("active", fill(active)), border=6, sticky="nsew")
        style.layout(f"{name}.Big.TButton", [(f"{name}.fill", {"sticky": "nsew", "children": [
            ("Button.label", {"sticky": ""})]})])
        style.configure(f"{name}.Big.TButton", font=font, foreground="white")
        style.map(f"{name}.Big.TButton", foreground=[("disabled", "#d1d5db")])


class App:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.cancel = threading.Event()
        self.worker = None
        self.closing = False

        self.lang = load_language()
        self.labels = []            # [(元件, 介面文字的鍵)]，切換語言時逐一更新
        self.message = [("ready", {})]
        self.fonts = []

        root.protocol("WM_DELETE_WINDOW", self.close)
        frame = ttk.Frame(root, padding=16)
        frame.grid(sticky="nsew")
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)

        # 左邊第一行：路徑與選取
        self.path = tk.StringVar()
        self.entry = ttk.Entry(frame, textvariable=self.path, width=64)
        self.entry.grid(row=0, column=0, sticky="ew")
        self.pick_file = self.label(ttk.Button(frame, command=self.choose_files), "pick_file")
        self.pick_file.grid(row=0, column=1, padx=(10, 0))
        self.pick_dir = self.label(ttk.Button(frame, command=self.choose_folder), "pick_folder")
        self.pick_dir.grid(row=0, column=2, padx=(8, 0))

        # 左邊第二行：方向，右端是介面語言
        self.mode = tk.StringVar(value=TO_UNICODE)
        modes = ttk.Frame(frame)
        modes.grid(row=1, column=0, sticky="w", pady=16)
        self.radios = [self.label(ttk.Radiobutton(modes, value=value, variable=self.mode), key)
                       for key, value in (("to_unicode", TO_UNICODE), ("to_sambhota", TO_SAMBHOTA))]
        for n, radio in enumerate(self.radios):
            radio.grid(row=0, column=n, padx=(0, 28))
        self.picker = ttk.Combobox(frame, values=list(LANGUAGES.values()), state="readonly", width=10)
        self.picker.set(LANGUAGES[self.lang])
        self.picker.grid(row=1, column=1, columnspan=2, padx=(10, 0), sticky="e")
        self.picker.bind("<<ComboboxSelected>>", self.choose_language)

        # 左邊第三行：進度與狀態
        progress = ttk.Frame(frame)
        progress.grid(row=2, column=0, columnspan=3, sticky="ew")
        progress.columnconfigure(0, weight=1)
        self.bar = ttk.Progressbar(progress, maximum=100)
        self.bar.grid(row=0, column=0, sticky="ew")
        self.status = tk.StringVar()
        ttk.Label(progress, textvariable=self.status, width=40, anchor="w").grid(
            row=1, column=0, sticky="ew", pady=(6, 0))

        # 右邊整欄：開始與關閉，「開始」佔大部分高度
        big_button_styles(root)
        actions = ttk.Frame(frame)
        actions.grid(row=0, column=3, rowspan=3, padx=(16, 0), sticky="nsew")
        actions.columnconfigure(0, weight=1, minsize=190)
        actions.rowconfigure(0, weight=1, minsize=124)
        actions.rowconfigure(1, minsize=52)
        self.start_button = self.label(
            ttk.Button(actions, command=self.start, style="Start.Big.TButton"), "start")
        self.start_button.grid(row=0, column=0, sticky="nsew", pady=(0, 4))
        self.label(ttk.Button(actions, command=self.close, style="Close.Big.TButton"), "close").grid(
            row=1, column=0, sticky="nsew", pady=(4, 0))

        root.bind("<Return>", lambda _: self.start())
        root.resizable(True, False)
        self.show_language()
        self.entry.focus_set()

    def label(self, widget, key):
        self.labels.append((widget, key))
        return widget

    def text(self, key, **args):
        return text(self.lang, key, **args)

    def say(self, *message):
        """設定狀態列。message 是一個或多個 (鍵, 參數)，切換語言時可以重新顯示。"""
        self.message = message
        self.status.set(self.text("comma").join(self.text(key, **args) for key, args in message))

    def set_fonts(self):
        """Windows 的介面字型不含藏文，自動代用的字又太小，所以藏文介面直接指定字型。"""
        if sys.platform != "win32":
            return
        fonts = [tkfont.nametofont("TkDefaultFont"), *self.root.big_button_fonts]
        if not self.fonts:
            self.fonts = [(f.cget("family"), f.cget("size")) for f in fonts]
        for font, (family, size) in zip(fonts, self.fonts):
            if self.lang == "bo":
                family, size = "Microsoft Himalaya", round(size * 1.5)
            font.configure(family=family, size=size)

    def choose_language(self, _=None):
        self.lang = list(LANGUAGES)[self.picker.current()]
        self.picker.selection_clear()
        save_language(self.lang)
        self.show_language()

    def show_language(self):
        self.set_fonts()
        self.root.title(self.text("title"))
        for widget, key in self.labels:
            widget["text"] = self.text(key)
        self.say(*self.message)
        # 各語言的文字長短不同，視窗大小跟著調整
        self.root.minsize(1, 1)
        self.root.geometry("")
        self.root.update_idletasks()
        self.root.minsize(self.root.winfo_reqwidth(), self.root.winfo_reqheight())

    def choose_files(self):
        files = filedialog.askopenfilenames(parent=self.root, title=self.text("pick_file"),
                                            filetypes=[(self.text("word_files"), "*.doc *.docx")])
        if files:
            self.path.set(SEPARATOR.join(files))

    def choose_folder(self):
        folder = filedialog.askdirectory(parent=self.root, title=self.text("pick_folder"), mustexist=True)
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
                raise Problem("need_path")
            mode = self.mode.get()
            jobs = collect(paths, mode)
            if not jobs:
                raise Problem("no_files")
        except Problem as e:
            self.say((e.key, e.args_))
            return
        except (ValueError, OSError) as e:
            self.say(("interrupted", {"why": str(e)}))
            return
        self.cancel.clear()
        self.bar["value"] = 0
        self.set_busy(True)

        def work():
            try:
                summary = convert_all(jobs, mode, lambda f, *s: self.events.put(("step", f, s)), self.cancel)
                self.events.put(("end", summary, jobs))
            except Exception as e:
                self.events.put(("error", e if isinstance(e, Problem) else str(e), None))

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
                    self.say(b)
                continue
            self.worker = None
            if self.closing:
                self.root.destroy()
                return
            self.set_busy(False)
            if kind == "error":
                self.say(("interrupted", {"why": a}))
            else:
                self.finish(a, b)
            return
        self.root.after(80, self.poll)

    def finish(self, summary, jobs):
        self.bar["value"] = 100
        parts = [("done", {"n": len(summary.done)})]
        if summary.skipped:
            parts.append(("skipped", {"n": len(summary.skipped)}))
        if summary.failed:
            parts.append(("failed", {"n": len(summary.failed)}))
        self.say(*parts)

        notes = []
        if summary.failed:
            lines = [self.text("failed_item", name=src.name, why=why) for src, why in summary.failed[:8]]
            notes.append(self.text("failed_list") + "\n" + "\n".join(lines) + ("\n……" if len(summary.failed) > 8 else ""))
        if summary.unmapped:
            chars = "　".join(f"{c}×{n}" for c, n in summary.unmapped.most_common(12))
            notes.append(self.text("unmapped", n=sum(summary.unmapped.values())) + "\n" + chars)
        if summary.basic:
            notes.append(self.text("basic", n=len(summary.basic)))
        if notes:
            messagebox.showwarning(self.text("title"), "\n\n".join(notes), parent=self.root)

    def close(self):
        if not self.worker:
            self.root.destroy()
        elif not self.closing and messagebox.askyesno(
                self.text("title"), self.text("confirm_stop"), parent=self.root):
            self.closing = True
            self.cancel.set()
            self.say(("stopping", {}))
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
