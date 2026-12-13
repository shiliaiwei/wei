"""Wei CLI scaffold. Report local prerequisites without running external programs."""
import argparse
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
FEATURES = (
    "Decompile / recompile",
    "Smali / Java inspection",
    "APK signing",
    "Media / resource extraction",
)


def doctor():
    print(f"Python {sys.version.split()[0]}")
    for name in ("java", "javac", "adb"):
        print(f"{name:18} {shutil.which(name) or 'missing from PATH'}")
    for name in ("apktool", "jadx", "uber-apk-signer"):
        jars = (ROOT / "tools").glob(name + "*.jar")
        present = any(p.is_file() and not p.is_symlink() for p in jars)
        print(f"{name:18} {'local JAR found' if present else 'no local JAR'}")
    print("Inventory only. Tool versions and file authenticity were not checked.")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="wei", description="Android APK research toolkit (scaffold)")
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("doctor", help="show local tools without launching them")
    commands.add_parser("features", help="list planned features")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        doctor()
    elif args.command == "features":
        for name in FEATURES:
            print(f"[planned] {name}")
    else:
        parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
