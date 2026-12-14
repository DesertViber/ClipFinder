# Clip Finder

![Clip Finder logo](assets/logo.png)

**Find it. Capture it. Clip it.**

Clip Finder is a Windows desktop toolkit for multimedia research, system audio recording and non-destructive audio editing. Built for podcasters, content creators and researchers, it brings discovery, capture and clip preparation into one workflow.

**Current release: v1.3.2 Beta 3.** Native Windows playback, packaging and clean-machine installation are still being tested.

## Features

- Live news ticker with clickable headlines, RSS links, pause and adjustable scroll speed.
- Search news articles, videos, podcast episodes, Internet Archive videos and domain-filtered official sources. Results arrive progressively and include UTC dates when available.
- Open source pages in your browser and capture authorized system audio using an always-on-top recorder.
- Save recordings as MP3 (192 kbps) or WAV; configure recording and export folders.
- Import existing audio or video files and manage saved clips.
- Listen to original and edited audio inside the editor with play, pause, stop, seek and volume controls.
- Trim by time, apply Podcast Enhance or individual filters, and export MP3/WAV without overwriting the source.
- Midnight Broadcast interface with color-coded controls and custom branding.

## Installation

### Windows users

If a compiled installer is attached to a GitHub release, download `ClipFinder-Setup-1.3.2-beta3.exe`, run it and follow the prompts. Launch Clip Finder from the Start menu or optional desktop shortcut. Python is not intended to be required for the packaged version. This source archive does not contain a compiled installer.

### Run from source

Use Windows 10/11 (64-bit target), Python 3.12 (64-bit, with Python launcher), an audio playback device and internet access for discovery and initial dependency installation.

1. Clone or download this repository and extract it to a local folder outside OneDrive.
2. Open PowerShell in the folder containing `app.py`.
3. Run `./Install.bat` (or `.\Install.bat` in PowerShell).
4. Run `.\Start.bat`.

### Build the installer

Run `.\Build-Windows.bat` on Windows. Verify `dist\ClipFinder\ClipFinder.exe` launches. Open `ClipFinder.iss` in Inno Setup and select Build > Compile. The installer is written to `installer\ClipFinder-Setup-1.3.2-beta3.exe`. Distribute the installer, not the executable alone: the PyInstaller onedir build requires its companion files.

## Quick start

Open **Find a video or interview**, enter a query, choose a category and search. Select a result and open its source and recorder. Play the authorized source in your browser, choose MP3 or WAV, then Record and Stop. In **My clips**, select the recording and open **Edit selected audio**. Listen to the original, enter trim times in seconds, choose enhancement tools, preview and export to a new file.

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Changelog](CHANGELOG.md)
- [Beta release notes](docs/RELEASE_NOTES.md)
- [Contributing and reporting issues](CONTRIBUTING.md)
- [Windows test checklist](Windows-Test-Checklist.csv)

## Data and privacy

Settings, library metadata and default recordings are stored under `%LOCALAPPDATA%\ClipFinder`. Custom folders may be elsewhere. Imported files are referenced in place; deleting them from My clips can delete the original file (via Recycle Bin). Back up important recordings before upgrades. Search queries are sent to external providers; opening a result launches your browser. No transcription or AI model is required. Recording and editing use local processing. Review logs and metadata for personal paths or source URLs before sharing them.

## Technology

Python, Tkinter, PyAudioWPatch (WASAPI loopback), FFmpeg via imageio-ffmpeg, Pygame, requests, feedparser, yt-dlp and Send2Trash. PyInstaller and Inno Setup are used for Windows distribution.

## Limitations and responsible use

External providers may change, rate-limit or return incomplete results. Official sources is a domain-filtered news search, not a direct government feed. Stop search ignores pending results; requests may finish in the background. The recorder captures the default playback device, including notifications and other audible applications. Only record and redistribute material you have permission or a lawful basis to use; respect source terms and copyright. The installer is not yet digitally signed. Beta builds may contain defects.

## License

No project license has been selected yet. Public availability does not grant permission to redistribute or modify this project. Third-party components retain their own licenses. Review their distribution obligations before publishing binaries.
