from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from scripts import check_repository as policy
from src import main as cli


class ScaffoldTests(unittest.TestCase):
    def test_help_and_features(self):
        out = StringIO()
        with redirect_stdout(out):
            self.assertEqual(cli.main([]), 0)
            self.assertEqual(cli.main(["features"]), 0)
        self.assertIn("doctor", out.getvalue())
        self.assertEqual(out.getvalue().count("[planned]"), 4)

    def test_doctor_does_not_run_third_party_code(self):
        out = StringIO()
        with TemporaryDirectory() as tmp, patch.object(cli, "ROOT", Path(tmp)), \
                patch("subprocess.Popen") as popen, patch.object(cli.shutil, "which", return_value=None), \
                redirect_stdout(out):
            tools = Path(tmp) / "tools"
            tools.mkdir()
            (tools / "apktool.jar").write_bytes(b"placeholder")
            self.assertEqual(cli.main(["doctor"]), 0)
            popen.assert_not_called()
        self.assertIn("local JAR found", out.getvalue())
        self.assertIn("missing from PATH", out.getvalue())

    def test_private_files_rejected_even_if_force_added(self):
        paths = ["build/output.APK", "src/local.properties", "tools/bin/jadx", "keys/Store.JKS",
                 "assets/app.aab", "src/.env.production", "private/password.txt", "app/signing/file",
                 "src/classes.dex", "assets/release.p12", "example.key", "app/Key.Properties",
                 "tools/README.md", "test.jar", "test.keystore", "old.zip"]
        for path in paths:
            with self.subTest(path=path):
                self.assertFalse(policy.allowed(path, "100644"))
        self.assertFalse(policy.allowed("assets/icon.png", "120000"))
        self.assertFalse(policy.allowed("vendor/module", "160000"))

    def test_public_sources_assets_and_placeholders_allowed(self):
        for path in ("src/main.py", "tools/.gitkeep", "assets/.gitkeep", "assets/logo.png",
                     "README.md", ".github/workflows/ci.yml", "LICENSE"):
            self.assertTrue(policy.allowed(path, "100644"), path)


if __name__ == "__main__":
    unittest.main()
