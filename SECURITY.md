# Security practices

## Keep signing material private

Sign builds in the private Android workspace. Keep keystores, passwords, service credentials, APKs and generated sources out of Git. The release checker uses a public certificate fingerprint. It needs no Android signing key. Use original or licensed media in `assets/`.

The repository policy checks tracked filenames, file types and selected ignore rules. It cannot detect a password embedded in an otherwise permitted file. Inspect staged changes before committing. If a credential is exposed, revoke or rotate it through its provider.

## Protect publication

- Require the **Repository checks and tests** status on `main`. Review changes to workflows, the release checker and the certificate fingerprint before merging.
- Restrict the [GitHub environment](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) named `android-release` to `main`. Configure required reviewers where available.
- The CI job has read access. Only the release job requests write access to manage drafts and publish. External actions are [pinned to commit SHAs](https://docs.github.com/en/actions/reference/security/secure-use). Review weekly [Dependabot updates](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/auto-update-actions) before merging.
- Treat any unexpected signing certificate, application ID or checksum as a reason to stop the release. Test updates on a real phone before publishing.

These controls protect the repository and release process. They provide no runtime bot detection or server-side rate limiting.

## Report a concern

Use **Security → Report a vulnerability** on GitHub if private reporting is enabled. Otherwise contact the maintainer privately. Include the version and a short description. Keep credentials, APKs and personal data out of public issues.
