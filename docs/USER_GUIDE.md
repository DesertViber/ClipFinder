# Clip Finder — User Guide

Version 1.3.2 Beta 3 | Windows | Midnight Broadcast edition

## 1. Getting started

Install the release installer if one is available, or follow the source installation instructions in the README. Open Clip Finder. The top bar contains Home, My clips, Record and Save locations; Back and Forward restore page history during the current session. The status bar reports work in progress. Allow processing to finish before starting another edit or recording.

## 2. Choose where files are saved

1. Click **Save locations**.
2. Under Original recordings, click **Choose folder…** and select a folder.
3. Repeat under Finished clips for exports.
4. Enable **Ask for a filename and folder before every recording** if you prefer manual naming. Otherwise recordings use timestamped names.
5. Use the folder-opening buttons to inspect your files.

## 3. Browse and search

The Top News ticker refreshes every five minutes. Hover or click Pause to hold the headline; Resume restarts it. Adjust Scroll speed (10–200 pixels/second). Click the headline or Open story to open it in your browser. RSS feeds opens the provider feeds; Find media searches the current headline.

From Home, Browse today’s news opens categorized headlines. Find a video or interview opens the search screen. Enter a topic and select All multimedia, News & videos, News articles, News videos, Podcast episodes, Archive videos or Official sources. Click Search or press Enter. Results appear as providers finish. Click a column heading to sort; click again to reverse. Dates/times are UTC where available. Select a result and click Open selected source and recorder, or double-click the result. Stop search ignores further results from that search. You can also paste a complete HTTP(S) link on Home and click Open source.

## 4. Record computer audio

1. Open a source in your browser or another application and ensure it is audible on the default Windows playback device.
2. Open Record in Clip Finder. The floating recorder stays on top.
3. Select MP3 (smaller, 192 kbps) or WAV (uncompressed capture).
4. Click Record, choose a filename if prompted, and play the desired segment. Avoid notifications and other audio because system loopback captures the playback mix.
5. Click Stop and wait for saving/conversion. My clips opens after successful capture. If MP3 conversion fails, the captured WAV is retained.

## 5. Import and manage files

From Home choose Open an audio or video file. Supported picker extensions include WAV, MP3, MP4, M4A, MKV, WEBM, FLAC and OGG; decoding depends on FFmpeg. The editor extracts audio, not edited video. Imported files stay in their original locations. My clips lists registered files and supported audio found in configured folders. Select a single item for playback, editing or export; use Ctrl/Shift for multiple deletion selections. Delete selected audio sends files to the Recycle Bin, including original imported files. Do not use it merely to remove a library reference.

## 6. Edit and preview

Select a file in My clips and click Edit selected audio. Play original recording opens the editor and starts preparing playback automatically. In the editor:

1. Click Listen to original to prepare and play the full source.
2. Use Play / Resume, Pause, Stop, the seek slider and Volume. The clock displays elapsed and total time. Stop resets playback. Preview preparation may take time for long files.
3. Enter Start (seconds) and End (blank = full file). For example, to extract 1:15 through 1:45, enter 75 and 105. End must exceed start.
4. Select Podcast Enhance for the first six speech tools, or choose individual options. Reset tools clears selections including fade.
5. Click Preview edited audio to render and hear the selected segment and filters inside Clip Finder. Re-preview after changing settings.
6. Click Save as MP3… or Save as WAV… and choose a new filename. The source is not overwritten. Existing destination files may be replaced if you confirm the save dialog.

| Tool | Purpose |
|---|---|
| Reduce background noise | Reduce steady noise |
| Remove low rumble / hum | High-pass and targeted EQ |
| Improve voice clarity | Boost speech presence |
| Reduce harsh S sounds | De-ess speech |
| Even out loud and quiet speech | Compression |
| Normalize podcast volume | Loudness normalization targeting -16 LUFS |
| Shorten long pauses | Remove portions of silence; changes timing |
| Smooth fade in / out | Short fades at both ends |

Podcast Enhance does not automatically remove pauses or add fades. Listen before exporting. Preview files are temporary WAV/OGG files, normally cleaned up when leaving the editor. Output is stereo 48 kHz; MP3 uses 192 kbps. There is no waveform editor or transcription in this release.

## 7. Troubleshooting

| Symptom | Action |
|---|---|
| No recorded audio | Verify the source is audible on the default Windows output device; record several seconds and stop. Check device settings. |
| Only WAV after selecting MP3 | Check the selected format and filename extension; conversion failure preserves WAV. Review the error. |
| Preview does not play | Wait for preparation, check volume and Windows output device; reinstall dependencies if running from source. |
| Search empty or slow | Check internet, try another category or query; providers can rate-limit or change. |
| PowerShell cannot find batch file | Open terminal in the application folder and use `.\Build-Windows.bat` or `.\Start.bat`. |
| Inno Setup cannot find dist files | Build with PyInstaller first; `Test-Path .\dist\ClipFinder\ClipFinder.exe` must return True. |
| Application error | Inspect `%LOCALAPPDATA%\ClipFinder\errors.log` if present. Redact private information before sharing. |

## 8. Upgrade and backup

Close Clip Finder and back up `%LOCALAPPDATA%\ClipFinder` and any custom recording/export folders. During beta, uninstall the installed previous version via Windows Settings > Apps before installing the new installer. Extracted source versions can be removed separately. Do not delete the user data folder. Clean Windows upgrades and uninstall preservation still require testing.

## 9. Recommended first test

Record ten seconds of audio you own, play it in the editor, trim to five seconds, preview Podcast Enhance, export MP3 and WAV, then open both outputs. Report any failures with Windows version, Clip Finder version, steps and sanitized error details.
