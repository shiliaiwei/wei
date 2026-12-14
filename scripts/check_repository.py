"""Check Git's index for files that should stay out of the public repository."""
from pathlib import Path, PurePosixPath
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PRIVATE_DIRS = {"private", "signing", "keystores", "prepared", "work", "out", "extracted", ".venv"}
EXCLUDED_NAMES = {
    "local.properties", "key.properties", "keystore.properties", "signing.properties",
    "google-services.json", "id_rsa", "id_ed25519", ".env",
}
EXCLUDED_SUFFIXES = (
    ".apk", ".aab", ".apks", ".ap_", ".xapk", ".dex", ".smali", ".idsig",
    ".jks", ".keystore", ".p12", ".pfx", ".pem", ".key", ".pk8", ".der", ".kdbx",
    ".jar", ".zip", ".exe", ".dll", ".so", ".aar", ".pyc",
)
REQUIRED = {
    "LICENSE", "src/main.py", ".gitignore", "tools/.gitkeep", "assets/.gitkeep",
    "docs/releases.md", "docs/download.md", "scripts/channel.py", "release.json",
    ".github/dependabot.yml", ".github/workflows/ci.yml", ".github/workflows/release.yml",
}
IGNORE_PROBES = [
    "tools/example.jar", "tools/untracked", "local.properties", "signing/example",
    "app/upload.jks", "out/app.apk", "release.apk", "key.properties", ".env.local",
]


def allowed(path, mode):
    name = PurePosixPath(path.casefold())
    if mode not in {"100644", "100755"} or set(name.parts[:-1]) & PRIVATE_DIRS:
        return False
    if name.parts[0] == "tools":
        return path == "tools/.gitkeep"
    if name.name in EXCLUDED_NAMES or (name.name.startswith(".env.") and name.name != ".env.example"):
        return False
    return path == "gradle/wrapper/gradle-wrapper.jar" or not name.name.endswith(EXCLUDED_SUFFIXES)


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT).decode("utf-8")


def main():
    paths = set()
    issues = []
    for record in git("ls-files", "--stage", "-z").split("\0"):
        if not record:
            continue
        meta, path = record.split("\t", 1)
        mode, _, stage = meta.split()
        if stage != "0" or not allowed(path, mode):
            issues.append(f"Disallowed index entry {path!r}")
        paths.add(path)
    for path in sorted(REQUIRED - paths):
        issues.append(f"Missing {path}")
    for path in IGNORE_PROBES:
        result = subprocess.run(["git", "check-ignore", "--no-index", "-q", "--", path], cwd=ROOT)
        if result.returncode != 0:
            issues.append(f"Expected Git to ignore {path}")
    if issues:
        print("\n".join(issues), file=sys.stderr)
        return 1
    print(f"Repository policy passed for {len(paths)} tracked files.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
