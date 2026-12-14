# Android release standard for SHILIAIWEI

Use [release.json](../release.json) for the APK under review. It supplies the version, checksum, compatibility details, changes and known issues for both the GitHub draft and the published notes. Only the stable Android app uses [Releases](https://github.com/shiliaiwei/wei/releases) in this repository.

## Version and naming

| Field | Rule | Example |
| --- | --- | --- |
| Application ID | Keep the same package and signing certificate for updates | `com.shiliaiwei.downloader` |
| Android `versionName` | Use `major.minor` or `major.minor.patch` with no leading zeros | `3.5` |
| Android `versionCode` | Increase the integer for every release | `21` |
| Git tag | Prefix the exact version name with `v` | `v3.5` |
| GitHub release title | Include the app name, version and build number | `SHILIAIWEI 3.5 (21)` |
| APK filename | Keep the name fixed so the [latest download](download.md) keeps working | `SHILIAIWEI.apk` |

Increase both numbers in the private build before signing. See [Android versioning](https://developer.android.com/studio/publish/versioning). After `3.5 (21)`, a bug fix could use `3.5.1 (22)`, a feature release `3.6 (22)`, or a major change `4.0 (22)`. These are alternative next releases. Once a build uses 22, the following build must use at least 23. The checker treats `3.5.0` and `3.5` as equal.

**Keep existing tags intact.** This checkout already has `v3.5`. The local 3.6 candidate uses build 22. Check the tags and release history on GitHub before choosing a new version. The tool rejects an existing remote tag because GitHub [ignores a new target for an existing tag](https://docs.github.com/en/rest/releases/releases#create-a-release). If a stable release has a nonstandard title, check its actual APK version and resolve the discrepancy before continuing.

## Prepare and review offline

From the root of this checkout, run the private verifier with the matching project folder. The example uses the local 3.6 candidate. For a new build, substitute its version in `$Version`.

```powershell
$Version = '3.6'
$Assets = "../SHILIAIWEI-updates/prepared/v$Version"
python -B ../SHILIAIWEI-updates/release.py prepare --app "../SHILIAIWEI-$Version"
python -I scripts/channel.py check $Assets
```

The private verifier checks the APK signature, package, debug flag and matching build reports. It uses the trusted verifier and public certificate from the sibling 3.4 workspace. The public `check` command verifies the names, sizes and hashes of exactly three files.

| Public asset | Contents |
| --- | --- |
| `SHILIAIWEI.apk` | Release-signed APK, up to 200 MiB |
| `SHA256SUMS.txt` | SHA-256 of the APK and its filename |
| `update.json` | Version, package, size, filename, APK digest and signing certificate fingerprint |

Keep APKs, test packages, rebuild archives, signing material and private reports outside Git. Keep the asset folder limited to these three files.

1. Copy the entire prepared `update.json` object into `update` in [release.json](../release.json). Keep the package and certificate pinned. If the signed build has the wrong version, correct the private build and sign again.
2. Read `minSdk` and `targetSdk` from the APK manifest. List the CPU architectures from the APK's `lib/` directories under `abis`.
3. Write one short, user-visible change per entry in `changes`. Describe limitations under `knownIssues`. Use an empty array if there are none. Keep both lists free of private details.
4. Add the verified changes to [CHANGELOG.txt](../CHANGELOG.txt) as a pending draft. Use the exact version from the signed APK. After publication, check the date and status against the public GitHub release before updating the entry.
5. Preview the versioned download links, notes and hashes. Run the tests and review the changes before merging to `main`.

```powershell
python -I scripts/channel.py preview $Assets
python -I .agents/skills/public-changelog/scripts/validate_changelog.py CHANGELOG.txt
python -B -m unittest discover -s tests -v
```

The preview compares the prepared files with the reviewed record. Without a folder, `preview` renders the record alone. CI runs that version and places the notes in the job summary. A preview does not upload files or confirm that the links are live.

## Test before upload

Record the APK hash, Android version, page size and pass or fail for each test privately. For build 22, cover ARM64 devices with both 4 KB and 16 KB pages.

- [ ] Update over the previous version. Check that a favorite, search, quality preference and language survive a restart.
- [ ] Test a clean install. Check the first screen, startup preference, defaults and both interface languages. Verify the active tab has an accessible name and only inactive tabs show text. Refresh, scroll and restart to check for repeated recommendations.
- [ ] Try Android Share, authorized downloads, offline playback, cancellation, lost connectivity and retry.
- [ ] Verify that optional link services stay off by default. Check the permissions, known issues and distribution rights.
- [ ] Confirm the package, SHA-256 and [signing fingerprint](download.md#verify-a-download) against the exact APK tested.

## Draft and publish a new version

1. Confirm that `shiliaiwei/wei` is public, uses `main` and has Actions enabled. Follow the [repository protection checklist](../SECURITY.md). Review the release record on `main` and sign in with `gh auth login --hostname github.com` on a trusted computer.
2. Only after the tests pass, set `$Assets` to the prepared folder for the new, unused version. Run `python -I scripts/channel.py draft $Assets`. This uploads the three assets to a [GitHub draft](https://cli.github.com/manual/gh_release_create) or checks a matching draft. The separate private launcher targets a different repository.
3. Review the draft, title, links, notes and hashes. Copy the one-line approval JSON into **Actions → Verify or publish Android release → Run workflow** on `main`. Leave **Publish** unchecked for verification.
4. Review CI and the workflow log. The runner verifies the draft and downloaded bytes, the [APK signature](https://developer.android.com/tools/apksigner), certificate, package, version, SDK levels, architectures, debug flag and alignment. It rechecks the draft, release history, branch and tag before publishing.
5. After approval, run the workflow again with **Publish** checked. Verify the [latest download](download.md), checksum and update notification on a phone.

If verification fails, leave the draft unpublished and fix the mismatch. For a problem in a published APK, ship a corrected build with a higher version and code. Never replace a published binary in place.
