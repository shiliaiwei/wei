from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import channel as c

APK_BYTES = b"example"
ITEM = c.metadata("3.5", 21, sha256(APK_BYTES).hexdigest(), len(APK_BYTES))
APPROVAL = {"draft": 47, "update": ITEM}
COMMIT = "a" * 40
OLD = dict(id=46, draft=False, prerelease=False, tag_name="v3.4", name="SHILIAIWEI 3.4 (20)")
ASSETS = {c.APK: APK_BYTES, **c.sidecars(ITEM)}
RECORD = dict(update=ITEM, minSdk=24, targetSdk=36, abis=["arm64-v8a", "x86_64"],
              changes=["Improved startup."], knownIssues=["Some videos may fail."])
BODY = c.notes(c.REPOSITORY, RECORD)
INFO = dict(full_name=c.REPOSITORY, visibility="public", fork=False, archived=False,
            default_branch="main", permissions=dict(push=True))


def draft():
    assets = [dict(name=k, state="uploaded", size=len(v), digest="sha256:" + sha256(v).hexdigest(), id=i)
              for i, (k, v) in enumerate(ASSETS.items(), 1)]
    return dict(id=47, tag_name="v3.5", name=c.title(ITEM), draft=True, prerelease=False, assets=assets, body=BODY)


def populate(folder):
    for name, data in ASSETS.items():
        (folder / name).write_bytes(data)


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "release.json"
        path.write_bytes(c.encode(RECORD))
        override = patch.object(c, "RECORD", path)
        override.start()
        self.addCleanup(override.stop)

    def test_preview_matches_versioned_assets_and_notes(self):
        self.assertEqual(c.release_record(ITEM), RECORD)
        for name in ASSETS:
            self.assertIn(f"/releases/download/v3.5/{name}", BODY)
        for value in (c.CERT, ITEM["sha256"], c.APP, "API 24", "API 36", "arm64-v8a",
                      RECORD["changes"][0], RECORD["knownIssues"][0], "បើកឯកសារ"):
            self.assertIn(value, BODY)
        self.assertNotIn("Known issues", c.notes(c.REPOSITORY, {**RECORD, "knownIssues": []}))

    def test_bad_release_record_stops_preview(self):
        for key, value in (("changes", []), ("changes", ["text\n## Link"]), ("knownIssues", "none"),
                           ("minSdk", True), ("targetSdk", 20), ("abis", ["x86", "x86"]),
                           ("abis", [None]), ("update", []), ("unexpected", True)):
            c.RECORD.write_bytes(c.encode({**RECORD, key: value}))
            with self.subTest(key=key), self.assertRaises(ValueError):
                c.release_record()

    def test_different_build_cannot_stage_or_publish(self):
        c.RECORD.write_bytes(c.encode({**RECORD, "update": {**ITEM, "versionCode": 22}}))
        with TemporaryDirectory() as tmp, patch.object(c, "api") as request:
            populate(Path(tmp))
            with self.assertRaisesRegex(ValueError, "metadata differs"):
                c.stage_draft(Path(tmp))
            with self.assertRaisesRegex(ValueError, "metadata differs"):
                c.verify_release(c.REPOSITORY, COMMIT, APPROVAL, publish=True)
            request.assert_not_called()

    def test_only_expected_metadata(self):
        self.assertEqual(c.approved(APPROVAL), (47, ITEM))
        for key, value in [("versionCode", True), ("versionCode", 0), ("versionName", "../3"),
                           ("apk", "../app.apk"), ("applicationId", "other.app"), ("signerSha256", "0"*64),
                           ("sha256", "bad"), ("size", 2**40), ("download", "https://example.org")]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                c.approved({"draft": 47, "update": {**ITEM, key: value}})
        for rid in (True, -1, "47", "1/../2"):
            with self.assertRaises(ValueError):
                c.approved({**APPROVAL, "draft": rid})

    def test_local_checksum_and_sidecars(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            populate(folder)
            self.assertEqual(c.check_folder(folder), ITEM)
            for name in ASSETS:
                (folder / name).write_bytes(b"changed")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    c.check_folder(folder)
                populate(folder)
            (folder / "signing.jks").touch()
            with self.assertRaisesRegex(ValueError, "exactly"):
                c.check_folder(folder)

    def test_reject_downgrade_and_duplicate(self):
        c.require_newer(ITEM, [OLD])
        current = {**draft(), "draft": False}
        for version in ("3.5.1", "3.6", "3.10", "4.0"):
            c.require_newer({**ITEM, "versionName": version, "versionCode": 22}, [current])
        with self.assertRaises(ValueError):
            c.require_newer({**ITEM, "versionName": "3.5.0", "versionCode": 22}, [current])
        for tag, name in [("v3.4", "SHILIAIWEI 3.4 (21)"), ("v3.6", "SHILIAIWEI 3.6 (19)"),
                          ("v3.4", "Unexpected")]:
            with self.assertRaises(ValueError):
                c.require_newer(ITEM, [{**OLD, "name": name, "tag_name": tag}])
        with self.assertRaises(ValueError):
            c.require_newer(ITEM, [{**draft(), "draft": False}])

    def test_reject_modified_draft(self):
        self.assertEqual(c.check_draft(draft(), 47, ITEM, BODY), 1)
        for change in (dict(draft=False), dict(tag_name="v3.4"), dict(prerelease=True), dict(body="changed"),
                       dict(assets=draft()["assets"][:-1]), dict(assets=draft()["assets"] * 2)):
            with self.assertRaises(ValueError):
                c.check_draft({**draft(), **change}, 47, ITEM, BODY)
        for name, value in (("digest", "sha256:" + "0"*64), ("state", "new"), ("label", "misleading")):
            item = draft()
            item["assets"][0][name] = value
            with self.assertRaises(ValueError):
                c.check_draft(item, 47, ITEM, BODY)

    def test_signer_package_and_debug_checks(self):
        signer = "Signer #1 certificate SHA-256 digest: " + c.CERT + "\n"
        v2_signer = "V2 Signer: certificate SHA-256 digest: " + c.CERT + "\n"
        ranged = "Signer (minSdkVersion=24, maxSdkVersion=2147483647) certificate SHA-256 digest: " + c.CERT + "\n"
        package = f"package: name='{c.APP}' versionCode='21' versionName='3.5'\n"
        package += "sdkVersion:'24'\ntargetSdkVersion:'36'\nnative-code: 'x86_64' 'arm64-v8a'\n"
        c.android_checks(RECORD, signer, package)
        c.android_checks(RECORD, v2_signer, package)
        c.android_checks(RECORD, ranged, package)
        for sig, info in (("", package), (signer * 2, package), (v2_signer * 2, package),
                          (signer.replace(c.CERT, "0"*64), package),
                          (signer, package.replace(c.APP, "other.app")), (signer, package.replace("21", "20")),
                          (signer, package.replace("24", "25")), (signer, package.replace("36", "35")),
                          (signer, package.replace("x86_64", "x86")), (signer, package + "application-debuggable")):
            with self.assertRaises(ValueError):
                c.android_checks(RECORD, sig, info)

    def test_download_changed_before_sdk_checks(self):
        with TemporaryDirectory() as tmp, patch.dict(c.os.environ, ANDROID_HOME=tmp):
            sdk = Path(tmp) / "build-tools" / "36.0.0"
            sdk.mkdir(parents=True)
            for name in ("apksigner", "zipalign", "aapt"):
                (sdk / name).touch()
            def download(args, **kwargs):
                kwargs["stdout"].write(b"changed")
            with patch.object(c.subprocess, "run", side_effect=download), self.assertRaisesRegex(ValueError, "differs"):
                c.verify_download(c.REPOSITORY, 1, RECORD)

    def test_draft_upload_is_limited_to_public_assets(self):
        out = StringIO()
        with TemporaryDirectory() as tmp, patch.object(c, "api", side_effect=[INFO, [{"ref": "refs/tags/v3.5.1"}], draft()]), \
                patch.object(c, "releases", side_effect=[[OLD], [OLD, draft()]]), \
                patch.object(c.subprocess, "run") as upload, redirect_stdout(out):
            populate(Path(tmp))
            c.stage_draft(Path(tmp))
        args = upload.call_args.args[0]
        self.assertIn("--draft", args)
        self.assertEqual(args[args.index("--notes") + 1], BODY)
        self.assertIn("github.com/shiliaiwei/wei", args)
        self.assertEqual([Path(p).name for p in args[-3:]], list(ASSETS))
        self.assertEqual(json.loads(out.getvalue().splitlines()[-1]), APPROVAL)

    def test_wrong_repository_cannot_stage(self):
        with TemporaryDirectory() as tmp, patch.object(c.subprocess, "run") as upload, \
                patch.object(c, "api", return_value={"full_name": "other/wei"}):
            populate(Path(tmp))
            with self.assertRaises(ValueError):
                c.stage_draft(Path(tmp))
            upload.assert_not_called()

    def test_only_manual_run_on_main(self):
        env = dict(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="workflow_dispatch", GITHUB_REF="refs/heads/main",
                   GITHUB_REPOSITORY=c.REPOSITORY, GITHUB_SHA=COMMIT, APPROVAL=json.dumps(APPROVAL), PUBLISH="false")
        with patch.object(c, "verify_release") as verify:
            for k, v in (("GITHUB_REF", "refs/heads/test"), ("GITHUB_EVENT_NAME", "push"),
                         ("GITHUB_REPOSITORY", "other/wei"), ("PUBLISH", "yes"), ("APPROVAL", "")):
                with patch.dict(c.os.environ, {**env, k: v}), self.assertRaises(ValueError):
                    c.run_workflow()
            verify.assert_not_called()
            with patch.dict(c.os.environ, env):
                c.run_workflow()
            verify.assert_called_once_with(c.REPOSITORY, COMMIT, APPROVAL, publish=False)

    def test_verification_is_read_only_by_default(self):
        responses = [draft(), [OLD], [OLD], draft(), {"object": {"sha": COMMIT}}, []]
        with patch.object(c, "api", side_effect=responses) as request, \
                patch.object(c, "verify_download") as verify, redirect_stdout(StringIO()):
            c.verify_release(c.REPOSITORY, COMMIT, APPROVAL)
            verify.assert_called_once_with(c.REPOSITORY, 1, RECORD)
            self.assertTrue(all(len(call.args) == 1 for call in request.call_args_list))

    def test_stale_commit_or_replaced_asset_blocks_writes(self):
        for change, sha in [(False, "b" * 40), (True, COMMIT)]:
            second = draft()
            if change:
                second["assets"][0]["id"] = 99
            responses = [draft(), [OLD], [OLD], second, {"object": {"sha": sha}}]
            with patch.object(c, "api", side_effect=responses) as request, patch.object(c, "verify_download"):
                with self.assertRaises(ValueError):
                    c.verify_release(c.REPOSITORY, COMMIT, APPROVAL, publish=True)
                self.assertTrue(all(len(call.args) == 1 for call in request.call_args_list))

    def test_existing_tag_blocks_upload_and_publish(self):
        tags = [{"ref": "refs/tags/v3.5"}]
        with TemporaryDirectory() as tmp, patch.object(c, "api", side_effect=[INFO, [OLD], tags]), \
                patch.object(c.subprocess, "run") as upload, self.assertRaisesRegex(ValueError, "already exists"):
            populate(Path(tmp))
            c.stage_draft(Path(tmp))
        upload.assert_not_called()
        commit = "a" * 64
        responses = [draft(), [OLD], [OLD], draft(), {"object": {"sha": commit}}, tags]
        with patch.object(c, "api", side_effect=responses) as request, patch.object(c, "verify_download"), \
                self.assertRaisesRegex(ValueError, "already exists"):
            c.verify_release(c.REPOSITORY, commit, APPROVAL, publish=True)
        self.assertTrue(all(len(call.args) == 1 for call in request.call_args_list))

    def test_explicit_publish_only_after_verification(self):
        responses = [draft(), [OLD], [OLD], draft(), {"object": {"sha": COMMIT}}, [], {"id": 47, "draft": False}]
        with patch.object(c, "api", side_effect=responses) as request, \
                patch.object(c, "verify_download") as verify, redirect_stdout(StringIO()):
            c.verify_release(c.REPOSITORY, COMMIT, APPROVAL, publish=True)
            verify.assert_called_once()
            self.assertEqual(request.call_args.args[:2], (f"repos/{c.REPOSITORY}/releases/47", "PATCH"))
            self.assertFalse(request.call_args.args[2]["draft"])
            self.assertEqual(request.call_args.args[2]["body"], BODY)


if __name__ == "__main__":
    unittest.main()
