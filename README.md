# 藏文桑布扎與 Unicode 互轉

把 Word 文件（.doc、.docx）裡的藏文在桑布扎內碼與 Unicode 之間互轉。macOS 與 Windows 通用。

除了把舊文件轉成 Unicode，也能把 Unicode 藏文轉回桑布扎，供仍以桑布扎字型排版的人使用（例如 PechaMaker 的使用者）。

> **English:** Converts Tibetan text in Word files (.doc, .docx) between the legacy Sambhota fonts
> (Dedris, Ededris, Drutsa, Khamdris, Sama, Esama) and Unicode, in both directions, keeping font size and colour.
> Unicode text is converted to the Dedris fonts. Runs on macOS and Windows; the interface is available in Chinese, English and Tibetan.

目前在 macOS 上測試過；Windows 尚未實測，歡迎到 Issues 回報問題。

## 網頁版（免安裝）

打開 **https://ginba.github.io/smt2uni/** 就能直接用，不用安裝任何東西，手機、平板也能開。

- **只能轉換 .docx**：舊的 .doc 請先在 Word 裡「另存新檔」成 .docx，或使用桌面版。
- **文件只在你的瀏覽器裡轉換，不會上傳**到任何地方。
- 選多個文件或文件夾時，結果打包成一個 zip 檔下載（文件夾的子文件夾結構照舊）；只選一個文件時直接下載 .docx。
- 轉換規則、對照表、輸出檔名和桌面版相同，同一份文件轉出的內容一致。
- 網頁下方可以直接貼上文字轉換：Unicode 藏文可以貼上或打字；桑布扎文字要直接從 Word 複製（才帶有字型資訊）。按「複製結果」後貼到 Word 即可。
- 網頁不附桑布扎字型，也不顯示桑布扎預覽：電腦沒裝桑布扎字型時，桑布扎文字看起來是英文字母，用 Word 打開後就正常。

想在自己電腦上試網頁版：在 `docs` 資料夾裡執行 `python3 -m http.server 8000`，再用瀏覽器打開 http://localhost:8000 。

> **English:** A web version runs at https://ginba.github.io/smt2uni/ : .docx only (save .doc as .docx first),
> files are converted in your browser and never uploaded, several files or a folder download as one zip.

## 安裝與執行

下載：在 GitHub 頁面按「Code → Download ZIP」，解壓縮後：

1. 第一次使用：雙擊「安裝_Mac.command」或「安裝_Windows.bat」。需要網路，不必自己安裝 Python。
2. 之後每次：雙擊「執行_Mac.command」或「執行_Windows.bat」。

從網路或通訊軟體收到的檔案，系統可能會擋下第一次打開：

- macOS：到「系統設定 → 隱私權與安全性」按「強制打開」。
- Windows：解壓縮前，在 ZIP 上按右鍵 →「內容」→ 勾選「解除封鎖」。

## 使用

1. 選擇文件（可多選）或文件夾（包含子文件夾），也可以直接貼上路徑。
2. 選擇轉換方向。
3. 按「開始」。

介面有中文、英文、藏文三種，在視窗中間偏右的選單切換，下次打開會沿用。

- 輸出一律是 docx，原檔不會改動，也不會覆蓋已有的檔案。
- 選文件：結果在原檔旁邊，檔名加上 `_Unicode` 或 `_桑布扎`。
- 選文件夾：結果在旁邊的新文件夾，例如 `經書_Unicode`，子文件夾結構不變。
- 字號、顏色、粗斜體等格式照原文保留；漢字、英文等其他文字不動。
- 頁首頁尾、腳註、尾註、批註、表格和文字方塊裡的藏文也會轉換。
- 沒有對應的字會保留原樣，完成後列出來。

## 字型

| | 可讀取 | 輸出 |
|---|---|---|
| 桑布扎 | Dedris、Ededris、Drutsa、Khamdris；舊版 Sama／Esama（a、b、c） | Dedris |
| Unicode | 任何 Unicode 藏文字型 | Microsoft Himalaya |

要換輸出字型，改 `smt2uni/docx.py` 開頭的 `UNICODE_FONT` 和 `SAMBHOTA_FONT`（可用 `Ededris`）。
看轉換結果的電腦要裝有對應的字型。

## .doc 文件

讀取 .doc 需要電腦上有以下任一軟體；docx 則不需要：

- Windows：Word、WPS 或 LibreOffice
- macOS：LibreOffice；沒有時用系統內建工具，只保留基本格式，完成後會提醒

用 LibreOffice 讀取較大的桑布扎 .doc 可能要好幾分鐘，狀態列會顯示已用時間。
Apple 晶片的 Mac 請安裝 LibreOffice 的「Apple Silicon」版，會快很多。

## 開發

介面文字都在 `smt2uni/lang.py`，歡迎指正譯文。
`uv run --group dev pytest` 執行測試。網頁版在 `docs/`，轉換程式是 `smt2uni/encoding.py`、`docx.py` 逐行改寫的 JavaScript，兩邊要一起改。
對照表在 `smt2uni/table.tsv`（網頁版用的是複本 `docs/table.tsv`，改了要一起更新），
整理自 [py-tiblegenc](https://github.com/buda-base/py-tiblegenc)（Apache-2.0）收錄的 UTFC、UDP 等對照表，並依字型實際字形更正。

## 授權

[Apache License 2.0](LICENSE)。本工具不附任何字型，字型請自行取得。網頁版用到的 [JSZip](https://stuk.github.io/jszip/) 放在 `docs/vendor/`，授權檔在同一處（採 MIT 授權）。
