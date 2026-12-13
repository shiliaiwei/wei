# Wei · Android APK Toolkit

A Python command-line project for authorized Android package research and media recovery. The initial scaffold includes a tool inventory, repository checks and a separate release channel for the SHILIAIWEI Android app.

**Looking for the phone app?** [Download and update SHILIAIWEI · ទាញយក និងធ្វើបច្ចុប្បន្នភាព](docs/download.md)

## Overview

The toolkit is in development. You can run the CLI and tests today. APK editing and extraction are planned features. The [release workflow](docs/releases.md) accepts an already signed SHILIAIWEI build from a private build process.

## Key features

| Planned capability | Intended use |
| --- | --- |
| Decompile / recompile | Inspect and rebuild an Android package you maintain. |
| Smali / Java inspection | Compare generated code with your own project during debugging. |
| APK signing | Sign authorized builds locally using a key you control. |
| Media / resource extraction | Recover permitted icons, images, audio and resource files. |

## Prerequisites

- **Python 3.10+** and **Git** for the scaffold. The CLI and tests use the standard library.
- **Java JDK** for the optional Android tools. Choose a JDK supported by the particular tool versions you install.
- **ADB** from [Android SDK Platform Tools](https://developer.android.com/tools/adb) for optional device testing.
- **GitHub CLI** for maintainers who upload Android release drafts.

## Installation

Clone with [GitHub CLI](https://cli.github.com/manual/gh_repo_clone).

```sh
gh repo clone shiliaiwei/wei
cd wei
python src/main.py --help
```

The SSH alternative is `git clone git@github.com:shiliaiwei/wei.git`. Use `python3` where required. No Python packages or Android binaries are bundled. If you choose to install third-party tools, obtain them from the upstream projects below, check their published hashes where available, and keep local copies in `tools/`.

## CLI usage

```sh
python src/main.py doctor
python src/main.py features
python -B -m unittest discover -s tests -v
python -I scripts/check_repository.py
```

`doctor` checks for Java, the Java compiler, ADB and local JAR filenames without launching them. A missing optional tool is informational. `features` lists the roadmap. The repository check inspects the Git index, so stage new files before running it.

## Repository layout

| Path | Purpose |
| --- | --- |
| `src/main.py` | CLI entry point |
| `tools/` | Local utilities, with only `.gitkeep` tracked |
| `assets/` | Original icons, banners and other UI media |
| `scripts/` | Repository policy and SHILIAIWEI release checks |
| `tests/` | Offline CLI, policy and release tests |
| `.github/` | CI, manual Android releases and Dependabot |
| `docs/` | Download and maintainer guides |

## Security and releases

CI runs on pull requests and pushes to `main`. Dependabot checks GitHub Actions weekly. The Android release job runs separately on manual approval. See [security practices](SECURITY.md) and the [release guide](docs/releases.md). Keep APKs, signing keys, device data and third-party binaries outside Git.

## Third-party tool credits

- [Apktool](https://apktool.org/) by iBotPeaches and contributors
- [JADX](https://github.com/skylot/jadx) by skylot and contributors
- [uber-apk-signer](https://github.com/patrickfav/uber-apk-signer) by Patrick Favre-Bulle and contributors
- [Android SDK tools](https://developer.android.com/tools/apksigner) by the Android project

Each tool has its own license and distribution terms.

## Legal and educational research disclaimer

Use this project only with software and media you own or have permission to analyze, modify or redistribute. Respect privacy, copyright, license terms and applicable law. The authors provide the project for education and authorized development. Inclusion of a tool reference grants no rights to third-party apps or content.

## License

The Wei toolkit source is licensed under the [GNU General Public License v3.0](LICENSE). Review the separate distribution terms of any APK or third-party resource before sharing it.
