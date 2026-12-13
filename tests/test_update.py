from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import update


class UpdateTest(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.live = self.root / "bin"
        self.next = self.root / "pending-1.10.0"
        for directory, data in ((self.live, "old"), (self.next, "new")):
            directory.mkdir()
            (directory / "codex.exe").write_text(data)
        self.old = self.live / "codex.exe"

    def test_strict_version(self):
        self.assertGreater(update.version("1.10.0"), update.version("1.9.0"))
        for bad in ["1.0.0-beta", "../release", "v1.2.3", "1.2", "1.0.0\n"]:
            with self.assertRaises(ValueError):
                update.version(bad)

    @patch.object(update, "api", return_value={"draft": False, "prerelease": True})
    def test_reject_prerelease(self, _):
        with self.assertRaises(ValueError):
            update.latest()

    @patch.object(update, "running", return_value=True)
    def test_busy(self, _):
        self.assertFalse(update.activate(self.root, self.next))
        self.assertEqual(self.old.read_text(), "old")
        self.assertTrue(self.next.exists())

    @patch.object(update, "running", return_value=False)
    def test_swap(self, _):
        self.assertTrue(update.activate(self.root, self.next))
        self.assertEqual(self.old.read_text(), "new")
        self.assertEqual((self.root / "previous/codex.exe").read_text(), "old")

    @patch.object(update, "running", return_value=False)
    def test_rollback(self, _):
        with self.assertRaises(FileNotFoundError):
            update.activate(self.root, self.root / "missing")
        self.assertEqual(self.old.read_text(), "old")

    def test_restart_after_interruption(self):
        self.live.rename(self.root / "previous")
        with patch.object(update, "ROOT", self.root):
            update.update("update")
        self.assertEqual(self.old.read_text(), "old")

    def test_bad_hash(self):
        name = update.HELPERS[0]
        (self.next / (name + ".exe")).write_bytes(b"unexpected")
        with self.assertRaises(ValueError):
            update.helpers(self.next, "1.10.0",
                           {name + "-x86_64-pc-windows-msvc.exe": "sha256:" + "0"*64}, fetch=False)

    def test_lock_preserves_external_versions(self):
        (self.root / "Cargo.toml").write_text('[workspace.package]\nversion = "1.10.0"\n')
        local = '[[package]]\nname = "cli"\nversion = "0.0.0"\n'
        external = local + 'source = "registry"\n'
        lock = self.root / "Cargo.lock"
        lock.write_text(local + external)
        update.prepare_lock(self.root, "1.10.0")
        self.assertEqual(lock.read_text(), local.replace("0.0.0", "1.10.0") + external)

    def test_update_modes(self):
        with (patch.object(update, "ROOT", self.root),
              patch.object(update, "current", return_value="1.9.0"),
              patch.object(update, "helpers") as helpers,
              patch.object(update, "smoke") as smoke,
              patch.object(update, "latest", return_value=("1.10.0", {})),
              patch.object(update, "running", return_value=False)):
            update.update("check")
            helpers.assert_not_called()
            smoke.side_effect = RuntimeError("wrong color")
            with self.assertRaises(RuntimeError):
                update.update("update")
            self.assertEqual(self.old.read_text(), "old")
            smoke.side_effect = None
            update.update("update")
            self.assertEqual(self.old.read_text(), "new")


if __name__ == "__main__":
    unittest.main()
