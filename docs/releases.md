# Publish a SHILIAIWEI update

This repository hosts the Wei toolkit and a single stable Android release channel for `com.shiliaiwei.downloader`. Keep stable tags in the form `v3.5` and titles in the form `SHILIAIWEI 3.5 (21)`. The release checker rejects unrecognized stable release formats. Use a separate repository for other products' releases.

## One-time setup

1. Confirm `shiliaiwei/wei` is public, uses `main` and has GitHub Actions enabled. Merge the reviewed workflows and follow [the repository protection checklist](../SECURITY.md).
2. Sign in on a trusted machine with `gh auth login --hostname github.com` and check `gh auth status`. Keep credentials out of the repository.
3. Review your distribution rights and the expected certificate fingerprint in [the download guide](download.md). No signing keys are needed on the runner.

## Prepare locally

Build and sign the app in its private workspace. Increase both the Android version code and public version. With the existing sibling workspaces, run the following from the root of Wei for version 3.5.

```powershell
python -B ../SHILIAIWEI-updates/release.py prepare --app ../SHILIAIWEI-3.5
python -I scripts/channel.py check ../SHILIAIWEI-updates/prepared/v3.5
```

The private preparation step checks the APK signature and local test reports. The public `check` command checks file sizes, names and digests. It expects exactly `SHILIAIWEI.apk`, `update.json` and `SHA256SUMS.txt`. Anyone with the public repository alone can run the toolkit tests without the private build.

Before uploading, install the previous stable version on a test phone, record a setting, then open the new APK and choose **Update**. Confirm the app launches, the setting survives and the displayed version is correct. Check the download and update notification flow again after publication.

## Stage a draft

After the phone test and distribution review, run this command only when ready to upload the three public assets.

```powershell
python -I scripts/channel.py draft ../SHILIAIWEI-updates/prepared/v3.5
```

This command creates a [GitHub draft](https://cli.github.com/manual/gh_release_create) or verifies an existing matching draft. It prints a one-line approval record. Check the version and SHA-256 against the local output. Use the Wei command for this repository. The older private launcher targets a separate release repository.

## Verify and publish

1. Open **Actions → Verify or publish Android release → Run workflow** on `main`. Paste the approval record. Leave **Publish** unchecked for a verification run.
2. Review CI and the release checks. The runner compares the approved assets, verifies the downloaded APK using [apksigner](https://developer.android.com/tools/apksigner), checks the signer, package, version, debug flag and alignment, and confirms the draft and `main` are still current.
3. When approved, run the same workflow again with **Publish** checked. It repeats verification and promotes the draft to the latest stable release. Check [Releases](https://github.com/shiliaiwei/wei/releases) and test the [download links](download.md).
4. For a failed check, review the workflow log and correct the draft or build before retrying. For an already published version, issue a higher version with the same signing identity.
