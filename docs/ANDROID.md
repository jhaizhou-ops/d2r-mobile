# Playing on an Android phone

The Android version works like the iOS shell: the release page has an **APK that contains no game content**, you make an **import pack** on a computer from your own game files, copy it to the phone, and the App imports it when you open it. No adb, no Android Studio, and no need to build the APK yourself.

中文：[ANDROID.zh-CN.md](ANDROID.zh-CN.md)

## USB installer (experimental)

The repository includes two Python entry points for an authorized USB-connected
Android device. Run them from the folder containing your own base and update
`.nsp` or `.xci` files and `prod.keys`; alternatively supply explicit paths:

```
python3 /path/to/repository/install-android-source.py --keys /path/to/prod.keys --packages /path/to/base.nsp /path/to/update.nsp
python3 /path/to/repository/install-android-release.py --keys /path/to/prod.keys --packages /path/to/base.nsp /path/to/update.nsp
```

On Windows use `py -3` in place of `python3`. The source command requires a
Git working tree and builds its current files into a locally debug-signed APK.
The release command selects the latest stable official release once per run and
checks the release APK and shell zip against GitHub's SHA-256 asset digests.
`--apk` and `--shell` can point to matching files already on disk. A release
installer bundle attached to a release instead uses that release's bundled
source and pins its release ID, tag, source commit and asset digests.

The scripts require Python 3.11 or newer. After confirmation they can download
SHA-256-pinned Android Platform Tools and Gradle, build hactool at a pinned
commit, download a SHA-512-pinned .NET 10 SDK when required, install pinned
Python packages in a run-local virtual environment, and
use an existing Android SDK manager to install missing SDK components. Git,
make and GCC are needed to build hactool. The Vulkan shader tools, a JDK,
Android SDK command-line tools, and, where no matching prebuilt shell tools are
available, clang must currently be installed separately. Releases requiring a
different .NET SDK version also need it installed separately. Set
`ANDROID_HOME` for source builds and put the needed tools on `PATH`; `--adb`,
`--hactool`, `--gradle`, and `--shell` can supply particular tools or files.
The installed tools are checked, but not every externally supplied binary is
version-pinned. This is not a guarantee of byte-identical builds.

The installer checks device authorization, Android version, ABI, reported Vulkan
version and estimated host and device free space. Space estimates are
conservative and cannot account for concurrent writes or every filesystem.
Existing `Download/S2X/D2R Mobile` folders are never overwritten: move or back
up existing content yourself before using this installer. It never uninstalls
the app or clears saves; Android may reject an update if its signing key differs.
The script checks file hashes after transfer, but the phone still requires USB
authorization and the app's all-files-access permission. Open the app and wait
for import before confirming device import-pack cleanup.

Each run uses a new directory under `.d2r-installer-work` in the current folder
(`--workdir` changes its parent). It asks before deleting run files, including
on failure; temporary key copies are removed immediately after extraction.
Locally generated debug signing keys persist under `~/.d2r-mobile/android` so
future builds can update without losing saves. Windows and Linux execution and
an uninterrupted full installer run have not yet been verified. A macOS source
build, import-pack generation, and USB deployment have been tested on a Flip 2;
the transfer required a retry after USB disconnections, and first-launch import
was confirmed on the device.

Unofficial local test bundles can contain a debug-signed APK, its matching
source snapshot, the upstream shell tools and `install-android-bundle.py`.
That entry point uses the included APK rather than selecting an official
release. Its manifest checks bundle files for accidental changes but does not
authenticate the publisher. A test recipient still supplies their own game
packages and keys. These bundles are not official release artifacts and do not
upgrade APKs signed with a different key. The bundle packager requires a Git
checkout and rejects source snapshot files not tracked by that checkout.

Release maintainers: `.github/workflows/android-installer-release.yml` packages
the tagged, tracked source and uploads `D2RMobile-android-installer.zip` when a
stable release is published. The matching APK and shell zip must be attached
first; if they are unavailable when the workflow runs, attach them and rerun
the job. A rerun accepts an identical existing installer but refuses to replace
a different asset.

**Where it stands:**

| Step | Status |
|---|---|
| Making the import pack on a computer | Works on a Mac: about 5 minutes from scratch (on an Apple silicon Mac; translating the shaders is more than half of it), an import pack of about 670 MB. Not yet tried on Windows / Linux; please open an Issue and tell us how it goes |
| Shaders in the import pack | The 6,927 game shader bundles are byte-for-byte identical to the set the port's authors tested on their phones |
| Installing the APK, importing, playing | Works on a vivo X200 Ultra (Android 16): permission, import, character creation, playing, panels, NPC dialogs |
| Frame rate | Measured by the port's authors: median 60 fps in the camp and in fights on a Redmi K50 Ultra (Snapdragon 8+ Gen 1); playable on a OnePlus 13 |

## Phone requirements

- ARM64, Android 12 (API 31) or later, a GPU with Vulkan 1.1
- About 7 GB free: about 5.6 GB of game resources plus about 0.7 GB of imported content (after the import you can delete the import pack on the phone and get 0.7 GB back)

## What you need

- The files of the game you bought: `ExeFS` and `RomFS` of the Switch version 1.0.34.0 or 1.0.35.0; see [GAME_FILES.md](GAME_FILES.md)
- The source of this repository **from the same release as the APK** (the App checks and tells you if they differ)
- Python 3.9 or later with these packages: `python3 -m pip install pillow numpy lz4 capstone` (`unicorn` from DEPENDENCIES.md is only for developers' checks of rewritten code; making the pack doesn't use it)
- The .NET SDK (to build the shader translation tool): <https://dotnet.microsoft.com/download>. **Not needed on Windows or an Apple silicon Mac** if you also download `D2RMobile-shell-build-input.zip` from the **same** release and pass it with `--shell` (see step 1): the tool then uses the prebuilt translator inside it.
- `clang`, to build a small texture library the art scripts need (on Windows: LLVM plus Visual Studio's C++ tools). **Also not needed with `--shell`** on Windows or an Apple silicon Mac: the tool uses the prebuilt library in the zip.
- `spirv-opt`, `spirv-val` and `glslc` from the Vulkan SDK: the [LunarG Vulkan SDK](https://vulkan.lunarg.com/) on Windows / Linux, `brew install spirv-tools shaderc` on macOS. `spirv-opt` must be new enough to support `--trim-capabilities` (the tool checks); the copy that ships with the Android NDK is too old, so do not let it come first on `PATH`. `glslc` from the Android NDK works too
- About 2 GB of disk space: about 0.9 GB of caches and intermediate products (in `DM_ROOT`, default `~/dm-work`) and about 0.7 GB for the import pack

The tool lists anything missing at the start and says where to get it.

## Step 1: make the import pack on a computer

From the repository root:

```
python3 dm/tools/d2rm_android.py <game files directory> <output directory>
```

Without the .NET SDK (Windows or an Apple silicon Mac), add the release's shell zip:

```
python3 dm/tools/d2rm_android.py --shell <path to D2RMobile-shell-build-input.zip> <game files directory> <output directory>
```

The tool only takes the prebuilt shader translator and texture library from that zip's `Tools/` folder, so neither the .NET SDK nor clang is needed; the zip must come from the same release as the source (the tool stops if their product codes differ).

`<game files directory>` is the `Update` directory of the Switch version 3.3.94012 (with `ExeFS` and `RomFS` in it). The tool rewrites the game program for Android, extracts and translates every shader, generates the touch overlay and a few data tables, and writes `<output directory>/android/`:

```
android/out/          the rewritten game program and its tables
android/shaders/      Vulkan shader bundles (6,931)
android/overlay/      touch overlay and UI art
android/overlay_variants/  the overlay used while "item notes and old names" is on (Custom page, after a restart)
android/derived.tsv   a few data tables generated from the game files
android/pack_info.txt which release this import pack is for
```

Steps already done are skipped on the next run. This folder contains game content; keep it to yourself and do not distribute it.

**Optional: a warm-up seed.** The first time the game reaches a place, the phone builds the GPU pipelines that place needs, and the first fight stutters while it does. A seed (`vk-pipeline-list.seed`, a list of the pipelines other phones have already seen) lets the App build them during start-up instead. If you have one, add it when making the pack:

```
python3 dm/tools/d2rm_android.py --warm-seed <seed file> <game files directory> <output directory>
```

Keep the seed file outside the repository. It is only read on the App's first launch, so it helps a fresh install; a phone that has already played keeps the list it records itself, even after a new import.

## Step 2: copy the files to the phone

Connect the phone by USB (choose "File transfer" on the phone) and, in the phone's `Download`, create `S2X/D2R Mobile/` holding two things:

```
Download/S2X/D2R Mobile/android/   the android folder from step 1, copied whole
Download/S2X/D2R Mobile/data/      game resources: the 18 .data archives and .build.config from your game files' RomFS/data
```

The 18 archives are listed in [GAME_FILES.md](GAME_FILES.md) in the section The "game resource folder" that goes on the phone; do not forget `.build.config` as well (a hidden file starting with a dot that computers often do not show; `build.config` without the dot is accepted too). Copy any `.data.holes` files along with them if you have them; they are optional.

## Step 3: install the APK and open it

1. Download `D2RMobile-android.apk` from the [release page](https://github.com/jhaizhou-ops/d2r-mobile/releases), copy it to the phone and tap it in the file manager to install. The phone may first ask you to allow "install unknown apps" or show a security check; confirm as it asks.
2. Open the App. It needs "All files access" to read the game resources in `Download`: tap the screen to open the system setting, turn it on and come back.
3. The App finds the `android` import pack and imports it into its internal storage with a progress screen (a minute or two the first time; stay on that screen), then starts the game.

After the import you can delete the `android` folder on the phone; keep the `data` folder, the game reads its resources from there.

## Moving to a new release

Each new release needs both: **download the new APK**, and **redo step 1 with the source of the same release**, copying the new `android` folder over the old one. The new APK installs over the old one and keeps your saves; when opened, the App finds the new import pack and imports it again. The `data` folder stays as it is.

If the APK and the import pack are from different releases, the App says "This import pack does not match this version of the app"; redo the import pack as it says.

## Saves and uninstalling

Saves live in the App's internal storage. **Uninstalling the App deletes the saves with it.** In these cases you have to uninstall before you can install our APK, so find a way to back up your saves first:

- the phone has an earlier build signed by the port's authors (same package name, different signature)
- you built the APK yourself from source (signed with the key on your computer)

The other way round holds too: as long as you upgrade with our released APK, your saves stay.

### Backing up and moving saves

Both work through the game folder `Download/S2X/D2R Mobile/` and take effect when the App starts, so close it fully first (swipe it away from recent apps):

- **Back up:** put an empty file named `export` in the game folder and open the App. Your saves are copied to `save-export/<date-time>/` there, and the `export` file is deleted. Copy that folder somewhere safe.
- **Restore or move from another phone:** put the saves in a folder named `save-import` in the game folder and open the App. The folder can be one of your `save-export/<date-time>/` folders, renamed, or the saves inside it: one folder per character holding `<name>.d2s` and its companion files. The characters in it are **added**; nothing on the phone is replaced. A character with the same name as one already on the phone is not imported, and the game settings are only imported when the phone has none yet. The shared stash is copied in if the phone has none; if it has one, the two are **merged** in game: the next time you open the stash, the backup's items that the phone's stash does not have are put into your inventory (drag them into the stash; if the inventory fills up, open the stash again later for the rest), and the backup's gold is added to the shared stash. The softcore and hardcore shared stashes are merged separately, each the next time a character of that kind opens the stash. The same backup stash is only merged once, and a backup made on this same phone is not merged back into its stash at all: that would add its gold again and duplicate the items you have taken out of the stash since. Only a stash from another phone is merged. The items stored in the Chronicle live in a file next to the character folders, `<stash name>.swvault`, and it goes along with the shared stash: it is copied in if the phone has none; otherwise it is merged the same way, so the backup's Chronicle items that the phone doesn't have come back to your inventory. If an earlier import lost your Chronicle items, put just that file from your old export (`ModernSharedStashSoftCoreV2.swvault`, or `ModernSharedStashHardCoreV2.swvault` for hardcore) into an empty `save-import` folder and open the App; it is copied in if the phone doesn't have one. Elysium characters stay Elysium: the list of Elysium characters (`sw_elysium.txt`, next to the character folders) is carried over for the characters that are imported, and no other character on the phone changes. Afterwards `save-import` is renamed to `save-import.done-<date-time>` so it is not imported again.

A short message on the screen says what was imported and what was skipped. If no saves are found in `save-import`, nothing changes and the folder is renamed to `save-import.rejected-<date-time>`; a folder with only `Settings/` in it does count (the settings are imported if the phone has none yet). If an import stops halfway, for example because the phone runs out of space, the characters it had already added are removed again, so the saves are exactly as before, and `save-import` keeps its name so the next start tries again. To replace a character you already have with another copy, delete the one on the phone in the game first, then import.

## When something goes wrong

| Message | What to do |
|---|---|
| Needs "All files access" | Tap the screen, turn it on in Settings, come back to the App |
| Game resources were not found | The `data` folder is not at `Download/S2X/D2R Mobile/data`, or has no `.data` archives |
| The .build.config file is missing | Copy `.build.config` from your game files' `RomFS/data` into `data` too |
| Game content has not been imported yet | The `android` folder is not at `Download/S2X/D2R Mobile/android`, or was not copied completely |
| This import pack does not match this version of the app | Redo step 1 with the source of the same release as the APK |
| The import did not finish | Usually not enough free space; free about 1 GB and open the App again |

To report a problem from in game, open the pause menu and tap **Share Diagnostics**: the App writes one text file with the phone model, Android version, App version and the game's log of this run and the previous one, and opens Android's share sheet so you can send it or save it. The file holds no saves, account or location. Look it over before you post it.

To build the APK yourself from source, or for the layout of the Android source, see [dm/android/README.md](../dm/android/README.md).
