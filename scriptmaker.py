import ast
import hashlib
import io
import json
import os
import platform
import re
import sys
import tokenize
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, scrolledtext, ttk

class TokenSaverApp:
    IS_MAC = platform.system() == "Darwin"
    UI_FONT = "Hiragino Sans" if IS_MAC else "Meiryo"

    EXT_PYTHON = {".py", ".pyw"}
    EXT_C_STYLE = {
        ".js", ".jsx", ".ts", ".tsx", ".cs", ".cpp", ".cc", ".cxx",
        ".c", ".h", ".hpp", ".java", ".go", ".rs", ".swift", ".kt",
        ".dart", ".php", ".css", ".scss", ".m", ".mm",
    }
    EXT_HASH_COMMENT = {
        ".sh", ".bash", ".zsh", ".ps1", ".yaml", ".yml", ".toml",
        ".ini", ".cfg", ".conf", ".env", ".rb", ".pl", ".r", ".dockerfile",
    }
    EXT_XML_HTML = {".html", ".htm", ".xml", ".xaml", ".csproj", ".vbproj", ".svg", ".vue", ".plist"}
    EXT_SQL = {".sql"}
    EXT_BAT = {".bat", ".cmd"}
    EXT_JSON = {".json"}
    EXT_BINARY = {
        ".exe", ".dll", ".so", ".dylib", ".bin", ".obj", ".o", ".lib",
        ".a", ".pdb", ".pyc", ".pyd", ".class", ".jar", ".war", ".zip",
        ".7z", ".tar", ".gz", ".png", ".jpg", ".jpeg", ".gif", ".ico",
        ".icns", ".pdf", ".db", ".sqlite", ".sqlite3", ".dmg", ".pkg", ".app",
    }

    NEW_PROJECT_PRESETS = {
        "指定なし（自由記述のみ）": "",
        "Python GUIツール (標準ライブラリtkinter / Win・Mac両対応)": "言語: Python 3 / GUI: tkinter(標準のみ) / 外部ライブラリ不使用 / Win・Mac両対応",
        "Python 自動化・CLIスクリプト": "言語: Python 3 / 形式: CLIスクリプト / 標準ライブラリ優先",
        "Webツール (HTML/CSS/JS 単一ファイル完結)": "構成: 単一HTMLファイル(HTML+CSS+JS内蔵) / フレームワーク不使用",
        "macOS デスクトップアプリ (Swift / Python)": "環境: macOS / 最小構成のネイティブまたはPythonアプリ",
        "Windows デスクトップアプリ (C# .NET)": "言語: C# (.NET) / 最小構成のWindowsアプリ",
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Token Saver Script Maker Ver 0.0.3 (Win / Mac クロスプラットフォーム対応版)")
        self.root.geometry("950x840")
        self.selected_files = []
        self._set_window_icon()
        self._build_ui()

    def _set_window_icon(self):
        if self.IS_MAC:
            return
        try:
            base_path = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
            icon_path = os.path.join(base_path, "app_icon.ico")
            if os.path.exists(icon_path):
                self.root.iconbitmap(icon_path)
        except Exception:
            pass

    def _build_ui(self):
        frame_file = tk.LabelFrame(
            self.root,
            text="1. 既存ファイル選択 (※未選択のまま生成すると「新規ゼロベース開発モード」になります)",
            pady=6,
            padx=10,
        )
        frame_file.pack(fill=tk.X, padx=10, pady=(8, 4))

        frame_file_btns = tk.Frame(frame_file)
        frame_file_btns.pack(fill=tk.X, pady=(0, 4))

        tk.Button(frame_file_btns, text="＋ 既存ファイルを追加", command=self.add_files).pack(side=tk.LEFT)
        tk.Button(frame_file_btns, text="選択項目を削除", command=self.remove_selected_file).pack(
            side=tk.LEFT, padx=(6, 0)
        )
        tk.Button(frame_file_btns, text="すべてクリア (新規モードへ)", command=self.clear_files).pack(
            side=tk.LEFT, padx=(6, 0)
        )

        self.lbl_file_count = tk.Label(
            frame_file_btns,
            text="現在: 新規ゼロベース開発モード (ファイル 0 件)",
            fg="#0066cc",
            font=(self.UI_FONT, 9, "bold"),
            padx=10,
        )
        self.lbl_file_count.pack(side=tk.LEFT)

        frame_listbox = tk.Frame(frame_file)
        frame_listbox.pack(fill=tk.X)

        scrollbar = tk.Scrollbar(frame_listbox, orient=tk.VERTICAL)
        self.listbox_files = tk.Listbox(
            frame_listbox, height=4, selectmode=tk.EXTENDED, yscrollcommand=scrollbar.set
        )
        scrollbar.config(command=self.listbox_files.yview)
        self.listbox_files.pack(side=tk.LEFT, fill=tk.X, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        frame_new = tk.LabelFrame(
            self.root,
            text="2. 新規ゼロベース開発オプション (ファイル未選択時に有効)",
            pady=6,
            padx=10,
        )
        frame_new.pack(fill=tk.X, padx=10, pady=4)

        row_preset = tk.Frame(frame_new)
        row_preset.pack(fill=tk.X, pady=(0, 4))
        tk.Label(row_preset, text="技術スタック雛形:").pack(side=tk.LEFT)

        self.combo_preset = ttk.Combobox(
            row_preset,
            values=list(self.NEW_PROJECT_PRESETS.keys()),
            state="readonly",
            width=54,
        )
        self.combo_preset.current(1)
        self.combo_preset.pack(side=tk.LEFT, padx=(6, 0))

        self.var_mvp_only = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame_new,
            text="MVP(最小実用構成)・単一ファイル完結で出力させる (過剰な設計・長文コードによるトークン浪費を防止)",
            variable=self.var_mvp_only,
        ).pack(anchor=tk.W)

        frame_opt = tk.LabelFrame(self.root, text="3. 既存ファイル圧縮オプション (ファイル選択時に有効)", pady=6, padx=10)
        frame_opt.pack(fill=tk.X, padx=10, pady=4)

        self.var_strip_comments = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame_opt,
            text="各言語のコメント・空行を自動削除 (JSONは1行圧縮)",
            variable=self.var_strip_comments,
        ).grid(row=0, column=0, sticky=tk.W)

        self.var_binary_meta = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame_opt,
            text="EXE・APP・DLL・バイナリは生データを除外し、メタ情報(サイズ/ハッシュ)のみ抽出",
            variable=self.var_binary_meta,
        ).grid(row=1, column=0, sticky=tk.W)

        self.var_diff_only = tk.BooleanVar(value=True)
        tk.Checkbutton(
            frame_opt,
            text="共通: 「解説なし・必要最小限のコード(または差分)のみ出力」の制約を付加",
            variable=self.var_diff_only,
        ).grid(row=2, column=0, sticky=tk.W)

        tk.Label(frame_opt, text="Python専用: 抽出する関数/クラス名 (カンマ区切り・空欄で全体):").grid(
            row=3, column=0, sticky=tk.W, pady=(4, 0)
        )
        self.entry_targets = tk.Entry(frame_opt, width=65)
        self.entry_targets.grid(row=4, column=0, sticky=tk.W, pady=(2, 0))

        frame_inst = tk.LabelFrame(
            self.root,
            text="4. AIへの開発依頼・要件 (新規開発時は作りたい機能・入力・出力を簡潔に記述)",
            pady=5,
            padx=10,
        )
        frame_inst.pack(fill=tk.X, padx=10, pady=4)

        self.txt_instruction = tk.Text(frame_inst, height=4)
        self.txt_instruction.insert(
            "1.0",
            "目的: フォルダ内のCSVファイルを一括結合してExcel出力するツールを作成したい。\n入力: フォルダ選択ダイアログ\n出力: 結合済みxlsxファイル",
        )
        self.txt_instruction.pack(fill=tk.X)

        frame_action = tk.Frame(self.root, pady=5, padx=10)
        frame_action.pack(fill=tk.X)

        btn_fg = "black" if self.IS_MAC else "white"
        tk.Button(
            frame_action,
            text="最適化プロンプトを生成 ＆ クリップボードにコピー",
            bg="#0066cc",
            fg=btn_fg,
            font=(self.UI_FONT, 10, "bold"),
            command=self.generate_and_copy,
        ).pack(side=tk.LEFT)

        self.lbl_stats = tk.Label(frame_action, text="結果: -", padx=15, font=(self.UI_FONT, 9, "bold"))
        self.lbl_stats.pack(side=tk.LEFT)

        frame_preview = tk.LabelFrame(self.root, text="生成されたプロンプト (プレビュー)", pady=5, padx=10)
        frame_preview.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        self.txt_preview = scrolledtext.ScrolledText(frame_preview, wrap=tk.WORD)
        self.txt_preview.pack(fill=tk.BOTH, expand=True)

    def detect_file_category(self, file_path):
        ext = os.path.splitext(file_path)[1].lower()
        base_name = os.path.basename(file_path).lower()

        if os.path.isdir(file_path) or ext in self.EXT_BINARY:
            return "BINARY", ext.lstrip(".") or "binary"
        if ext in self.EXT_PYTHON:
            return "PYTHON", "python"
        if ext in self.EXT_C_STYLE:
            lang_map = {
                ".cs": "csharp", ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp",
                ".hpp": "cpp", ".h": "c", ".m": "objectivec", ".mm": "objectivec",
            }
            return "C_STYLE", lang_map.get(ext, ext.lstrip("."))
        if ext in self.EXT_HASH_COMMENT or base_name == "dockerfile":
            return "HASH_COMMENT", "yaml" if ext in {".yaml", ".yml"} else "bash"
        if ext in self.EXT_XML_HTML:
            return "XML_HTML", "xml" if ext in {".xml", ".xaml", ".csproj", ".vbproj", ".plist"} else "html"
        if ext in self.EXT_SQL:
            return "SQL", "sql"
        if ext in self.EXT_BAT:
            return "BAT", "bat"
        if ext in self.EXT_JSON:
            return "JSON", "json"

        try:
            with open(file_path, "rb") as f:
                chunk = f.read(2048)
            if b"\x00" in chunk:
                return "BINARY", ext.lstrip(".") or "binary"
            chunk.decode("utf-8")
            return "TEXT", ext.lstrip(".") or "text"
        except Exception:
            return "BINARY", ext.lstrip(".") or "binary"

    def add_files(self):
        if self.IS_MAC:
            paths = filedialog.askopenfilenames(title="対象ファイルを選択")
        else:
            paths = filedialog.askopenfilenames(
                filetypes=[
                    ("All Files (コード・設定・EXE等すべて)", "*.*"),
                    ("Python Files", "*.py;*.pyw"),
                    ("C# / C++ / JS / TS / Swift", "*.cs;*.cpp;*.c;*.h;*.js;*.ts;*.tsx;*.swift"),
                    ("Config / Web", "*.json;*.yaml;*.yml;*.xml;*.html;*.css;*.ini;*.ps1;*.bat;*.sh"),
                    ("Executable / Binary", "*.exe;*.dll;*.bin;*.dmg;*.pkg"),
                ]
            )
        if not paths:
            return

        added = 0
        for path in paths:
            if path not in self.selected_files:
                self.selected_files.append(path)
                cat, _ = self.detect_file_category(path)
                parent_dir = os.path.basename(os.path.dirname(path))
                display_name = f"{parent_dir}/{os.path.basename(path)}" if parent_dir else os.path.basename(path)
                self.listbox_files.insert(tk.END, f"[{cat}] {display_name}   ({path})")
                added += 1

        if added > 0:
            self._update_file_count()

    def remove_selected_file(self):
        selected_indices = list(self.listbox_files.curselection())
        for idx in reversed(selected_indices):
            self.listbox_files.delete(idx)
            del self.selected_files[idx]
        self._update_file_count()

    def clear_files(self):
        self.listbox_files.delete(0, tk.END)
        self.selected_files.clear()
        self._update_file_count()

    def _update_file_count(self):
        count = len(self.selected_files)
        if count == 0:
            self.lbl_file_count.config(
                text="現在: 新規ゼロベース開発モード (ファイル 0 件)",
                fg="#0066cc",
            )
        else:
            self.lbl_file_count.config(
                text=f"現在: 既存ファイル改修モード ({count} ファイル選択中)",
                fg="green",
            )

    def get_binary_metadata(self, file_path):
        stat = os.stat(file_path)
        size_bytes = stat.st_size
        if size_bytes >= 1024 * 1024:
            size_str = f"{size_bytes / (1024 * 1024):.2f} MB ({size_bytes:,} bytes)"
        elif size_bytes >= 1024:
            size_str = f"{size_bytes / 1024:.2f} KB ({size_bytes:,} bytes)"
        else:
            size_str = f"{size_bytes} bytes"

        mtime = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        ext = os.path.splitext(file_path)[1].lower() or "binary"

        if os.path.isdir(file_path):
            return f"[Bundle/Directory Metadata] Type: {ext} | Modified: {mtime}"

        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for block in iter(lambda: f.read(65536), b""):
                sha256.update(block)

        return (
            f"[Binary/Executable Metadata] Type: {ext} | Size: {size_str} | "
            f"Modified: {mtime} | SHA256(prefix): {sha256.hexdigest()[:16]}"
        )

    def extract_ast_targets(self, source_code, target_names):
        tree = ast.parse(source_code)
        lines = source_code.splitlines()
        extracted_blocks = []

        for node in tree.body:
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                extracted_blocks.append("\n".join(lines[node.lineno - 1 : node.end_lineno]))
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                if node.name in target_names:
                    extracted_blocks.append("\n".join(lines[node.lineno - 1 : node.end_lineno]))

        return "\n\n".join(extracted_blocks)

    def strip_python_code(self, source_code):
        io_obj = io.StringIO(source_code)
        out = ""
        prev_toktype = tokenize.INDENT
        last_lineno = -1
        last_col = 0

        for tok in tokenize.generate_tokens(io_obj.readline):
            token_type, token_string, (start_line, start_col), (end_line, end_col), _ = tok
            if start_line > last_lineno:
                last_col = 0
            if start_col > last_col:
                out += chr(32) * (start_col - last_col)

            if token_type == tokenize.COMMENT:
                pass
            elif token_type == tokenize.STRING and prev_toktype in (tokenize.INDENT, tokenize.NEWLINE, tokenize.NL):
                pass
            else:
                out += token_string

            prev_toktype = token_type
            last_col = end_col
            last_lineno = end_line

        cleaned_lines = [line.rstrip() for line in out.splitlines() if line.strip()]
        return "\n".join(cleaned_lines)

    def strip_generic_code(self, source_code, category):
        dq = chr(34)
        sq = chr(39)
        bt = chr(96)
        bs = chr(92)
        sl = chr(47)
        st = chr(42)

        if category == "JSON":
            try:
                parsed = json.loads(source_code)
                return json.dumps(parsed, ensure_ascii=False, separators=(",", ":"))
            except Exception:
                pass

        if category == "C_STYLE":
            str_pat = f"({dq}.*?(?<!{bs}){dq}|{sq}.*?(?<!{bs}){sq}|{bt}[\s\S]*?(?<!{bs}){bt})"
            cmt_pat = f"({sl}{st}[\s\S]*?{st}{sl}|{sl}{sl}[^\r\n]*)"
            pattern = f"{str_pat}|{cmt_pat}"
            source_code = re.sub(pattern, lambda m: m.group(1) if m.group(1) else "", source_code)
        elif category == "HASH_COMMENT":
            str_pat = f"({dq}.*?(?<!{bs}){dq}|{sq}.*?(?<!{bs}){sq})"
            pattern = f"{str_pat}|(#[^\r\n]*)"
            source_code = re.sub(pattern, lambda m: m.group(1) if m.group(1) else "", source_code)
        elif category == "XML_HTML":
            html_open = chr(60) + "!--"
            html_close = "--" + chr(62)
            pattern = re.escape(html_open) + r"[\s\S]*?" + re.escape(html_close)
            source_code = re.sub(pattern, "", source_code)
        elif category == "SQL":
            cmt_pat = f"({sl}{st}[\s\S]*?{st}{sl}|--[^\r\n]*)"
            pattern = f"({sq}(?:{sq}{sq}|[^{sq}])*{sq})|{cmt_pat}"
            source_code = re.sub(pattern, lambda m: m.group(1) if m.group(1) else "", source_code)
        elif category == "BAT":
            source_code = re.sub(r"(?im)^\s*(?:REM\b|::).*$", "", source_code)

        cleaned_lines = [line.rstrip() for line in source_code.splitlines() if line.strip()]
        return "\n".join(cleaned_lines)

    def read_text_with_fallback(self, file_path):
        for enc in ("utf-8-sig", "utf-8", "cp932", "latin-1"):
            try:
                with open(file_path, "r", encoding=enc) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    def _build_new_project_prompt(self, instruction):
        compact_lines = [line.strip() for line in instruction.splitlines() if line.strip()]
        compact_req = "\n".join(compact_lines)

        preset_key = self.combo_preset.get()
        preset_spec = self.NEW_PROJECT_PRESETS.get(preset_key, "")

        sections = ["[新規開発依頼]"]
        if preset_spec:
            sections.append(f"技術仕様: {preset_spec}")
        sections.append(f"要件:\n{compact_req}")

        constraints = ["\n[出力・推論の最適化制約]"]
        if self.var_mvp_only.get():
            constraints.append("- MVP(最小実用構成)とし、原則1ファイルで完結するコードにしてください。")
            constraints.append("- 過剰な抽象化、冗長なコメント、未使用の予備機能は省いてください。")
        if self.var_diff_only.get():
            constraints.append("- 前置き・挨拶・長文解説は不要です。実行可能なコードと最小限の起動手順のみ出力してください。")
            constraints.append("- サブエージェントの展開や過剰な推論は避け、最短で回答してください。")

        if len(constraints) > 1:
            sections.append("\n".join(constraints))

        final_prompt = "\n".join(sections)
        self.txt_preview.delete("1.0", tk.END)
        self.txt_preview.insert("1.0", final_prompt)

        self.root.clipboard_clear()
        self.root.clipboard_append(final_prompt)
        self.root.update()

        est_tokens = int(len(final_prompt) / 3.5)
        self.lbl_stats.config(
            text=f"新規開発プロンプト生成完了 (全体推定約 {est_tokens:,} tokens / クリップボードにコピー済)",
            fg="#0066cc",
        )

    def generate_and_copy(self):
        instruction = self.txt_instruction.get("1.0", tk.END).strip()
        if not instruction:
            messagebox.showwarning("警告", "AIへの開発依頼・作業指示を入力してください。")
            return

        if not self.selected_files:
            self._build_new_project_prompt(instruction)
            return

        raw_targets = self.entry_targets.get().strip()
        target_list = [t.strip() for t in raw_targets.split(",") if t.strip()] if raw_targets else []

        try:
            common_dir = os.path.commonpath(self.selected_files)
            if os.path.isfile(common_dir):
                common_dir = os.path.dirname(common_dir)
        except ValueError:
            common_dir = ""

        total_orig_len = 0
        total_new_len = 0
        combined_sections = []
        fence = chr(96) * 3

        for file_path in self.selected_files:
            if not os.path.exists(file_path):
                messagebox.showerror("エラー", f"ファイルが見つかりません:\n{file_path}")
                return

            category, lang_tag = self.detect_file_category(file_path)
            rel_path = os.path.relpath(file_path, common_dir) if common_dir else os.path.basename(file_path)

            if category == "BINARY":
                orig_size = os.path.getsize(file_path) if os.path.isfile(file_path) else 0
                total_orig_len += orig_size
                if self.var_binary_meta.get():
                    meta_text = self.get_binary_metadata(file_path)
                    total_new_len += len(meta_text)
                    combined_sections.append(f"### File: {rel_path} (Binary)\n{meta_text}")
                else:
                    skip_text = "[Binary file skipped]"
                    total_new_len += len(skip_text)
                    combined_sections.append(f"### File: {rel_path}\n{skip_text}")
                continue

            orig_code = self.read_text_with_fallback(file_path)
            total_orig_len += len(orig_code)
            processed = orig_code

            if category == "PYTHON":
                if target_list:
                    try:
                        extracted = self.extract_ast_targets(processed, target_list)
                        if extracted:
                            processed = extracted
                    except SyntaxError as e:
                        messagebox.showerror("構文エラー", f"{os.path.basename(file_path)} の解析に失敗:\n{e}")
                        return

                if self.var_strip_comments.get():
                    try:
                        processed = self.strip_python_code(processed)
                    except tokenize.TokenError as e:
                        messagebox.showerror("解析エラー", f"{os.path.basename(file_path)} の圧縮中にエラー:\n{e}")
                        return
            else:
                if self.var_strip_comments.get():
                    processed = self.strip_generic_code(processed, category)

            total_new_len += len(processed)
            combined_sections.append(f"### File: {rel_path}\n{fence}{lang_tag}\n{processed}\n{fence}")

        system_constraints = ""
        if self.var_diff_only.get():
            system_constraints = (
                "\n[制約事項]\n"
                "- 前置き・解説・挨拶は一切不要です。\n"
                "- 変更が必要なファイルと箇所のみ、Unified Diff形式または該当箇所のコードのみを出力してください。\n"
                "- サブエージェントの展開や過剰な推論は避け、最短で回答してください。\n"
            )

        all_code_blocks = "\n\n".join(combined_sections)
        final_prompt = f"{instruction}{system_constraints}\n{all_code_blocks}"

        self.txt_preview.delete("1.0", tk.END)
        self.txt_preview.insert("1.0", final_prompt)

        self.root.clipboard_clear()
        self.root.clipboard_append(final_prompt)
        self.root.update()

        reduction = (1 - (total_new_len / total_orig_len)) * 100 if total_orig_len > 0 else 0
        est_tokens = int(len(final_prompt) / 3.5)

        self.lbl_stats.config(
            text=(
                f"既存改修モード ({len(self.selected_files)}ファイル): {reduction:.1f}% 削減 "
                f"({total_orig_len:,} → {total_new_len:,}文字相当 / 全体推定約 {est_tokens:,} tokens)"
            ),
            fg="green",
        )

def main():
    root = tk.Tk()
    app = TokenSaverApp(root)
    root.mainloop()

main()

