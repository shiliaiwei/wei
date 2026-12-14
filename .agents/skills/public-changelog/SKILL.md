---
name: public-changelog
description: Generate, update, reformat, and validate public plain-text CHANGELOG.txt files and concise release notes from verified Git history. Use for release preparation, semantic version decisions, changelog cleanup, security announcements, release audits, and GitHub release drafts.
---

# Public changelog

Write for people deciding whether to install an update. Keep each entry specific,
brief, and understandable without internal project context.

## Establish the evidence

1. Locate the repository root, release branch, existing changelog, version files,
   release workflow, tags, and available GitHub release records. Inspect the
   working tree separately from committed history. Preserve unrelated edits.
2. Identify the last published release for the same product and channel. Check
   that its tag resolves to the intended commit and belongs to the range under
   review. Review commit bodies, merged changes, diffs, and relevant tests.
   If history is incomplete, state the gap and use a draft.
3. Confirm each change against its implementation or trusted release evidence.
   Collapse duplicate merges, backports, and reverted work. Omit internal chores
   unless they have a verified public effect. Never turn sample text, branch
   names, commit timestamps, or an unpublished build into a release record.
4. Check any displayed hash resolves uniquely in the relevant history and
   supports that entry. If a change has no suitable public commit, omit the
   hash. Keep private URLs, credentials, personal data, internal identifiers,
   and exploit instructions out of public text.

## Decide the version

Read [release standards](references/standards.md) for the decision table, status
rules, security wording, and GitHub checks. Select the highest justified impact.
Respect the project's actual tag and artifact spelling. Explain mismatches before
proposing a version change. Never silently renumber a signed or published build.

## Produce the requested output

- For generation or updates, edit the project's configured plain-text changelog,
  usually `CHANGELOG.txt` in the repository root. Keep verified older entries.
- For formatting, preserve the facts, status, dates, and meaning. For an audit,
  report unsupported claims and correct only discrepancies supported by evidence.
- For announcements and release drafts, lead with the most useful change. Include
  the proposed version, exact title, short highlights, and relevant upgrade or
  compatibility notes. Describe any uncertainty separately from public copy.
- Installation alone leaves existing release records and changelogs intact.

Use [the example](assets/CHANGELOG.txt) for layout only. Every release, date,
hash, and product change in that file is fictional. Start with `CHANGELOG`,
then the one-line subtitle and a blank line. Use 80 equals signs between
releases and 80 hyphens after each header. Indent the version by two spaces,
align the release classification to the right edge, and align the date and
status values. Put a pending draft first, then published releases by date,
newest first. End with `  END OF CHANGELOG` between equals rules.

Indent headings by two spaces. Indent entry titles by four. When available,
prefix a title with a unique short hash and two spaces. Align descriptions
under the title after the hash, or use six spaces for entries without hashes.
Compatibility may use a paragraph indented four spaces. Wrap at 80 columns.
Use UTF-8 text, spaces, and no Markdown, HTML, terminal colors, or trailing
whitespace. Skip empty sections. Use a single entry for each distinct outcome.

## Validate and hand off

Run `python <skill-directory>/scripts/validate_changelog.py CHANGELOG.txt`,
substituting the actual paths. Review every error, correct the file, rerun, and
inspect the final diff. The script checks layout and basic consistency. Verify
repository facts, version semantics, compatibility, and disclosure safety
independently. Report evidence gaps and distinguish prepared, drafted, and
published work.

Keep preparation local unless the user authorizes a remote action. Creating
a GitHub draft, pushing commits, publishing, and making a release latest are
distinct actions. Never publish automatically. Confirm the intended repository,
version, audience, and assets against the user's approval before publication.
If a remote result is uncertain, inspect it before retrying.
