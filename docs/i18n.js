// Interface text: Chinese, English, Tibetan. Base text copied from the Python version's smt2uni/lang.py;
// notes that only the web version needs were added afterwards. The Tibetan is a first draft; corrections welcome.

export const LANGUAGES = {"zh": "中文", "en": "English", "bo": "བོད་ཡིག"};

export const TEXTS = {
  "title": {
    "zh": "藏文桑布扎與 Unicode 互轉",
    "en": "Tibetan Sambhota ⇄ Unicode Converter",
    "bo": "བོད་ཡིག་སམ་བྷོ་ཊ་དང་ཡུ་ནི་ཀོཌ་ཕན་ཚུན་བརྗེ་སྒྱུར།"
  },
  "word_files": {
    "zh": "Word 文件",
    "en": "Word documents",
    "bo": "Word ཡིག་ཆ།"
  },
  "pick_file": {
    "zh": "選擇文件",
    "en": "Choose Files",
    "bo": "ཡིག་ཆ་འདེམས།"
  },
  "pick_folder": {
    "zh": "選擇文件夾",
    "en": "Choose Folder",
    "bo": "ཡིག་སྣོད་འདེམས།"
  },
  "to_unicode": {
    "zh": "桑布扎轉成 Unicode",
    "en": "Sambhota to Unicode",
    "bo": "སམ་བྷོ་ཊ་ནས་ཡུ་ནི་ཀོཌ་ལ།"
  },
  "to_sambhota": {
    "zh": "Unicode 轉成桑布扎",
    "en": "Unicode to Sambhota",
    "bo": "ཡུ་ནི་ཀོཌ་ནས་སམ་བྷོ་ཊ་ལ།"
  },
  "start": {
    "zh": "開始",
    "en": "Start",
    "bo": "འགོ་འཛུགས།"
  },
  "ready": {
    "zh": "請選擇文件或文件夾",
    "en": "Choose files or a folder",
    "bo": "ཡིག་ཆའམ་ཡིག་སྣོད་ཅིག་འདེམས་རོགས།"
  },
  "converting": {
    "zh": "正在轉換（{n}/{total}）{name}",
    "en": "Converting ({n}/{total}) {name}",
    "bo": "བརྗེ་སྒྱུར་བྱེད་བཞིན་པ། ({n}/{total}) {name}"
  },
  "reading": {
    "zh": "正在讀取（{n}/{total}）{name}",
    "en": "Reading ({n}/{total}) {name}",
    "bo": "ཀློག་བཞིན་པ། ({n}/{total}) {name}"
  },
  "interrupted": {
    "zh": "轉換中斷：{why}",
    "en": "Conversion stopped: {why}",
    "bo": "བརྗེ་སྒྱུར་བར་མཚམས་ཆད་སོང་། {why}"
  },
  "done": {
    "zh": "完成 {n} 個",
    "en": "Converted: {n}",
    "bo": "ལེགས་གྲུབ། {n}"
  },
  "skipped": {
    "zh": "無需轉換 {n} 個",
    "en": "Nothing to convert: {n}",
    "bo": "བརྗེ་སྒྱུར་མི་དགོས་པ། {n}"
  },
  "failed": {
    "zh": "失敗 {n} 個",
    "en": "Failed: {n}",
    "bo": "མ་གྲུབ་པ། {n}"
  },
  "comma": {
    "zh": "，",
    "en": ", ",
    "bo": "  "
  },
  "failed_list": {
    "zh": "以下文件沒有轉換：",
    "en": "These files were not converted:",
    "bo": "གཤམ་གྱི་ཡིག་ཆ་རྣམས་བརྗེ་སྒྱུར་བྱེད་མ་ཐུབ།"
  },
  "failed_item": {
    "zh": "{name}：{why}",
    "en": "{name}: {why}",
    "bo": "{name}: {why}"
  },
  "unmapped": {
    "zh": "有 {n} 處沒有對應的字，已保留原樣：",
    "en": "Characters with no equivalent, left unchanged ({n}):",
    "bo": "ཡིག་འབྲུ་ {n} ལ་ཆ་མཚུངས་མ་རྙེད་པས་སྔར་བཞིན་བཞག་ཡོད།"
  },
  "need_path": {
    "zh": "請先選擇文件或文件夾",
    "en": "Please choose files or a folder first",
    "bo": "སྔོན་ལ་ཡིག་ཆའམ་ཡིག་སྣོད་ཅིག་འདེམས་རོགས།"
  },
  "no_files": {
    "zh": "文件夾裡沒有 doc 或 docx 文件",
    "en": "No doc or docx files in this folder",
    "bo": "ཡིག་སྣོད་ནང་ doc དང་ docx ཡིག་ཆ་མི་འདུག"
  },
  "not_word_name": {
    "zh": "不是 doc 或 docx：{name}",
    "en": "Not a doc or docx file: {name}",
    "bo": "doc དང་ docx ཡིག་ཆ་མིན། {name}"
  },
  "not_word": {
    "zh": "這不是 Word 文件",
    "en": "This is not a Word document",
    "bo": "འདི་ Word ཡིག་ཆ་མིན།"
  },
  "password": {
    "zh": "文件有密碼，請先在 Word 取消密碼",
    "en": "The file is password-protected; remove the password in Word first",
    "bo": "ཡིག་ཆར་གསང་ཨང་འདུག སྔོན་ལ་ Word ནང་གསང་ཨང་མེད་པར་བཟོ་རོགས།"
  },
  "damaged": {
    "zh": "文件已損壞，不是有效的 docx",
    "en": "The file is damaged and is not a valid docx",
    "bo": "ཡིག་ཆ་སྐྱོན་ཤོར་འདུག docx ཡང་དག་ཅིག་མིན།"
  },
  "doc_web": {
    "zh": "網頁版不能讀取舊的 .doc：請先在 Word 另存成 .docx，或使用桌面版",
    "en": "The web version cannot read old .doc files: save it as .docx in Word first, or use the desktop version",
    "bo": "དྲ་ཚིགས་འདིས་ .doc རྙིང་པ་ཀློག་མི་ཐུབ། སྔོན་ལ་ Word ནང་ .docx ལ་ཉར་རོགས། ཡང་ན་རྩིས་འཁོར་གྱི་མཉེན་ཆས་བེད་སྤྱོད་གནང་རོགས།"
  },
  "notice_title": {
    "zh": "使用前請注意",
    "en": "Before you start",
    "bo": "བེད་སྤྱོད་མ་བྱས་གོང་དོ་སྣང་གནང་རོགས།"
  },
  "notice_doc": {
    "zh": "只能轉換 .docx。舊的 .doc 請先在 Word 裡「另存新檔」成 .docx，或使用桌面版。",
    "en": "Only .docx files can be converted. Save old .doc files as .docx in Word first, or use the desktop version.",
    "bo": ".docx ཁོ་ན་བརྗེ་སྒྱུར་ཐུབ། .doc རྙིང་པ་ཡིན་ན་སྔོན་ལ་ Word ནང་ .docx ལ་ཉར་རོགས། ཡང་ན་རྩིས་འཁོར་གྱི་མཉེན་ཆས་བེད་སྤྱོད་གནང་རོགས།"
  },
  "notice_zip": {
    "zh": "選多個文件或文件夾時，結果會打包成一個 zip 檔下載；只選一個文件時直接下載 .docx。",
    "en": "With several files or a folder, the results are downloaded as one zip file; a single file downloads as a .docx.",
    "bo": "ཡིག་ཆ་མང་པོའམ་ཡིག་སྣོད་བདམས་ན་གྲུབ་འབྲས་ zip ཡིག་ཆ་གཅིག་ཏུ་ཕབ་ལེན་བྱེད། ཡིག་ཆ་གཅིག་ཁོ་ན་ཡིན་ན་ .docx ཐད་ཀར་ཕབ་ལེན་བྱེད།"
  },
  "notice_local": {
    "zh": "文件只在你的瀏覽器裡轉換，不會上傳到任何地方。",
    "en": "Files are converted only in your browser and are never uploaded anywhere.",
    "bo": "ཡིག་ཆ་ཁྱེད་ཀྱི་དྲ་བཤར་ཆས་ནང་ཁོ་ནར་བརྗེ་སྒྱུར་བྱེད། གང་དུའང་ཡར་འཇུག་མི་བྱེད།"
  },
  "notice_font": {
    "zh": "網頁不附桑布扎字型，也不顯示桑布扎預覽：電腦沒裝桑布扎字型時，桑布扎文字會顯示成英文字母，用 Word 打開後就正常。",
    "en": "The page includes no Sambhota fonts and shows no Sambhota preview: without the fonts installed, Sambhota text looks like Latin letters, but it is correct when opened in Word.",
    "bo": "དྲ་ཚིགས་འདིར་སམ་བྷོ་ཊའི་ཡིག་གཟུགས་མེད། སྔོན་ལྟ་ཡང་མི་སྟོན། རྩིས་འཁོར་ལ་སམ་བྷོ་ཊའི་ཡིག་གཟུགས་མེད་ན་དབྱིན་ཡིག་ལྟར་མངོན། Word ནང་ཁ་ཕྱེ་ན་འགྲིག"
  },
  "selected": {
    "zh": "已選擇 {n} 個文件",
    "en": "{n} file(s) selected",
    "bo": "ཡིག་ཆ་ {n} བདམས་ཟིན།"
  },
  "drop_hint": {
    "zh": "選擇文件或文件夾，也可以直接拖進網頁",
    "en": "Choose files or a folder, or drag them onto the page",
    "bo": "ཡིག་ཆའམ་ཡིག་སྣོད་འདེམས་པ། ཡང་ན་དྲ་ངོས་སུ་འདྲུད།"
  },
  "outputs": {
    "zh": "產生的檔案",
    "en": "Output",
    "bo": "བཟོས་པའི་ཡིག་ཆ།"
  },
  "download_again": {
    "zh": "再下載一次",
    "en": "Download again",
    "bo": "ཡང་བསྐྱར་ཕབ་ལེན།"
  },
  "paste_title": {
    "zh": "直接貼上文字",
    "en": "Paste text",
    "bo": "ཡི་གེ་ཐད་ཀར་སྦྱར།"
  },
  "paste_uni": {
    "zh": "貼上或輸入 Unicode 藏文",
    "en": "Paste or type Unicode Tibetan",
    "bo": "ཡུ་ནི་ཀོཌ་བོད་ཡིག་སྦྱར་བའམ་འབྲི།"
  },
  "paste_samb": {
    "zh": "從 Word 複製桑布扎文字後貼上（要保留字型）",
    "en": "Copy Sambhota text from Word and paste it here (fonts must be kept)",
    "bo": "Word ནས་སམ་བྷོ་ཊའི་ཡི་གེ་འདྲ་བཤུས་བྱས་ནས་འདིར་སྦྱར། (ཡིག་གཟུགས་ཉར་དགོས།)"
  },
  "result": {
    "zh": "結果",
    "en": "Result",
    "bo": "གྲུབ་འབྲས།"
  },
  "copy": {
    "zh": "複製結果",
    "en": "Copy result",
    "bo": "གྲུབ་འབྲས་འདྲ་བཤུས།"
  },
  "copied": {
    "zh": "已複製，可以貼到 Word",
    "en": "Copied; you can paste it into Word",
    "bo": "འདྲ་བཤུས་ཟིན། Word ནང་སྦྱར་ཆོག"
  },
  "copy_failed": {
    "zh": "無法複製，請手動選取結果後複製",
    "en": "Could not copy; select the result and copy it yourself",
    "bo": "འདྲ་བཤུས་མ་ཐུབ། གྲུབ་འབྲས་རང་གིས་བདམས་ནས་འདྲ་བཤུས་གནང་རོགས།"
  },
  "no_samb_font": {
    "zh": "貼上的文字裡沒有桑布扎字型。請直接從 Word 複製再貼上，不要先經過記事本等純文字程式。",
    "en": "The pasted text has no Sambhota fonts. Copy it straight from Word; don't pass it through a plain-text editor first.",
    "bo": "སྦྱར་བའི་ཡི་གེའི་ནང་སམ་བྷོ་ཊའི་ཡིག་གཟུགས་མི་འདུག Word ནས་ཐད་ཀར་འདྲ་བཤུས་བྱས་ནས་སྦྱར་རོགས།"
  },
  "paste_font_note": {
    "zh": "桑布扎結果要貼到 Word 才看得到正確字形；網頁上可能顯示成英文字母。",
    "en": "Sambhota results show the right shapes only in Word; here they may look like Latin letters.",
    "bo": "སམ་བྷོ་ཊའི་གྲུབ་འབྲས་ Word ནང་སྦྱར་ན་ཡིག་གཟུགས་འགྲིག དྲ་ངོས་འདིར་དབྱིན་ཡིག་ལྟར་མངོན་སྲིད།"
  },
  "paste_help_garbled": {
    "zh": "桑布扎文字在網頁上看起來像亂碼（英文字母）是正常的：網頁沒有桑布扎字型。轉換靠的是從 Word 複製時一起帶著的字型資訊，不是畫面上的樣子。",
    "en": "It is normal for Sambhota text to look garbled (like Latin letters) on this page: the page has no Sambhota fonts. Conversion relies on the font information copied along from Word, not on how the text looks here.",
    "bo": "སམ་བྷོ་ཊའི་ཡི་གེ་དྲ་ངོས་འདིར་ཡི་གེ་འཁྲུགས་པ་ (དབྱིན་ཡིག) ལྟར་མངོན་པ་རྒྱུན་ལྡན་ཡིན། དྲ་ངོས་འདིར་སམ་བྷོ་ཊའི་ཡིག་གཟུགས་མེད། བརྗེ་སྒྱུར་ནི་ Word ནས་འདྲ་བཤུས་བྱེད་སྐབས་མཉམ་དུ་ཡོང་བའི་ཡིག་གཟུགས་ཀྱི་ཆ་འཕྲིན་ལ་བརྟེན་གྱི་ཡོད། མིག་ལ་མཐོང་བའི་དབྱིབས་ལ་མི་བརྟེན།"
  },
  "paste_help_word": {
    "zh": "要從 Word 直接複製再貼上才會成功。從記事本、純文字檔或手機貼上，字型資訊會不見，無法轉換，網頁會跳出提示。",
    "en": "It only works when you copy straight from Word and paste here. Text pasted from Notepad, a plain-text file or a phone has lost its font information and cannot be converted; the page will tell you so.",
    "bo": "Word ནས་ཐད་ཀར་འདྲ་བཤུས་བྱས་ནས་སྦྱར་ན་ད་གཟོད་འགྲུབ། ཡིག་ཆ་རྐྱང་པ་དང་ Notepad ཡང་ན་ཁ་པར་ནས་སྦྱར་ན་ཡིག་གཟུགས་ཀྱི་ཆ་འཕྲིན་མེད་པར་འགྱུར་བས་བརྗེ་སྒྱུར་མི་ཐུབ། དྲ་ངོས་ཀྱིས་གསལ་བརྡ་སྟོན་གྱི་རེད།"
  },
  "paste_help_back": {
    "zh": "轉成桑布扎的結果在網頁上也會像亂碼；按「複製結果」，再貼到 Word，就會顯示正常。",
    "en": "Results converted to Sambhota also look garbled here; press “Copy result” and paste into Word, and they display correctly.",
    "bo": "སམ་བྷོ་ཊར་བསྒྱུར་བའི་གྲུབ་འབྲས་ཀྱང་དྲ་ངོས་འདིར་ཡི་གེ་འཁྲུགས་པ་ལྟར་མངོན། 「གྲུབ་འབྲས་འདྲ་བཤུས།」 མནན་ནས་ Word ནང་སྦྱར་ན་ཡིག་གཟུགས་འགྲིག་གི་རེད།"
  },
  "source": {
    "zh": "原始碼與說明",
    "en": "Source code and guide",
    "bo": "ཁུངས་ཨང་དང་འགྲེལ་བཤད།"
  }
};

let lang = "zh";
export const getLanguage = () => lang;

export function setLanguage(code) {
  lang = code in LANGUAGES ? code : "zh";
  try { localStorage.setItem("smt2uni.language", lang); } catch { /* private browsing */ }
  document.documentElement.lang = lang === "zh" ? "zh-Hant" : lang;
}

/** Language chosen last time; on the first visit use the browser language: Chinese → zh, Tibetan → bo, otherwise English. */
export function savedLanguage() {
  let code = "";
  try { code = localStorage.getItem("smt2uni.language") || ""; } catch { /* ignore */ }
  if (code in LANGUAGES) return code;
  const nav = (navigator.language || "").toLowerCase();
  return nav.startsWith("zh") ? "zh" : nav.startsWith("bo") ? "bo" : "en";
}

/** Same as Python text(): {name} placeholders are filled in; an argument that is a Problem is translated too. */
export function text(key, args = {}) {
  const entry = TEXTS[key];
  let s = entry ? entry[lang] : key;
  for (const [k, v] of Object.entries(args)) {
    const value = v && typeof v === "object" && "key" in v ? text(v.key, v.args) : v;
    s = s.replaceAll(`{${k}}`, String(value));
  }
  return s;
}
