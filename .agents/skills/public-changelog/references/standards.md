# Release standards

## Evidence and scope

Use the product's release configuration and the existing changelog to choose
the channel. Useful read-only checks include the following.

```sh
git status --short --branch
git tag --merged HEAD --sort=-version:refname
git rev-parse --verify "TAG^{commit}"
git merge-base --is-ancestor TAG HEAD
git log --format="%h %s%n%b" TAG..HEAD
git diff --stat TAG...HEAD
git show --stat HASH
gh release view TAG --json tagName,name,isDraft,isPrerelease,publishedAt,assets
```

Replace TAG and HASH with verified revisions. Check the remote target before
using GitHub. Avoid printing credential-bearing remote URLs or secrets in
diffs. Check for shallow history, maintenance branches, separate packages, and
tag-only builds. Treat a GitHub publication timestamp or an authoritative
release ledger as evidence for the public date. A lightweight tag alone
establishes neither publication nor stability.

## Automatic version decision

Apply [Semantic Versioning 2.0.0](https://semver.org/) to the declared public
contract. Evaluate changes since the verified baseline, including migration
requirements and reversions. Choose the highest applicable row.

| Verified effect | Proposed increment | Example from 2.19.1 |
| --- | --- | --- |
| Incompatible public contract or required breaking migration | Major | 3.0.0 |
| Compatible new capability or public deprecation | Minor | 2.20.0 |
| Compatible correction or reliability fix | Patch | 2.19.2 |
| Only internal maintenance with no released effect | No automatic bump | Keep the current version |

For pre-1.0 projects, follow the established stability policy. Respect existing
prerelease numbering and compare prerelease identifiers according to SemVer.
Build metadata does not increase precedence. If the project uses two-part
versions, preserve those identifiers and use a zero patch only for internal
comparison. Keep platform build counters distinct from the public version.
If there is no verified baseline, report the uncertainty instead of guessing.

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/)
as a starting point. Check breaking footers and exclamation marks before
classifying a change as a feature or fix. Inspect the actual impact of
performance work, refactors, reverts, and security changes. A security fix
can be patch, minor, or major depending on its effect on the public contract.

## Editorial review

Follow [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) for curated
changes grouped by version. Use Major changes for breaking behavior, Minor
changes for additions, Patch changes for corrections, and Security for safe
public security summaries. Use Changed, Deprecated, Removed, or Compatibility
when they add useful information. Give each change one home.

Use accurate action verbs and explain the result for users. Include migration
steps only when verified. Distinguish tested upgrades from expected
compatibility. For security issues, describe the impact and protective update
at a high level. Use a public advisory link only after disclosure is authorized.

## Release states

- Use `Released: Pending` and `Status:   Draft` for unpublished work. If no
  version is justified yet, use `Unreleased` with the `DRAFT` heading.
- Use `Released: YYYY-MM-DD` and `Status:   Stable` or `Status:   Prerelease`
  for verified publications. Preserve existing verified historical records.
- Check the exact tag, title, target commit, publication state, artifact names,
  signatures, and digests before preparing a
  [GitHub release](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository).
  Keep source archives distinct from installation packages. Report pending
  tests to the maintainer. Require explicit publication approval.
