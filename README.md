<p align="center">
  <b>English</b> · <a href="README.pt-BR.md">Português (Brasil)</a>
</p>

<p align="center">
  <img src="docs/img/banner.svg" alt="Subhound — a hound that sniffs out the right subtitles for your videos" width="900">
</p>

<p align="center">
  <b>Point it at a folder of movies and series: it searches five subtitle providers at once and shows which subtitle fits each file.</b><br>
  A desktop window, not a terminal. No installer, no Python — a single ~12 MB <code>.exe</code>.
</p>

<p align="center">
  <a href="https://github.com/gSalzmann/subhound/releases/latest/download/Subhound.exe"><img alt="Download Subhound.exe" src="https://img.shields.io/badge/Download-Subhound.exe-FF9F1C?style=for-the-badge&logo=windows&logoColor=white"></a>
  <br><sub>Windows 10/11 x64 · <a href="https://github.com/gSalzmann/subhound/releases/latest">release notes</a> · built from the source by <a href="https://github.com/gSalzmann/subhound/actions/workflows/build.yml">GitHub Actions</a></sub>
</p>

<p align="center">
  <img alt="Windows 10/11" src="https://img.shields.io/badge/Windows-10%20%7C%2011-0078D4?logo=windows&logoColor=white">
  <img alt="Portable" src="https://img.shields.io/badge/portable-no%20install-2EA043">
  <img alt="5 providers" src="https://img.shields.io/badge/providers-5-FF9F1C">
  <img alt="English and Portuguese" src="https://img.shields.io/badge/interface-English%20%7C%20Portugu%C3%AAs-8957E5">
  <img alt="Python + WebView2" src="https://img.shields.io/badge/Python-pywebview%20%2B%20WebView2-3776AB?logo=python&logoColor=white">
  <a href="LICENSE"><img alt="MIT license" src="https://img.shields.io/badge/license-MIT-8B949E"></a>
</p>

---

## Why "Subhound"?

**Sub** comes from *subtitles*. A **hound** is a scent dog — the kind that puts its nose to the ground and
follows a trail until it finds what it was sent for.

That is what the program does: you give it a video file, it picks up the trail (the file's name and its
fingerprint) and tracks it through five subtitle sites until it finds the subtitle made for that exact file.
In the logo, the hound has its nose on a subtitle line, and each color in the trail is one of the providers
it searches.

## What it does

- 📁 **Works on a whole folder**: lists every video (subfolders included) and shows which ones still have no subtitle
- 🐕 **Five providers in one search**: OpenSubtitles, SubDL, SubSource, Legendas.net and Gestdown
- 🎯 **Tells you which subtitle fits**: *made for this file*, *same name as the video*, or a similarity percentage
- ⚡ **Results as they arrive**: each provider's subtitles show up as soon as it answers; nothing waits for the slowest one
- 🏷️ **Filter by provider**: one colored tab per provider, with its count — including the ones that found nothing
- ⬇️ **One click to download**: the subtitle is saved next to the video with the right name
- 🎞️ **Embedded subtitles**: shows the subtitles already inside the video, in any language, and extracts the one you pick to a separate file
- ⏱️ **Sync adjustment**: shifts the subtitle earlier or later and converts between 23.976, 24 and 25 fps, with a preview and undo
- 🔤 **Accents done right**: subtitles are saved as UTF-8, and old Windows-1252 ones are converted
- 🧺 **Batch mode**: *Search for all* and *Download best* for every video without a subtitle
- 📦 **Opens archives for you**: season packs in `.zip` or `.rar` are unpacked and the right episode is picked
- 🖼️ **Posters and titles**: identifies the movie or series and shows its cover
- 🌍 **Eight subtitle languages**: English, Portuguese (Brazil and Portugal), Spanish, French, Italian, German and Japanese — or Portuguese and English together
- 🎨 **Dark and light themes** with eight accent colors
- 🔑 **Your accounts, your quotas**: each provider's download limit is always in view, and a provider whose daily limit ran out is skipped
- 💾 **Portable**: one `.exe`, nothing to install; optionally keeps its settings next to the `.exe`
- 🌐 **English and Portuguese**: follows the Windows display language automatically
- 🔔 **New version notice**: on start, checks GitHub for a new version (can be turned off)

## Screenshots

<img src="docs/img/window.png" alt="Subhound window: the video list on the left and, for the selected movie, the subtitles found in each provider" width="900">

On the left, the videos of the folder; on the right, every subtitle found for the selected one, best match
first. The colored tabs filter by provider.

### How well a subtitle matches

Every result carries one of three marks:

| Mark | Meaning |
|---|---|
| 🟢 **Made for this file** | The provider recognizes the exact video file by its fingerprint (hash). Timing is guaranteed to match. OpenSubtitles only. |
| 🔵 **Same name as the video** | The subtitle's release name is identical to the file name. Almost always in sync. |
| 🟡 **Ring with a percentage** | Same movie or episode, another release. The higher the similarity, the better the odds; it may be out of sync. |

The top result is also flagged as **recommended**. Extra tags show the provider, the uploader, downloads,
*trusted uploader*, *hearing impaired*, *machine translated* and *season pack*.

### Series

<img src="docs/img/series.png" alt="An episode of a series with subtitles from several providers; two episodes already downloaded" width="900">

Episodes are recognized from the file name (`S01E02`, `1x02`…). Downloaded videos get a **Downloaded** mark,
and the *No subtitle* / *With subtitle* tabs keep their counts up to date as you go.

### Results as they arrive

<img src="docs/img/progressive.png" alt="A search in progress: three providers already answered, two are still spinning" width="900">

Providers are queried in parallel. The ones that already answered show their count; the ones still working
show a spinner. The window never freezes while a search is running.

### A provider that found nothing

<img src="docs/img/provider-empty.png" alt="The Gestdown tab showing 0 results and the reason: it only has subtitles for series" width="900">

A provider with no results stays in the bar with a **0**. Click it and Subhound says why — for example,
Gestdown only has series, and Legendas.net only has Portuguese.

### Batch search and download

<img src="docs/img/batch.png" alt="Batch search in progress, with a progress bar at the bottom of the list" width="900">

**Search for all** searches every video in the list. **Download best** then downloads the best subtitle for
each video that has none, after asking for confirmation. If a provider's daily quota runs out halfway, the
remaining videos get their best subtitle from the other providers.

### Subtitles already in the video

<img src="docs/img/embedded.png" alt="The Original file tab: the five subtitles embedded in an episode, each with an Extract button" width="900">

Many videos already carry subtitles inside the file itself. The **Original file** tab lists all of them, in
any language, with the format, the track name and its flags (default, forced, hearing impaired). **Extract**
saves the chosen subtitle as `.srt` next to the video, whatever its format inside the file, without using
the internet or any provider's quota.

| Embedded subtitle | What Subhound does |
|---|---|
| **SRT** and MP4 text (*tx3g*) | Extracts it as `.srt` |
| **ASS / SSA** and **WebVTT** | Converts it to `.srt`, which TVs and simple players can read; **keep .ass** (or `.vtt`) saves the original format, with its styles |
| **PGS** (Blu-ray), **VobSub** (DVD) and other image-based ones | They are listed, but they are not text: they cannot be saved as a subtitle file |

- The embedded subtitle **in the search language** goes to the top of the list: it was made for that file, so
  the sync is guaranteed. The ones in other languages stay at the end of the *All* list, and every one of
  them shows up in the *Original file* tab.
- The **file name** follows the *Download* options, just like downloaded subtitles: `Movie.srt` or
  `Movie.pt-BR.srt`, keeping or replacing the subtitle that is already there.
- **MKV, WebM, MP4, M4V and MOV** files are read. For most MKV files the extraction takes a moment; when the
  file has no index of its subtitles, the whole video is read and the button shows the percentage.
- **Download best** does not extract embedded subtitles: that is always your choice, video by video.

### Adjusting the sync

When the subtitle is right but shows up too early or too late, click **Adjust sync**, next to the video's
name (the button appears once there is a subtitle next to the video):

- **Shift**: in seconds, with the **−** and **+** buttons moving half a second at a time. Positive makes the
  subtitle show up later; negative, earlier.
- **Frame rate**: for a subtitle that starts in sync and drifts along the movie — it was made for another
  release of the video. Converts between **23.976**, **24** and **25 fps**.
- Before applying, the window shows when the first line will start. After applying, check it in your player
  and adjust again if needed; **Undo adjustments** puts the file back exactly as it was, while Subhound is
  open.
- Works on `.srt`, `.vtt`, `.ass` and `.ssa`. The file is changed in place and keeps its name.

### Accents and encoding

Many subtitles still circulate in **Windows-1252**, the old Windows encoding, and many TVs and players read
everything as UTF-8 — that is how `Ã©` shows up instead of `é`. With **Save as UTF-8** (on by default, in
*Settings → Download*), every downloaded or extracted subtitle is written as **UTF-8 with a BOM**, which TVs
and players recognize. Japanese subtitles in Shift-JIS are converted too. The download message tells you
when a conversion happened.

### Download limits

<img src="docs/img/limits.png" alt="The download limits panel open: balance, limit and renewal time of each provider" width="900">

The top bar shows one chip per active provider with what it still lets you download today. Click it to open
the panel with each provider's limit, renewal time and notes. The balance is updated after every download,
is remembered between sessions and turns red when it is running out.

| Provider | What you see |
|---|---|
| **OpenSubtitles** | Balance, limit and renewal time. Without a user and password the service only reports the balance in the answer to a download: until the first one, the chip shows **?** |
| **SubDL** | An estimate, marked with **~**, and the renewal time. SubDL only reports the quota when it runs out: then the exact limit and renewal time are shown |
| **SubSource** | The free key limit: 7,200 requests per day, searches and downloads together. The balance is not tracked |
| **Legendas.net** | An estimate, marked with **~**: the site does not report the balance, so Subhound counts the downloads it made that day |
| **Gestdown** | **∞** — it has no daily limit |

### Settings

| Providers | Appearance |
|:---:|:---:|
| <img src="docs/img/settings-providers.png" alt="Provider settings: switch, API key, test connection" width="440"> | <img src="docs/img/settings-appearance.png" alt="Appearance settings: theme, accent color, posters" width="440"> |

### Light theme

<img src="docs/img/light.png" alt="Light theme with the blue accent color" width="900">

> The screenshots are the real interface rendered with sample data (public-domain and Creative Commons
> titles), so no real account or library appears in them.

## Providers

| Provider | What you need | Good to know |
|---|---|---|
| [**OpenSubtitles**](https://www.opensubtitles.com) | An API key ([create one](https://www.opensubtitles.com/en/consumers)); user and password are optional — with them, downloads count against your own account's quota | The largest catalog and the only one that recognizes the exact file. It also identifies the title, which makes the other providers' searches more precise. |
| [**SubDL**](https://subdl.com) | An API key ([your panel](https://subdl.com/panel/api)) | Community uploads. Subtitles come zipped; Subhound extracts the right file. 50 downloads per day on the free key. |
| [**SubSource**](https://subsource.net) | An API key ([how to get one](https://subsource.net/api-docs)) | Movies and series in many languages. 60 requests per minute on the free key. **Experimental**: written from the API documentation and not yet tested with a live key. |
| [**Legendas.net**](https://legendas.net) | The e-mail and password of your account | Brazilian site, Portuguese only. 15 downloads per day on the free account. |
| [**Gestdown**](https://gestdown.info) | Nothing | A mirror of Addic7ed's catalog. Series only, no account required. |
| **Original file** | Nothing | Not a website: the subtitles embedded in the video itself (MKV and MP4). Works offline and has no limit. |

Each provider can be switched off, and has a **Test connection** button that checks the key or the login on
the spot. With no key at all, Subhound still searches OpenSubtitles by name and Gestdown, and extracts
embedded subtitles; downloading from OpenSubtitles requires the key.

### How a search runs

```mermaid
flowchart LR
    V([Video file]) --> N["Name → title, year,<br/>season and episode"]
    V --> H[File fingerprint]
    N --> OS
    H --> OS["OpenSubtitles<br/>identifies the title"]
    OS -- "IMDb / TMDB id" --> P((in parallel))
    P --> SD[SubDL]
    P --> SS[SubSource]
    P --> LN[Legendas.net]
    P --> GD[Gestdown]
    OS --> L["One list, best match first"]
    SD --> L
    SS --> L
    LN --> L
    GD --> L
```

OpenSubtitles goes first because its answer identifies the movie or series; the others then search by that
id instead of guessing from the file name. Each one's results are added to the list the moment it answers.
A provider that fails (bad key, quota, network) is reported on its own tab and does not stop the others.

## Download and run

1. Download [**Subhound.exe**](https://github.com/gSalzmann/subhound/releases/latest/download/Subhound.exe)
   and put it anywhere — the Desktop, a tools folder, a USB drive.
2. Double-click it. There is nothing to install and Python is not needed.

Good to know:

- **Windows SmartScreen**: the executable is not code-signed, so the first run may show *"Windows protected
  your PC"*. Click **More info → Run anyway**. Each release comes with a `Subhound.exe.sha256` to check the
  download against.
- **WebView2**: the window is drawn by Microsoft Edge WebView2, which ships with Windows 11 and arrives with
  Edge on Windows 10. If it is missing, Subhound says so and offers the download page.
- **Startup**: the single file unpacks itself to a temporary folder each time it opens, so it takes a few
  seconds to appear.
- **Shortcut**: `Subhound.exe --atalho` creates a *Subhound* shortcut on the Desktop.

### Portable mode

By default the settings live in `%APPDATA%\Subhound`. If there is a `config.json` in the same folder as
`Subhound.exe` (an empty file is enough), Subhound uses that one instead and keeps its settings, the
providers' balances and its error log in that folder — handy on a USB drive.

## Using it

<img src="docs/img/welcome.png" alt="First run: the welcome screen with the Choose folder button" width="900">

1. Click the folder name at the top (or **Choose folder** on the welcome screen) and choose where your videos are.
2. Open the gear icon → **Providers** and fill in the keys of the providers you use. **Test connection**
   tells you right away whether each one works.
3. Click a video and then **Search subtitles** — or **Search for all** for the whole list.
4. Click **Download** on the subtitle you want, or **Download best** to get the top one for every video
   that has no subtitle.

The subtitle is saved in the same folder as the video, with the same name, so players pick it up on their
own. The language selector at the top changes the search language at any time.

## Settings

Open them with the gear icon. Nothing is applied until you click **Save**.

| Section | Option | Default | What it does |
|---|---|---|---|
| Providers | Switch of each provider | on | Leaves a provider out of the searches |
| | Credentials | empty | API key, or e-mail and password, of each provider |
| | Test connection | — | Checks the key or the login without saving |
| Search | Subtitle language | English | Language searched; also available at the top of the window |
| | Include subfolders | on | Looks for videos inside the folders of the chosen folder |
| | Hide machine translations | off | Hides machine-translated subtitles |
| | Hide subtitles for the hearing impaired (SDH) | off | Hides the ones that describe sounds, like `[music]` |
| Download | File name | `Movie.srt` | `Movie.srt` or `Movie.en.srt` — with the language in the name, Plex, Jellyfin and Kodi identify it |
| | If the video already has a subtitle | keep both | Saves the new one under another name, or replaces the old one |
| | Save as UTF-8 | on | Writes subtitles as UTF-8 with a BOM, converting old ones (Windows-1252, Shift-JIS) |
| Appearance | Theme | dark | Dark or light |
| | Accent color | amber | Amber, coral, red, pink, purple, blue, turquoise or green |
| | Show posters | on | Shows the cover of the movie or series after a search |
| About | Tell me when a new version is out | on | On start, asks GitHub for the latest version and shows a button at the top when there is a newer one |
| | Check now | — | Runs the same check right away |

The interface language is not a setting: it is Portuguese when Windows is in Portuguese and English
otherwise. The default subtitle language follows it (Portuguese (Brazil) or English).

Everything is kept in `%APPDATA%\Subhound\config.json` (plain text; delete it to start over). The download
balance noted for each provider sits next to it, in `cotas.json`, with no credentials inside.

> **Keys and passwords are stored unencrypted** in that file, readable by anyone with access to your
> Windows user. Don't share it.

## Command line

| Argument | Effect |
|---|---|
| `--lang en` / `--lang pt` | Forces the interface language (by default it follows the Windows display language) |
| `--atalho [folder]` | Creates the *Subhound* shortcut on the Desktop (or in the given folder) and exits |
| `--autoteste <file>` | Opens the window, writes what was loaded to `<file>` as JSON and closes — used by the build to check the `.exe` |

## Supported files

- **Videos**: `.mkv` `.mp4` `.avi` `.mov` `.wmv` `.m4v` `.mpg` `.mpeg` `.ts` `.webm` `.flv` `.divx` `.ogm`
- **A video counts as "with subtitle"** when the folder has a `.srt` `.sub` `.ass` `.ssa` or `.vtt` with
  the same name (with or without the language suffix)
- **Embedded subtitles** are read from `.mkv` `.webm` `.mp4` `.m4v` and `.mov`; a video that only has an
  embedded subtitle still counts as "without subtitle", because there is no subtitle file next to it
- **Archives from providers**: `.zip` is handled by Python itself; `.rar` uses the `tar.exe` that comes
  with Windows 10 and 11

## Troubleshooting

| Symptom | What to do |
|---|---|
| *"Windows protected your PC"* on the first run | The `.exe` is not code-signed. Click **More info → Run anyway** |
| A message says WebView2 was not found | Accept the offer to open Microsoft's page, install the *Evergreen* runtime and open Subhound again |
| Nothing happens when opening the program | Read `%APPDATA%\Subhound\erro.log` (or `erro.log` next to the `.exe` in portable mode) — startup errors are written there |
| A provider's tab shows a red **!** | Click it to read the error: wrong key, quota used up or the site is unreachable |
| A "daily download limit reached" message | It is the provider's daily quota for your account; the message says when it renews |
| A provider's chip shows **?** in the top bar | The provider has not reported the balance yet. OpenSubtitles without a user and password only sends it in the answer to a download: it shows up after the first one |
| The SubDL or Legendas.net balance differs from the site's | It is an estimate (**~**): it only counts the downloads Subhound made that day, not the ones made on the site or by another program |
| The *Original file* tab shows **0** | The video has no subtitles inside the file, or its format is not MKV, WebM, MP4 or MOV |
| An embedded subtitle shows up as **Not extractable** | It is made of images (PGS, VobSub), not text. Turning it into `.srt` would take character recognition, which Subhound does not do |
| Extracting an embedded subtitle takes long | The video has no index of its subtitles, so the whole file is read; the button shows the percentage. It takes longer on an external or network drive |
| The subtitle is out of sync | Use **Adjust sync**: a fixed delay is fixed in seconds; if it drifts along the movie, convert the frame rate (23.976 ↔ 25). Or prefer results marked *made for this file* and *same name* |
| Accents show up garbled (`Ã©`, `Ã£`) | Keep *Settings → Download → Save as UTF-8* on and download the subtitle again |
| *Check now* says it could not reach GitHub | No internet, or the network blocks GitHub. The version notice is only informative: nothing else depends on it |

A search that hits a dropped connection is tried up to three times before an error is shown.

## Running from the source

Requirements: **Windows 10 or 11** and **[Python](https://www.python.org/downloads/) 3.10 or newer**.

```bat
git clone https://github.com/gSalzmann/subhound.git
cd subhound
python -m pip install -r requirements.txt
```

Then double-click **`subhound.pyw`**. `criar-atalho.bat` creates the Desktop shortcut for this version.

## Building

```bat
build.bat
```

It installs PyInstaller and produces `dist\Subhound.exe` (one file, with Python and the interface inside)
and `dist\Subhound.exe.sha256`. `build.bat --testar` also opens the result in each language, in portable
mode, and checks that the window loaded.

Every push is built by [GitHub Actions](.github/workflows/build.yml), and each release's `Subhound.exe` is
built there from the tagged source and published with its SHA-256.

### Layout

```
subhound.pyw      opens the window and connects the interface to the core
nucleo.py         the core: providers, folder scanning, matching and settings (standard library only)
embutidas.py      reads and extracts the subtitles embedded in MKV and MP4 (standard library only, no ffmpeg)
ajustes.py        adjusts the sync and the encoding of subtitles (standard library only)
ui/index.html     the whole interface (HTML, CSS and JavaScript in one file)
ui/icone.ico      program icon (source: docs/img/icon.svg)
build.py          builds Subhound.exe with PyInstaller · build.bat calls it
criar-atalho.bat  creates the Desktop shortcut when running from the source
docs/img/         images used in this README
```

The code and its comments are in Portuguese. Every text shown on screen is written in both languages, side
by side: `t("texto em português", "English text")`.

## Privacy

Subhound has no telemetry and no server of its own. It only talks to the providers you leave switched on,
sending what a subtitle search needs: the title taken from the file name, season and episode, the language
and — for OpenSubtitles — the file's fingerprint. Your credentials go only to the provider they belong to.
Embedded subtitles are read straight from the video file, and nothing is sent to anyone.

With the **new version notice** on, Subhound asks the GitHub API for the latest published version when it
starts. The request carries only the program's name and version; nothing about you, your videos or your
accounts. Turn it off in *Settings → About*.

## Disclaimer

Subhound is an independent project, not affiliated with OpenSubtitles, SubDL, SubSource, Legendas.net,
Gestdown or Addic7ed. It uses each site's public API with **your own** account and within the limits of that
account. Subtitles belong to their authors and uploaders.

## Changelog

See [CHANGELOG.md](CHANGELOG.md). What comes next is in [ROADMAP.md](ROADMAP.md).

## License

[MIT](LICENSE) — use, modify and redistribute freely, keeping the copyright notice.
