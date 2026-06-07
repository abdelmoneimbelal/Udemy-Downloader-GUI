# Udemy Downloader GUI

![License](https://img.shields.io/badge/License-MIT-blue.svg)
![Python](https://img.shields.io/badge/Python-3.8+-green.svg)
![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)
![Purpose](https://img.shields.io/badge/Purpose-Educational%20Only-orange.svg)

A Python-based Udemy course downloader with a modern desktop GUI and a powerful command-line interface. It supports course metadata fetching, selective downloads, subtitles, supplementary assets, resume cache, concurrent downloads, and live progress tracking.

Maintained by **Abdelmoneim Belal**.

Repository: [abdelmoneimbelal/Udemy-Downloader-GUI](https://github.com/abdelmoneimbelal/Udemy-Downloader-GUI)

> **Educational use only:** This project is intended for personal, educational, and research use. You are responsible for complying with Udemy's Terms of Service, copyright rules, and all applicable laws. Read [`LEGAL_DISCLAIMER.md`](LEGAL_DISCLAIMER.md) before using this tool.

## Highlights

- **Modern GUI:** Desktop interface built with `customtkinter`.
- **Auto Course ID Detection:** Paste a Udemy course URL and the GUI can fetch the course ID automatically.
- **Live Progress Panel:** See selected videos, current status, per-video percentage, completed items, skipped items, and failed downloads.
- **Full Course Download:** Download course videos, captions, articles, and supplementary assets.
- **Selective Download:** Download all content, specific chapters, chapter ranges, or lecture ranges.
- **Resume Cache:** Already-downloaded lectures are detected and skipped automatically.
- **Concurrent Downloads:** Configure download concurrency from the GUI or CLI.
- **Cookie Authentication:** Uses exported Udemy browser cookies.
- **Optional DRM Workflow:** Supports Widevine key input for DRM-protected content when the required tools are available.

## Requirements

Install these before running the downloader:

- **Python 3.8+**
- **FFmpeg**, available in your system `PATH`
- **N_m3u8DL-RE**, available in your system `PATH` or placed in the project folder as `n_m3u8dl-re.exe`
- **Shaka Packager** for DRM-protected content, available in your system `PATH` or placed in the project folder as `shaka-packager.exe`

Install Python packages with:

```bash
pip install -r requirements.txt
```

The current Python dependencies are:

```text
requests>=2.31.0
rich>=13.7.0
pathvalidate>=3.2.0
python-dotenv>=1.0.0
m3u8>=6.0.0
webvtt-py>=0.5.1
customtkinter>=5.2.2
```

## Installation

Clone or extract the project, then install dependencies:

```bash
git clone https://github.com/abdelmoneimbelal/Udemy-Downloader-GUI.git
cd Udemy-Downloader-GUI
pip install -r requirements.txt
```

If you downloaded a release ZIP, extract it, open a terminal inside the extracted folder, then run:

```bash
pip install -r requirements.txt
```

## Cookie Setup

Udemy authentication requires your browser cookies. Use only an account and courses you are legally allowed to access.

**Recommended JSON method:**

1. Log in to Udemy in your browser.
2. Export cookies with a cookie export extension.
3. Save the exported JSON as `cookies.json` in the project folder.
4. The app can convert `cookies.json` to `cookies.txt` automatically when needed.

**Netscape cookie file method:**

1. Export cookies in Netscape format.
2. Save the file as `cookies.txt`.
3. Select it from the GUI or pass it with `--cookies`.

Do not share `cookies.json` or `cookies.txt`. They can contain active login session data.

## Configuration

Create a `.env` file when you want persistent defaults:

```env
COOKIES_PATH=cookies.txt
COOKIES_JSON_PATH=cookies.json
OUTPUT_DIR=courses
CONCURRENT_DOWNLOADS=4
SUBTITLE_LANG=en
N_M3U8DL_RE_PATH=n_m3u8dl-re.exe
SHAKA_PACKAGER_PATH=shaka-packager.exe
WIDEVINE_KEY=key_id:key_value
COURSE_LINK=https://www.udemy.com/course/your-course/
```

Most values can also be set directly from the GUI.

## Modern GUI

Start the desktop interface with:

```bash
python gui.py
```

The GUI is the easiest way to use the downloader. It provides:

- Course URL input with automatic Course ID extraction.
- Manual Course ID input.
- Cookie file picker.
- Output folder picker.
- Concurrent download slider.
- Caption language input and SRT conversion option.
- Chapter and lecture filters.
- Skip toggles for captions, assets, lectures, and articles.
- Start and Stop controls.
- Live log viewer.
- Progress panel showing video names, current percentage, completed items, skipped items, and failed items.
- Right-click menu and keyboard shortcuts for copy, paste, cut, and select all.

### GUI Workflow

1. Run `python gui.py`.
2. Paste the Udemy course URL in `Course URL`.
3. Wait for the GUI to fill `Course ID`, or click `Get ID`.
4. Select your `cookies.txt` file.
5. Choose the output folder.
6. Set chapters, lectures, captions, and concurrency as needed.
7. Click `Start Download`.
8. Watch the progress panel and live log.

### Lecture Filter Note

Lecture numbers are counted inside each chapter, not globally across the whole course.

For example, if chapter 7 contains 67 lectures, valid lecture numbers for that chapter are `1` through `67`. A global Udemy lecture number such as `116` will not match chapter 7 unless that chapter itself has a lecture number `116`.

## Command-Line Usage

Download by URL:

```bash
python main.py --url "https://www.udemy.com/course/course-name/"
```

Download by Course ID:

```bash
python main.py --id 1234567
```

Download with a custom cookie file:

```bash
python main.py --id 1234567 --cookies "cookies.txt"
```

Download specific chapters:

```bash
python main.py --id 1234567 --chapter "1,3-5,7"
```

Download a lecture range inside one chapter:

```bash
python main.py --id 1234567 --start-chapter 2 --start-lecture 5 --end-chapter 2 --end-lecture 10
```

Download with subtitles and SRT conversion:

```bash
python main.py --id 1234567 --captions "en_US,es,fr" --srt
```

Download with higher concurrency:

```bash
python main.py --id 1234567 --concurrent 8
```

Use a Widevine key for DRM-protected content:

```bash
python main.py --id 1234567 --key "key_id:key_value"
```

## Course ID Extraction

You can extract a Course ID without starting a download:

```bash
python get_course.py "https://www.udemy.com/course/course-name/"
```

Or use `COURSE_LINK` from `.env`:

```bash
python get_course.py
```

The GUI can do this automatically when you paste a course URL.

## Main CLI Options

| Option | Description | Example |
| --- | --- | --- |
| `--url`, `-u` | Udemy course URL | `--url "https://www.udemy.com/course/name/"` |
| `--id`, `-i` | Udemy course ID | `--id 1234567` |
| `--cookies`, `-c` | Path to cookie file | `--cookies "cookies.txt"` |
| `--key`, `-k` | Widevine key | `--key "key_id:key_value"` |
| `--concurrent`, `-cn` | Concurrent downloads, capped between 1 and 25 | `--concurrent 8` |
| `--chapter` | Specific chapters and ranges | `--chapter "1,3-5,7"` |
| `--start-chapter` | Start chapter number | `--start-chapter 3` |
| `--start-lecture` | Start lecture number inside the start chapter | `--start-lecture 2` |
| `--end-chapter` | End chapter number | `--end-chapter 5` |
| `--end-lecture` | End lecture number inside the end chapter | `--end-lecture 10` |
| `--captions` | Caption languages | `--captions "en_US,es"` |
| `--srt` | Convert captions to SRT | `--srt` |
| `--skip-captions` | Skip caption downloads | `--skip-captions` |
| `--skip-assets` | Skip supplementary assets | `--skip-assets` |
| `--skip-lectures` | Skip video lectures | `--skip-lectures` |
| `--skip-articles` | Skip article downloads | `--skip-articles` |
| `--save` | Save curriculum JSON | `--save curriculum.json` |
| `--load` | Load curriculum JSON | `--load curriculum.json` |
| `--tree` | Print or save a curriculum tree | `--tree` |
| `--clear-cache` | Clear the course download cache | `--clear-cache` |
| `--show-cache` | Show cache status and exit | `--show-cache` |

## Output Structure

Downloaded content is saved under the configured output directory:

```text
courses/
└── Course Name/
    ├── 01. Chapter Name/
    │   ├── 01. Lecture Title.mp4
    │   ├── 02. Another Lecture.mp4
    │   ├── subtitles/
    │   └── resources/
    └── 02. Next Chapter/
```

The downloader also writes:

- `cache/course_<id>.json` for resume tracking.
- `logs/YYYY-MM-DD.log` for application logs.

## Project Structure

```text
Udemy-Downloader-GUI/
├── gui.py                    # Modern desktop GUI
├── main.py                   # Main downloader CLI
├── get_course.py             # Course ID extractor
├── download_cache.py         # Resume/cache tracking
├── constants.py              # URLs, logging, shared helpers
├── utils/                    # Video, caption, article, and asset processors
├── cache/                    # Course download cache
├── logs/                     # Runtime logs
├── courses/                  # Default output directory
├── requirements.txt          # Python dependencies
├── cookies.json              # Optional browser-exported cookies
├── cookies.txt               # Netscape cookie file
└── README.md
```

## Troubleshooting

### The GUI does not start

Run:

```bash
pip install -r requirements.txt
python gui.py
```

If `customtkinter` is missing, reinstall dependencies.

### Course ID is not extracted

Make sure the URL contains `udemy.com/course/`. If the automatic extractor fails, try:

```bash
python get_course.py "https://www.udemy.com/course/course-name/"
```

### Login or permission errors

Refresh your cookies by logging in to Udemy again and exporting a new `cookies.json` or `cookies.txt`.

### Nothing downloads after setting chapter and lecture filters

Lecture numbers are per chapter. If the chosen chapter has 67 lectures, use numbers from `1` to `67` for that chapter.

### DRM videos do not work

Check that:

- Your Widevine key uses `key_id:key_value`.
- `shaka-packager.exe` is available.
- `n_m3u8dl-re.exe` is available.
- The key is valid for the content.

### Downloads fail or are slow

Try reducing concurrency:

```bash
python main.py --id 1234567 --concurrent 2
```

Also verify your internet connection, disk space, FFmpeg installation, cookies, and course access.

## Security Notes

- Never commit or share `cookies.json`, `cookies.txt`, `.env`, or Widevine keys.
- Keep downloaded material for legitimate personal use only.
- Respect copyright, licensing, and platform terms.

## License

This project is released under the MIT License. See [`LICENSE`](LICENSE).

## Disclaimer

This software is provided for educational and personal-use scenarios only. The authors are not responsible for misuse, account issues, copyright violations, or violations of Udemy's Terms of Service.

---

**Udemy Downloader GUI** by **Abdelmoneim Belal** - desktop GUI and CLI tools for offline course access where legally permitted.
