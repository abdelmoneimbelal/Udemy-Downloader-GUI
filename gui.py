import json
import os
import queue
import subprocess
import sys
import threading
import webbrowser
from pathlib import Path
from tkinter import Menu, filedialog, messagebox

import customtkinter as ctk

from get_course import clean_url, extract_course_id_from_url


APP_TITLE = "Udemy Downloader By Joe"
GUI_PROGRESS_PREFIX = "__GUI_PROGRESS__"


class DownloaderGUI(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title(APP_TITLE)
        self.geometry("1120x760")
        self.minsize(980, 680)

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.project_dir = Path(__file__).resolve().parent
        self.process = None
        self.output_queue = queue.Queue()
        self.reader_thread = None

        self.course_url = ctk.StringVar()
        self.course_id = ctk.StringVar()
        self.widevine_key = ctk.StringVar()
        self.cookies_path = ctk.StringVar(value=str(self.project_dir / "cookies.txt"))
        self.output_dir = ctk.StringVar(value=str(self.project_dir / "courses"))
        self.concurrent = ctk.IntVar(value=4)
        self.chapter_filter = ctk.StringVar()
        self.start_chapter = ctk.StringVar()
        self.start_lecture = ctk.StringVar()
        self.end_chapter = ctk.StringVar()
        self.end_lecture = ctk.StringVar()
        self.captions = ctk.StringVar(value="en_US")
        self.convert_srt = ctk.BooleanVar(value=False)
        self.skip_captions = ctk.BooleanVar(value=False)
        self.skip_assets = ctk.BooleanVar(value=False)
        self.skip_lectures = ctk.BooleanVar(value=False)
        self.skip_articles = ctk.BooleanVar(value=False)
        self.show_tree = ctk.BooleanVar(value=False)
        self.save_curriculum = ctk.BooleanVar(value=False)
        self.clear_cache = ctk.BooleanVar(value=False)
        self.show_cache = ctk.BooleanVar(value=False)
        self.context_target = None
        self.extract_thread = None
        self.url_fetch_job = None
        self.last_extracted_url = ""
        self.progress_total = 0
        self.progress_done = 0
        self.progress_completed = 0
        self.progress_skipped = 0
        self.progress_failed = 0
        self.lecture_rows = {}

        self._build_layout()
        self._build_context_menu()
        self.course_url.trace_add("write", self._schedule_auto_fetch_course_id)
        self.after(100, self._drain_output_queue)

    def _build_layout(self):
        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(self, corner_radius=0, width=270)
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            sidebar,
            text="Udemy Downloader",
            font=ctk.CTkFont(size=25, weight="bold"),
        ).grid(row=0, column=0, padx=22, pady=(28, 6), sticky="w")

        ctk.CTkLabel(
            sidebar,
            text="واجهة حديثة لتشغيل السكريبت ومتابعة التحميل بسهولة.",
            wraplength=220,
            justify="left",
            text_color=("gray35", "gray75"),
        ).grid(row=1, column=0, padx=22, pady=(0, 24), sticky="w")

        self.start_button = ctk.CTkButton(
            sidebar,
            text="Start Download",
            height=44,
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.start_download,
        )
        self.start_button.grid(row=2, column=0, padx=22, pady=(0, 12), sticky="ew")

        self.stop_button = ctk.CTkButton(
            sidebar,
            text="Stop",
            height=40,
            fg_color="#8a1f2d",
            hover_color="#a32637",
            state="disabled",
            command=self.stop_download,
        )
        self.stop_button.grid(row=3, column=0, padx=22, pady=(0, 12), sticky="ew")

        ctk.CTkButton(
            sidebar,
            text="Open Output Folder",
            height=38,
            fg_color="transparent",
            border_width=1,
            command=self.open_output_folder,
        ).grid(row=4, column=0, padx=22, pady=(0, 12), sticky="ew")

        ctk.CTkButton(
            sidebar,
            text="Open Project Folder",
            height=38,
            fg_color="transparent",
            border_width=1,
            command=lambda: self._open_path(self.project_dir),
        ).grid(row=5, column=0, padx=22, pady=(0, 12), sticky="ew")

        self.status_label = ctk.CTkLabel(
            sidebar,
            text="Ready",
            anchor="w",
            text_color=("gray35", "gray75"),
        )
        self.status_label.grid(row=6, column=0, padx=22, pady=(16, 0), sticky="ew")

        main = ctk.CTkFrame(self, fg_color="transparent")
        main.grid(row=0, column=1, padx=22, pady=22, sticky="nsew")
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        tabs = ctk.CTkTabview(main)
        tabs.grid(row=0, column=0, sticky="ew")
        basic_tab = tabs.add("Basic")
        advanced_tab = tabs.add("Advanced")
        filters_tab = tabs.add("Filters")

        self._build_basic_tab(basic_tab)
        self._build_advanced_tab(advanced_tab)
        self._build_filters_tab(filters_tab)

        log_frame = ctk.CTkFrame(main)
        log_frame.grid(row=1, column=0, pady=(18, 0), sticky="nsew")
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(2, weight=1)

        progress_frame = ctk.CTkFrame(log_frame)
        progress_frame.grid(row=0, column=0, padx=16, pady=(14, 8), sticky="ew")
        progress_frame.grid_columnconfigure(0, weight=1)

        progress_header = ctk.CTkFrame(progress_frame, fg_color="transparent")
        progress_header.grid(row=0, column=0, padx=12, pady=(10, 4), sticky="ew")
        progress_header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            progress_header,
            text="Download Progress",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        self.progress_summary_label = ctk.CTkLabel(
            progress_header,
            text="Waiting for download...",
            text_color=("gray35", "gray75"),
        )
        self.progress_summary_label.grid(row=0, column=1, sticky="e")

        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.grid(row=1, column=0, padx=12, pady=(4, 10), sticky="ew")
        self.progress_bar.set(0)

        self.lecture_list = ctk.CTkScrollableFrame(progress_frame, height=170)
        self.lecture_list.grid(row=2, column=0, padx=12, pady=(0, 12), sticky="ew")
        self.lecture_list.grid_columnconfigure(1, weight=1)

        log_header = ctk.CTkFrame(log_frame, fg_color="transparent")
        log_header.grid(row=1, column=0, padx=16, pady=(6, 8), sticky="ew")
        log_header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            log_header,
            text="Live Log",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkButton(
            log_header,
            text="Clear",
            width=90,
            fg_color="transparent",
            border_width=1,
            command=self.clear_log,
        ).grid(row=0, column=1, sticky="e")

        self.log_text = ctk.CTkTextbox(log_frame, font=ctk.CTkFont(family="Consolas", size=12))
        self.log_text.grid(row=2, column=0, padx=16, pady=(0, 16), sticky="nsew")
        self._attach_text_actions(self.log_text)
        self._append_log("Ready. Fill course URL or ID, then click Start Download.\n")

    def _build_basic_tab(self, tab):
        tab.grid_columnconfigure(1, weight=1)

        self._label(tab, "Course URL", 0)
        url_row = ctk.CTkFrame(tab, fg_color="transparent")
        url_row.grid(row=0, column=1, columnspan=2, padx=12, pady=10, sticky="ew")
        url_row.grid_columnconfigure(0, weight=1)

        self._entry(
            url_row,
            textvariable=self.course_url,
            placeholder_text="https://www.udemy.com/course/...",
        ).grid(row=0, column=0, sticky="ew")

        self.extract_button = ctk.CTkButton(
            url_row,
            text="Get ID",
            width=92,
            command=self.fetch_course_id,
        )
        self.extract_button.grid(row=0, column=1, padx=(10, 0))

        self._label(tab, "Course ID", 1)
        self._entry(tab, textvariable=self.course_id, placeholder_text="Optional if URL is provided").grid(
            row=1, column=1, padx=12, pady=10, sticky="ew"
        )
        self.id_status_label = ctk.CTkLabel(tab, text="", text_color=("gray35", "gray75"), anchor="w")
        self.id_status_label.grid(row=1, column=2, padx=(0, 12), pady=10, sticky="w")

        self._label(tab, "Cookies File", 2)
        self._path_row(tab, self.cookies_path, 2, self.browse_cookies)

        self._label(tab, "Output Folder", 3)
        self._path_row(tab, self.output_dir, 3, self.browse_output)

        self._label(tab, "Concurrent Downloads", 4)
        ctk.CTkSlider(tab, from_=1, to=25, number_of_steps=24, variable=self.concurrent).grid(
            row=4, column=1, padx=12, pady=10, sticky="ew"
        )
        ctk.CTkLabel(tab, textvariable=self.concurrent, width=42).grid(row=4, column=2, padx=(0, 12), pady=10)

    def _build_advanced_tab(self, tab):
        tab.grid_columnconfigure(1, weight=1)

        self._label(tab, "Widevine Key", 0)
        self._entry(tab, textvariable=self.widevine_key, placeholder_text="key_id:key_value", show="*").grid(
            row=0, column=1, columnspan=2, padx=12, pady=10, sticky="ew"
        )

        self._label(tab, "Captions", 1)
        self._entry(tab, textvariable=self.captions, placeholder_text="en_US,es,fr").grid(
            row=1, column=1, columnspan=2, padx=12, pady=10, sticky="ew"
        )

        options = [
            ("Convert captions to SRT", self.convert_srt),
            ("Show curriculum tree", self.show_tree),
            ("Save curriculum JSON", self.save_curriculum),
            ("Clear cache before start", self.clear_cache),
            ("Show cache only", self.show_cache),
        ]
        for index, (text, var) in enumerate(options, start=2):
            ctk.CTkCheckBox(tab, text=text, variable=var).grid(
                row=index, column=1, padx=12, pady=8, sticky="w"
            )

    def _build_filters_tab(self, tab):
        tab.grid_columnconfigure(1, weight=1)

        self._label(tab, "Chapters", 0)
        self._entry(tab, textvariable=self.chapter_filter, placeholder_text="1,3-5,7").grid(
            row=0, column=1, columnspan=2, padx=12, pady=10, sticky="ew"
        )

        ctk.CTkLabel(
            tab,
            text="Lecture numbers are within each chapter (1, 2, 3…), not global Udemy numbers.",
            text_color=("gray35", "gray75"),
            wraplength=520,
            justify="left",
        ).grid(row=1, column=1, columnspan=2, padx=12, pady=(0, 6), sticky="w")

        field_specs = [
            ("Start Chapter", self.start_chapter, ""),
            ("Start Lecture (in chapter)", self.start_lecture, "e.g. 1"),
            ("End Chapter", self.end_chapter, ""),
            ("End Lecture (in chapter)", self.end_lecture, "e.g. 67 for ch.7"),
        ]
        for index, (label, var, placeholder) in enumerate(field_specs, start=2):
            self._label(tab, label, index)
            self._entry(tab, textvariable=var, placeholder_text=placeholder).grid(
                row=index, column=1, columnspan=2, padx=12, pady=10, sticky="ew"
            )

        skip_frame = ctk.CTkFrame(tab, fg_color="transparent")
        skip_frame.grid(row=6, column=1, columnspan=2, padx=12, pady=(12, 6), sticky="ew")
        skip_frame.grid_columnconfigure((0, 1), weight=1)

        skip_options = [
            ("Skip captions", self.skip_captions),
            ("Skip assets", self.skip_assets),
            ("Skip lectures", self.skip_lectures),
            ("Skip articles", self.skip_articles),
        ]
        for index, (text, var) in enumerate(skip_options):
            ctk.CTkCheckBox(skip_frame, text=text, variable=var).grid(
                row=index // 2, column=index % 2, padx=(0, 20), pady=8, sticky="w"
            )

    def _label(self, parent, text, row):
        ctk.CTkLabel(parent, text=text, anchor="w").grid(row=row, column=0, padx=(12, 0), pady=10, sticky="w")

    def _entry(self, parent, **kwargs):
        entry = ctk.CTkEntry(parent, **kwargs)
        self._attach_text_actions(entry)
        return entry

    def _path_row(self, parent, variable, row, command):
        row_frame = ctk.CTkFrame(parent, fg_color="transparent")
        row_frame.grid(row=row, column=1, columnspan=2, padx=12, pady=10, sticky="ew")
        row_frame.grid_columnconfigure(0, weight=1)
        self._entry(row_frame, textvariable=variable).grid(row=0, column=0, sticky="ew")
        ctk.CTkButton(row_frame, text="Browse", width=92, command=command).grid(row=0, column=1, padx=(10, 0))

    def _build_context_menu(self):
        self.context_menu = Menu(self, tearoff=0)
        self.context_menu.add_command(label="Cut", command=lambda: self._text_action("cut"))
        self.context_menu.add_command(label="Copy", command=lambda: self._text_action("copy"))
        self.context_menu.add_command(label="Paste", command=lambda: self._text_action("paste"))
        self.context_menu.add_separator()
        self.context_menu.add_command(label="Select All", command=lambda: self._text_action("select_all"))

    def _attach_text_actions(self, widget):
        target = self._native_text_widget(widget)
        for bind_target in {widget, target}:
            bind_target.bind("<Button-3>", lambda event, w=target: self._show_context_menu(event, w), add="+")
            bind_target.bind("<Control-KeyPress>", lambda event, w=target: self._handle_text_shortcut(event, w), add="+")
            bind_target.bind("<Shift-Insert>", lambda event, w=target: self._generate_text_event(w, "<<Paste>>"), add="+")
            bind_target.bind("<Control-Insert>", lambda event, w=target: self._generate_text_event(w, "<<Copy>>"), add="+")

    def _show_context_menu(self, event, widget):
        self.context_target = widget
        widget.focus_set()
        self.context_menu.tk_popup(event.x_root, event.y_root)

    def _text_action(self, action):
        if not self.context_target:
            return

        if action == "select_all":
            self._select_all(self.context_target)
            return

        virtual_event = {
            "cut": "<<Cut>>",
            "copy": "<<Copy>>",
            "paste": "<<Paste>>",
        }[action]
        self._generate_text_event(self.context_target, virtual_event)

    def _handle_text_shortcut(self, event, widget):
        # keycode keeps Ctrl shortcuts working even if the keyboard layout is Arabic.
        key = (event.keysym or "").lower()
        keycode_actions = {
            65: "select_all",
            67: "<<Copy>>",
            86: "<<Paste>>",
            88: "<<Cut>>",
        }
        key_actions = {
            "a": "select_all",
            "c": "<<Copy>>",
            "v": "<<Paste>>",
            "x": "<<Cut>>",
        }
        action = keycode_actions.get(event.keycode) or key_actions.get(key)

        if action == "select_all":
            return self._select_all(widget)
        if action:
            return self._generate_text_event(widget, action)
        return None

    def _generate_text_event(self, widget, virtual_event):
        target = self._native_text_widget(widget)
        target.event_generate(virtual_event)
        return "break"

    def _select_all(self, widget):
        target = self._native_text_widget(widget)
        try:
            target.select_range(0, "end")
            target.icursor("end")
        except Exception:
            target.tag_add("sel", "1.0", "end")
            target.mark_set("insert", "end")
        return "break"

    def _native_text_widget(self, widget):
        return getattr(widget, "_entry", getattr(widget, "_textbox", widget))

    def browse_cookies(self):
        path = filedialog.askopenfilename(
            title="Select cookies.txt",
            filetypes=[("Cookie files", "*.txt"), ("All files", "*.*")],
        )
        if path:
            self.cookies_path.set(path)

    def browse_output(self):
        path = filedialog.askdirectory(title="Select output folder")
        if path:
            self.output_dir.set(path)

    def fetch_course_id(self):
        course_url = self.course_url.get().strip()
        if not course_url:
            messagebox.showerror(APP_TITLE, "Enter a Udemy course URL first.")
            return
        if "udemy.com" not in course_url.lower():
            messagebox.showerror(APP_TITLE, "Enter a valid Udemy URL.")
            return
        if self.extract_thread and self.extract_thread.is_alive():
            return

        self._set_extracting_state(True, "Fetching ID...")
        self.extract_thread = threading.Thread(
            target=self._fetch_course_id_worker,
            args=(course_url,),
            daemon=True,
        )
        self.extract_thread.start()

    def _schedule_auto_fetch_course_id(self, *_):
        if self.url_fetch_job:
            self.after_cancel(self.url_fetch_job)

        course_url = self.course_url.get().strip()
        if "udemy.com/course/" not in course_url.lower():
            return
        if course_url == self.last_extracted_url:
            return

        self.url_fetch_job = self.after(1200, self._auto_fetch_course_id)

    def _auto_fetch_course_id(self):
        self.url_fetch_job = None
        course_url = self.course_url.get().strip()
        if "udemy.com/course/" not in course_url.lower():
            return
        if course_url == self.last_extracted_url:
            return

        self.fetch_course_id()

    def _fetch_course_id_worker(self, course_url):
        try:
            cleaned_url = clean_url(course_url)
            course_id = extract_course_id_from_url(cleaned_url)
        except Exception as exc:
            self.after(0, lambda: self._finish_course_id_fetch(None, str(exc)))
            return

        self.after(0, lambda: self._finish_course_id_fetch(course_id, None))

    def _finish_course_id_fetch(self, course_id, error):
        self._set_extracting_state(False)

        if error:
            self.id_status_label.configure(text="Failed")
            self._append_log(f"Failed to get course ID: {error}\n")
            messagebox.showerror(APP_TITLE, f"Failed to get course ID:\n{error}")
            return

        if not course_id:
            self.id_status_label.configure(text="Not found")
            messagebox.showerror(APP_TITLE, "Could not extract Course ID from this URL.")
            return

        self.course_id.set(str(course_id))
        self.last_extracted_url = self.course_url.get().strip()
        self.id_status_label.configure(text=f"ID: {course_id}")
        self._append_log(f"Course ID extracted: {course_id}\n")

    def _set_extracting_state(self, extracting, text=""):
        if hasattr(self, "extract_button"):
            self.extract_button.configure(state="disabled" if extracting else "normal")
        if hasattr(self, "id_status_label"):
            self.id_status_label.configure(text=text)

    def start_download(self):
        if self.process and self.process.poll() is None:
            messagebox.showinfo(APP_TITLE, "A download is already running.")
            return

        try:
            command, env = self._build_command()
        except ValueError as exc:
            messagebox.showerror(APP_TITLE, str(exc))
            return

        self.clear_log()
        self._reset_progress()
        self._append_log("$ " + " ".join(command) + "\n\n")
        self._set_running_state(True)

        self.process = subprocess.Popen(
            command,
            cwd=self.project_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        self.reader_thread = threading.Thread(target=self._read_process_output, daemon=True)
        self.reader_thread.start()

    def _build_command(self):
        course_url = self.course_url.get().strip()
        course_id = self.course_id.get().strip()

        if not course_url and not course_id:
            raise ValueError("Enter a course URL or course ID.")

        command = [sys.executable, "main.py"]

        if course_id:
            if not course_id.isdigit():
                raise ValueError("Course ID must contain digits only.")
            command.extend(["--id", course_id])
        elif course_url:
            command.extend(["--url", course_url])

        self._add_optional_arg(command, "--key", self.widevine_key.get())
        self._add_optional_arg(command, "--cookies", self.cookies_path.get())
        command.extend(["--concurrent", str(int(self.concurrent.get()))])
        self._add_optional_arg(command, "--chapter", self.chapter_filter.get())
        self._add_int_arg(command, "--start-chapter", self.start_chapter.get())
        self._add_int_arg(command, "--start-lecture", self.start_lecture.get())
        self._add_int_arg(command, "--end-chapter", self.end_chapter.get())
        self._add_int_arg(command, "--end-lecture", self.end_lecture.get())
        self._add_optional_arg(command, "--captions", self.captions.get())

        if self.convert_srt.get():
            command.append("--srt")
        if self.skip_captions.get():
            command.append("--skip-captions")
        if self.skip_assets.get():
            command.append("--skip-assets")
        if self.skip_lectures.get():
            command.append("--skip-lectures")
        if self.skip_articles.get():
            command.append("--skip-articles")
        if self.show_tree.get():
            command.append("--tree")
        if self.save_curriculum.get():
            command.extend(["--save", "course_curriculum.json"])
        if self.clear_cache.get():
            command.append("--clear-cache")
        if self.show_cache.get():
            command.append("--show-cache")

        output_dir = self.output_dir.get().strip()
        if not output_dir:
            raise ValueError("Choose an output folder.")

        cookies_path = self.cookies_path.get().strip()
        if not cookies_path:
            raise ValueError("Choose a cookies.txt file.")

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        env["GUI_PROGRESS"] = "1"
        env["OUTPUT_DIR"] = output_dir
        env["COOKIES_PATH"] = cookies_path

        return command, env

    def _add_optional_arg(self, command, flag, value):
        value = value.strip()
        if value:
            command.extend([flag, value])

    def _add_int_arg(self, command, flag, value):
        value = value.strip()
        if not value:
            return
        if not value.isdigit():
            raise ValueError(f"{flag} must contain digits only.")
        command.extend([flag, value])

    def _reset_progress(self):
        self.progress_total = 0
        self.progress_done = 0
        self.progress_completed = 0
        self.progress_skipped = 0
        self.progress_failed = 0
        self.lecture_rows = {}
        self.progress_bar.set(0)
        self.progress_summary_label.configure(text="Preparing...")

        for widget in self.lecture_list.winfo_children():
            widget.destroy()

    def _handle_progress_event(self, data):
        event = data.get("event")

        if event == "selection":
            self.progress_total = int(data.get("total", 0))
            self.progress_done = 0
            self.progress_completed = 0
            self.progress_skipped = 0
            self.progress_failed = 0

            for widget in self.lecture_list.winfo_children():
                widget.destroy()
            self.lecture_rows = {}

            for lecture in data.get("lectures", []):
                self._upsert_lecture_row(lecture, "Waiting")
            self._refresh_progress_summary()
            return

        lecture_id = str(data.get("lecture_id", ""))
        if not lecture_id:
            return

        status_map = {
            "lecture_started": "Downloading",
            "lecture_progress": "Downloading",
            "lecture_skipped": "Skipped",
            "lecture_completed": "Completed",
            "lecture_failed": "Failed",
        }
        status = status_map.get(event)
        if not status:
            return

        if event == "lecture_progress" and data.get("percent") is not None:
            status = f"{float(data['percent']):.0f}%"

        self._upsert_lecture_row(data, status)

        if event in {"lecture_skipped", "lecture_completed", "lecture_failed"}:
            if not self.lecture_rows[lecture_id].get("counted"):
                self.progress_done += 1
                self.lecture_rows[lecture_id]["counted"] = True

            if event == "lecture_skipped":
                self.progress_skipped += 1
            elif event == "lecture_completed":
                self.progress_completed += 1
            elif event == "lecture_failed":
                self.progress_failed += 1

        self._refresh_progress_summary()

    def _upsert_lecture_row(self, lecture, status):
        lecture_id = str(lecture.get("lecture_id", ""))
        title = lecture.get("title", "Unknown lecture")
        chapter_index = lecture.get("chapter_index", "?")
        lecture_index = lecture.get("lecture_index", "?")

        if lecture_id in self.lecture_rows:
            row = self.lecture_rows[lecture_id]
            row["status_label"].configure(text=status, text_color=self._status_color(status))
            return

        row_index = len(self.lecture_rows)
        number = f"{chapter_index}.{lecture_index}"

        number_label = ctk.CTkLabel(self.lecture_list, text=number, width=52, anchor="w")
        number_label.grid(row=row_index, column=0, padx=(6, 10), pady=4, sticky="w")

        title_label = ctk.CTkLabel(self.lecture_list, text=title, anchor="w", wraplength=650)
        title_label.grid(row=row_index, column=1, padx=(0, 10), pady=4, sticky="ew")

        status_label = ctk.CTkLabel(
            self.lecture_list,
            text=status,
            width=105,
            anchor="e",
            text_color=self._status_color(status),
        )
        status_label.grid(row=row_index, column=2, padx=(0, 6), pady=4, sticky="e")

        self.lecture_rows[lecture_id] = {
            "status_label": status_label,
            "counted": False,
        }

    def _status_color(self, status):
        if status.endswith("%"):
            return "#4aa3ff"

        return {
            "Waiting": ("gray35", "gray70"),
            "Downloading": "#4aa3ff",
            "Skipped": "#f0b84b",
            "Completed": "#39d98a",
            "Failed": "#ff5c7a",
        }.get(status, ("gray35", "gray75"))

    def _refresh_progress_summary(self):
        if self.progress_total <= 0:
            self.progress_bar.set(0)
            self.progress_summary_label.configure(text="Waiting for download...")
            return

        percent = min(self.progress_done / self.progress_total, 1)
        self.progress_bar.set(percent)
        self.progress_summary_label.configure(
            text=(
                f"{self.progress_done}/{self.progress_total} "
                f"({percent * 100:.0f}%) | "
                f"Done: {self.progress_completed} | "
                f"Skipped: {self.progress_skipped} | "
                f"Failed: {self.progress_failed}"
            )
        )

    def _read_process_output(self):
        try:
            for line in self.process.stdout:
                progress_index = line.find(GUI_PROGRESS_PREFIX)
                if progress_index != -1:
                    try:
                        payload_text = line[progress_index + len(GUI_PROGRESS_PREFIX):].strip()
                        payload, _ = json.JSONDecoder().raw_decode(payload_text)
                        self.output_queue.put(("progress", payload))
                    except json.JSONDecodeError:
                        self.output_queue.put(line)
                    continue
                self.output_queue.put(line)
            exit_code = self.process.wait()
            self.output_queue.put(f"\nProcess finished with exit code {exit_code}.\n")
        except Exception as exc:
            self.output_queue.put(f"\nGUI reader error: {exc}\n")
        finally:
            self.output_queue.put(None)

    def _drain_output_queue(self):
        try:
            while True:
                item = self.output_queue.get_nowait()
                if item is None:
                    self._set_running_state(False)
                    continue
                if isinstance(item, tuple) and item[0] == "progress":
                    self._handle_progress_event(item[1])
                    continue
                self._append_log(item)
        except queue.Empty:
            pass
        self.after(100, self._drain_output_queue)

    def stop_download(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            self._append_log("\nStopping download...\n")
            self.status_label.configure(text="Stopping...")

    def _set_running_state(self, running):
        self.start_button.configure(state="disabled" if running else "normal")
        self.stop_button.configure(state="normal" if running else "disabled")
        self.status_label.configure(text="Running..." if running else "Ready")

    def _append_log(self, text):
        self.log_text.insert("end", text)
        self.log_text.see("end")

    def clear_log(self):
        self.log_text.delete("1.0", "end")

    def open_output_folder(self):
        path = Path(self.output_dir.get().strip() or self.project_dir / "courses")
        path.mkdir(parents=True, exist_ok=True)
        self._open_path(path)

    def _open_path(self, path):
        path = Path(path)
        if sys.platform == "win32":
            os.startfile(path)
        else:
            webbrowser.open(path.as_uri())


if __name__ == "__main__":
    app = DownloaderGUI()
    app.mainloop()
