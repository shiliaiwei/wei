"""Public release checks. No Android signing material is used on GitHub."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.parse import quote

REPOSITORY = "shiliaiwei/wei"
APP = "com.shiliaiwei.downloader"
CERT = "c0b2b5ec46b37bb55077287c80bd292c958ea6493671c3324f1facd377521c2b"
APK = "SHILIAIWEI.apk"
RECORD = Path(__file__).resolve().parents[1] / "release.json"
VERSION = r"(?:0|[1-9][0-9]{0,4})"
VERSION = rf"{VERSION}\.{VERSION}(?:\.{VERSION})?"
REPO = r"[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,37}[a-zA-Z0-9])?/[a-zA-Z0-9][a-zA-Z0-9_.-]{0,99}"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def repository(name):
    require(isinstance(name, str) and re.fullmatch(REPO, name)
            and ".." not in name and not name.lower().endswith((".", ".git")), "Invalid GitHub repository")
    return name


def encode(data):
    return (json.dumps(data, indent=2, sort_keys=True) + "\n").encode("ascii")


def metadata(version, code, digest, size):
    require(type(version) is str and re.fullmatch(VERSION, version), "Expected version like 3.4 or 3.4.1")
    require(type(code) is int and 20 <= code < 2100000000, "Invalid Android version code")
    require(type(size) is int and 0 < size <= 200 * 1024**2, "Invalid APK size")
    require(type(digest) is str and re.fullmatch("[0-9a-f]{64}", digest), "Invalid APK hash")
    return dict(versionName=version, versionCode=code, applicationId=APP, signerSha256=CERT,
                apk=APK, size=size, sha256=digest)


def validate_update(item):
    require(isinstance(item, dict), "Invalid update metadata")
    expected = metadata(item.get("versionName"), item.get("versionCode"), item.get("sha256"), item.get("size"))
    require(expected == item, "Unexpected package, signer, asset or field")
    return expected


def approved(data):
    require(isinstance(data, dict) and set(data) == {"draft", "update"}, "Invalid approval")
    rid = data["draft"]
    require(type(rid) is int and 0 < rid < 2**63, "Invalid draft")
    return rid, validate_update(data["update"])


def release_record(item=None):
    """Use one reviewed record for the preview, draft and published release."""
    require(RECORD.stat().st_size <= 16384, "Oversized release.json")
    record = json.loads(RECORD.read_text(encoding="utf-8"))
    fields = {"update", "minSdk", "targetSdk", "abis", "changes", "knownIssues"}
    require(isinstance(record, dict) and set(record) == fields, "Unexpected release.json fields")
    update = validate_update(record["update"])
    require(item is None or item == update, "APK metadata differs from release.json")
    low, high = record["minSdk"], record["targetSdk"]
    require(type(low) is int and type(high) is int and 1 <= low <= high <= 999, "Invalid SDK range")
    abis = record["abis"]
    require(isinstance(abis, list) and abis and all(isinstance(a, str) and
            re.fullmatch(r"[a-z0-9_-]{1,32}", a) for a in abis) and len(abis) == len(set(abis)),
            "Invalid or duplicate ABI")
    for key in ("changes", "knownIssues"):
        lines = record[key]
        require(isinstance(lines, list) and (key != "changes" or lines) and len(lines) <= 12
                and all(isinstance(line, str) and line.strip() == line and line.isprintable()
                        and 1 <= len(line) <= 360 for line in lines), f"Invalid {key} in release.json")
    return record


def sidecars(item):
    return {"update.json": encode(item), "SHA256SUMS.txt": (item["sha256"] + "  " + APK + "\n").encode("ascii")}


def title(item):
    return f"SHILIAIWEI {item['versionName']} ({item['versionCode']})"


def obtainium(repo):
    owner = repository(repo).split("/")[0]
    spec = dict(id=APP, url="https://github.com/" + repo, author=owner, name="SHILIAIWEI")
    return "https://apps.obtainium.imranr.dev/redirect?r=obtainium://app/" + quote(json.dumps(spec, separators=(",", ":")), safe="")


def notes(repo, record):
    item = record["update"]
    base = f"https://github.com/{repository(repo)}/releases/download/v{item['versionName']}"
    changes = "\n".join("- " + line for line in record["changes"])
    issues = "\n".join("- " + line for line in record["knownIssues"])
    limitations = f"<details>\n<summary>Known issues</summary>\n\n{issues}\n\n</details>\n\n" if issues else ""
    return (
        f"**[Download {APK}]({base}/{APK})** ({item['size'] / 1024**2:.2f} MiB)"
        f" · [Checksum]({base}/SHA256SUMS.txt)\n\n"
        f"{changes}\n\n"
        "Open the APK and tap **Install** or **Update**. Keep the existing app installed.\n\n"
        "បើកឯកសារ APK រួចចុច Install ឬ Update។ កុំលុបកម្មវិធីចាស់។\n\n"
        f"{limitations}<details>\n<summary>APK details and update alerts</summary>\n\n"
        f"[Update metadata]({base}/update.json) · [Get alerts with Obtainium]({obtainium(repo)})\n\n"
        "| Field | Value |\n| --- | --- |\n"
        f"| Version | `{item['versionName']}` (build `{item['versionCode']}`) |\n"
        f"| Package | `{APP}` |\n"
        f"| Android | Minimum API {record['minSdk']}, target API {record['targetSdk']} |\n"
        f"| Architectures | {', '.join(record['abis'])} |\n"
        f"| Size | {item['size']:,} bytes |\n\n"
        f"APK SHA-256\n\n```text\n{item['sha256']}\n```\n\n"
        f"Signing certificate SHA-256\n\n```text\n{CERT}\n```\n\n</details>\n"
    )


def require_newer(item, releases):
    def parts(v):
        return tuple(map(int, v.split("."))) + (0,) * (2 - v.count("."))
    for old in releases:
        if old["draft"] or old["prerelease"]:
            continue
        match = re.fullmatch(rf"SHILIAIWEI ({VERSION}) \(([1-9][0-9]{{0,9}})\)", old["name"] or "")
        require(match and old["tag_name"] == "v" + match[1], "Unexpected previous release format")
        require(item["versionCode"] > int(match[2]) and parts(item["versionName"]) > parts(match[1]),
                "Increase both the Android version code and the public version")


def check_draft(draft, rid, item, body):
    require(draft["id"] == rid and draft["draft"] is True and draft["prerelease"] is False
            and draft["tag_name"] == "v" + item["versionName"] and draft["name"] == title(item),
            "Wrong, already published or pre-release draft")
    require((draft.get("body") or "").replace("\r\n", "\n").rstrip() == body.rstrip(),
            "Draft notes differ from the reviewed release.json")
    expected = {key: (len(data), sha256(data).hexdigest()) for key, data in sidecars(item).items()}
    expected[APK] = item["size"], item["sha256"]
    assets = draft["assets"]
    require(len(assets) == len(expected) and {a["name"] for a in assets} == set(expected),
            "Draft must contain exactly the approved APK and two public metadata files")
    for asset in assets:
        size, digest = expected[asset["name"]]
        require(asset["state"] == "uploaded" and asset["size"] == size and not asset.get("label")
                and asset.get("digest") == "sha256:" + digest, "Draft asset failed integrity check")
    asset_id = next(a["id"] for a in assets if a["name"] == APK)
    require(type(asset_id) is int and asset_id > 0, "Invalid APK asset ID")
    return asset_id


def api(endpoint, method="GET", data=None):
    args = ["gh", "api", "--hostname", "github.com", "--method", method, endpoint]
    if data is not None:
        args += ["--input", "-"]
    result = subprocess.run(args, input=encode(data) if data is not None else None,
                            stdout=subprocess.PIPE, check=True, timeout=90)
    return json.loads(result.stdout)


def releases(repo):
    result = []
    for page in range(1, 102):
        batch = api(f"repos/{repository(repo)}/releases?per_page=100&page={page}")
        require(isinstance(batch, list), "Invalid release listing")
        result.extend(batch)
        if len(batch) < 100:
            return result
    raise ValueError("Too many release pages")


def require_unused_tag(repo, item):
    # GitHub ignores target_commitish if the tag already exists. Prefixes also
    # match here, so v3.5.1 must not be mistaken for v3.5.
    tag = "v" + item["versionName"]
    refs = api(f"repos/{repository(repo)}/git/matching-refs/tags/{tag}")
    require(isinstance(refs, list) and all(r["ref"] != "refs/tags/" + tag for r in refs),
            f"Tag {tag} already exists or could not be checked. Use a fresh version.")


def android_checks(record, signer_output, badging):
    item = record["update"]
    signers = [
        match.group(1).lower()
        for match in re.finditer(
            r"^(?:V[1-4](?:\.\d+)? )?Signer(?::| #\d+| \(minSdkVersion=\d+, maxSdkVersion=\d+\)) certificate SHA-256 digest: ([0-9a-f]{64})\s*$",
            signer_output, re.M)
    ]
    if signers != [CERT]:
        lines = [line.strip() for line in signer_output.splitlines()
                 if "Signer" in line or "signer" in line or "digest" in line]
        preview = "; ".join(lines)[:1000] if lines else "; ".join(
            line.strip() for line in signer_output.splitlines() if line.strip())[:1000]
        raise ValueError(f"Unexpected APK signing certificate (matched {len(signers)}: {preview or 'empty'})")
    manifest = re.search(r"^package: name='([^']*)' versionCode='(\d+)' versionName='([^']*)'", badging, re.M)
    require(manifest and manifest.groups() == (APP, str(item["versionCode"]), item["versionName"]),
            "APK package or version mismatch")
    require("application-debuggable" not in badging, "Debug build rejected")
    for key, field in (("minSdk", "sdkVersion"), ("targetSdk", "targetSdkVersion")):
        require(re.findall(rf"^{field}:'(\d+)'[ \t]*$", badging, re.M) == [str(record[key])],
                f"APK {key} differs from release.json")
    native = re.findall(r"^native-code:(.*)$", badging, re.M)
    require(len(native) == 1 and sorted(re.findall(r"'([^']+)'", native[0])) == sorted(record["abis"]),
            "APK architectures differ from release.json")


def verify_download(repo, asset_id, record):
    item = record["update"]
    sdk = Path(os.environ["ANDROID_HOME"]) / "build-tools"
    tools = [p for p in sdk.iterdir() if re.fullmatch(r"\d+\.\d+\.\d+", p.name)
             and all((p / tool).is_file() for tool in ("apksigner", "aapt", "zipalign"))]
    require(tools, "Android SDK Build Tools missing")
    root = max(tools, key=lambda p: tuple(map(int, p.name.split("."))))
    with tempfile.TemporaryDirectory() as folder:
        apk = Path(folder) / APK
        with apk.open("xb") as dest:
            subprocess.run(["gh", "api", "--hostname", "github.com", "-H", "Accept: application/octet-stream",
                            f"repos/{repo}/releases/assets/{asset_id}"], stdout=dest, timeout=180, check=True)
        require(apk.stat().st_size == item["size"] and digest_file(apk) == item["sha256"],
                "Downloaded APK differs from approval")
        def run(tool, *args):
            return subprocess.check_output([root / tool, *args, apk], timeout=90, encoding="utf-8",
                                           errors="replace", env={"PATH": os.environ["PATH"], "LANG": "C.UTF-8"})
        android_checks(record, run("apksigner", "verify", "--verbose", "--print-certs"), run("aapt", "dump", "badging"))
        run("zipalign", "-c", "-P", "16", "4")


def verify_release(repo, commit, data, *, publish=False):
    require(repo == REPOSITORY, "Unexpected repository")
    require(re.fullmatch(r"[0-9a-f]{40}(?:[0-9a-f]{24})?", commit), "Invalid commit")
    prefix = "repos/" + repository(repo)
    rid, item = approved(data)
    record = release_record(item)
    body = notes(repo, record)
    path = f"{prefix}/releases/{rid}"
    asset_id = check_draft(api(path), rid, item, body)
    require_newer(item, releases(repo))
    verify_download(repo, asset_id, record)
    require_newer(item, releases(repo))
    require(check_draft(api(path), rid, item, body) == asset_id, "Draft changed during verification")
    require(api(prefix + "/git/ref/heads/main")["object"]["sha"] == commit,
            "A newer commit exists. Run the workflow on current main.")
    require_unused_tag(repo, item)
    if not publish:
        print(f"Verified {title(item)}. Draft remains unpublished.")
        return
    result = api(path, "PATCH", dict(draft=False, prerelease=False, make_latest="true",
                                     target_commitish=commit, body=body))
    require(result["id"] == rid and result["draft"] is False, "Verify publication in GitHub")
    print(f"Published https://github.com/{repo}/releases/tag/v{item['versionName']}")


def digest_file(path):
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def check_folder(folder):
    """Match the local preparation format. Cryptographic APK checks run separately."""
    folder = folder.resolve(strict=True)
    names = {APK, "update.json", "SHA256SUMS.txt"}
    require({file.name for file in folder.iterdir()} == names, "Expected exactly three release assets")
    for name in names:
        path = folder / name
        require(path.is_file() and path.resolve() == path, "Unexpected file type or link")
        limit = 200 * 1024**2 if name == APK else 4096
        require(0 < path.stat().st_size <= limit, "Unexpected asset size")
    data = json.loads((folder / "update.json").read_bytes())
    item = validate_update(data)
    for name, expected in sidecars(item).items():
        require((folder / name).read_bytes() == expected, f"Invalid {name}")
    apk = folder / APK
    require(apk.stat().st_size == item["size"] and digest_file(apk) == item["sha256"],
            "APK does not match update.json")
    return item


def stage_draft(folder):
    """Upload exactly three files to a draft, or resume a matching draft."""
    folder = folder.resolve(strict=True)
    item = check_folder(folder)
    repo = REPOSITORY
    body = notes(repo, release_record(item))
    info = api("repos/" + repo)
    require(info["full_name"] == repo and info["visibility"] == "public" and not info["fork"]
            and not info["archived"] and info["default_branch"] == "main" and info["permissions"]["push"],
            "Expected write access to the public shiliaiwei/wei repository on main")
    history = releases(repo)
    require_newer(item, history)
    require_unused_tag(repo, item)
    tag = "v" + item["versionName"]
    matches = [r for r in history if r["tag_name"] == tag]
    if not matches:
        paths = [str(folder / name) for name in (APK, *sidecars(item))]
        subprocess.run(["gh", "release", "create", tag, "--repo", "github.com/" + repo, "--draft",
                        "--target", "main", "--title", title(item), "--notes", body, *paths],
                       check=True, timeout=300)
        matches = [r for r in releases(repo) if r["tag_name"] == tag]
    require(len(matches) == 1, "Expected one draft for this tag")
    record = {"draft": matches[0]["id"], "update": item}
    rid, _ = approved(record)
    check_draft(api(f"repos/{repo}/releases/{rid}"), rid, item, body)
    print("Draft ready. Review it and copy this line into the release workflow approval field.")
    print(json.dumps(record, separators=(",", ":")))


def run_workflow():
    env = os.environ
    require(env.get("GITHUB_ACTIONS") == "true" and env.get("GITHUB_EVENT_NAME") == "workflow_dispatch"
            and env.get("GITHUB_REPOSITORY") == REPOSITORY and env.get("GITHUB_REF") == "refs/heads/main",
            "Expected a manual release on shiliaiwei/wei main")
    require(env.get("PUBLISH") in {"true", "false"}, "Invalid publish choice")
    record = env.get("APPROVAL", "")
    require(0 < len(record) <= 2048, "Invalid approval length")
    verify_release(REPOSITORY, env["GITHUB_SHA"], json.loads(record), publish=env["PUBLISH"] == "true")


def main():
    parser = argparse.ArgumentParser(description="SHILIAIWEI Android release channel")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="check prepared assets offline").add_argument("folder", type=Path)
    preview = commands.add_parser("preview", help="render release notes offline, optionally checking the APK")
    preview.add_argument("folder", type=Path, nargs="?", help="prepared three-file release folder")
    commands.add_parser("draft", help="upload a GitHub release draft").add_argument("folder", type=Path)
    commands.add_parser("workflow", help="verify a draft in GitHub Actions")
    args = parser.parse_args()
    try:
        if args.command == "preview":
            record = release_record(check_folder(args.folder) if args.folder else None)
            sys.stdout.reconfigure(encoding="utf-8")
            print(f"# {title(record['update'])}\n\n{notes(REPOSITORY, record)}", end="")
        elif args.command == "check":
            item = check_folder(args.folder)
            print(f"{title(item)} SHA-256 {item['sha256']}")
        elif args.command == "draft":
            stage_draft(args.folder)
        else:
            run_workflow()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"Release stopped. {exc}\n")


if __name__ == "__main__":
    main()
