#!/usr/bin/env python3
"""Check plain-text layout. Verify release facts and Git references separately."""
import argparse
from datetime import date
from pathlib import Path
import re
import sys
import unicodedata

BAR = "=" * 80
RULE = "-" * 80
END = "  END OF CHANGELOG"
VERSION = r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){1,2}(?:-[\w.-]+)?(?:\+[\w.-]+)?"
HEADER = re.compile(
    rf"  (Unreleased|v?{VERSION}) {{2,}}((?:MAJOR|MINOR|PATCH) RELEASE|PRERELEASE|DRAFT)",
    re.ASCII,
)
SECTION = re.compile(
    r"  (Major changes|Minor changes|Patch changes|Added|Changed|Deprecated|"
    r"Removed|Fixed|Security|Compatibility|Known issues|Migration)"
)
ENTRY = re.compile(r"    (?:([0-9a-f]{7,64})  )?(\S.*)")
MARKUP = re.compile(r"^\s*(?:#{1,6} |[-+*] |>)|[*]{2}|<[/!]?[A-Za-z][^>]*>|\[[^]]+\]\(|\x60")


def columns(text):
    return sum(0 if unicodedata.combining(c) else
               2 if unicodedata.east_asian_width(c) in ("W", "F") else 1 for c in text)


def validate(text):
    errors = []

    def error(index, message):
        errors.append(f"line {index + 1}: {message}")

    lines = text.replace("\r\n", "\n").split("\n")
    if lines[-1] == "":
        lines.pop()
    for i, line in enumerate(lines):
        if columns(line) > 80:
            error(i, "exceeds 80 columns")
        if line != line.rstrip():
            error(i, "trailing whitespace")
        if any(unicodedata.category(c) in ("Cc", "Cf", "Zl", "Zp") for c in line):
            error(i, "remove tabs, control characters, or hidden formatting")
        if MARKUP.search(line):
            error(i, "use plain text")
    if len(lines) < 4 or lines[0] != "CHANGELOG" or not lines[1].strip() or lines[2] != "":
        error(0, "expected CHANGELOG, one subtitle, and a blank line")
    bars = [i for i, line in enumerate(lines) if line == BAR]
    if len(bars) < 3 or bars[0] != 3 or lines[-5:] != [BAR, "", END, "", BAR]:
        error(max(len(lines) - 1, 0), "check the 80-column separators and END OF CHANGELOG")
        return errors
    versions = set()
    previous = None
    for start, stop in zip(bars, bars[1:-1]):
        h = start + 2
        if stop - start < 10 or lines[start + 1] or lines[stop - 1]:
            error(start, "release blocks need content and blank margins")
            continue
        match = HEADER.fullmatch(lines[h])
        if not match or columns(lines[h]) != 80:
            error(h, "align the version and release classification at column 80")
            continue
        version, classification = match.groups()
        key = version.lstrip("v")
        if key in versions:
            error(h, "duplicate version")
        versions.add(key)
        when = re.fullmatch(r"  Released: (Pending|[0-9]{4}-[0-9]{2}-[0-9]{2})", lines[h + 1])
        status = re.fullmatch(r"  Status:   (Draft|Stable|Prerelease)", lines[h + 2])
        if not when or not status:
            error(h + 1, "invalid Released or Status field")
        elif status[1] == "Draft":
            if start != bars[0] or when[1] != "Pending":
                error(h, "only the first release can be a pending draft")
        else:
            if version == "Unreleased" or classification == "DRAFT":
                error(h, "published entries require a version and release type")
            try:
                day = date.fromisoformat(when[1])
                if previous and day > previous:
                    error(h + 1, "place newer releases first")
                previous = day
            except ValueError:
                error(h + 1, "invalid publication date")
        if lines[h + 3:h + 6] != ["", RULE, ""]:
            error(h + 3, "expected a blank line, 80 hyphens, and a blank line")

        headings = [i for i in range(h + 6, stop) if SECTION.fullmatch(lines[i])]
        if not headings or headings[0] != h + 6:
            error(h + 6, "missing or unrecognized category")
            continue
        sections, changes = set(), set()
        for i, end in zip(headings, headings[1:] + [stop]):
            heading = lines[i].strip()
            if heading in sections:
                error(i, "duplicate category")
            sections.add(heading)
            if lines[i - 1] or lines[i + 1]:
                error(i, "leave a blank line around the heading")
            j = i + 1
            count = 0
            while j < end:
                if not lines[j]:
                    j += 1
                    continue
                begin = j
                while j < end and lines[j]:
                    j += 1
                block = lines[begin:j]
                entry = ENTRY.fullmatch(block[0])
                if not entry:
                    error(begin, "indent entries four spaces")
                    continue
                if heading in {"Compatibility", "Migration"} and not entry[1]:
                    indent = 4
                    description = block
                else:
                    indent = entry.start(2) if entry[1] else 6
                    description = block[1:]
                    if not description or re.match(r"    [0-9a-f]{7,64} ", block[0]) and not entry[1]:
                        error(begin, "check the title, hash spacing, and description")
                for line_no, line in enumerate(description, j - len(description)):
                    if len(line) - len(line.lstrip()) != indent:
                        error(line_no, f"expected {indent} spaces")
                normalized = " ".join(" ".join(description).casefold().split())
                if normalized in changes:
                    error(begin, "duplicate change")
                changes.add(normalized)
                count += 1
            if not count:
                error(i, "empty category")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", nargs="?", type=Path, default=Path("CHANGELOG.txt"))
    path = parser.parse_args().path
    try:
        errors = validate(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeError) as exc:
        print(f"{path}: {exc}", file=sys.stderr)
        return 1
    if errors:
        for issue in errors:
            print(f"{path}: {issue}", file=sys.stderr)
        return 1
    print(f"{path}: layout passed. Review history and compatibility separately.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
