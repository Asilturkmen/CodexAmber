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
        self.next = self.root / f"pending-1.10.0-r{update.PATCH_REVISION}"
        for directory, data in ((self.live, "old"), (self.next, "new")):
            directory.mkdir()
            (directory / "codex.exe").write_text(data)
        self.old = self.live / "codex.exe"
        update.write_build(self.next, "1.10.0")
        self.config = self.root / "settings.json"
        self.config.write_bytes(b'{"custom":"preserve me"}')
        self.before = update.digest(self.config)

    def tearDown(self):
        self.assertEqual(update.digest(self.config), self.before)

    def test_upgrade_from_plain_marker_and_validate_metadata(self):
        self.assertEqual(update.revision(self.live), 0)
        (self.live / "amber-revision").write_text("2")
        self.assertEqual(update.revision(self.live), 2)
        with self.assertRaises(ValueError):
            update.revision(self.next, "1.10.1")
        (self.next / "amber-build.json").write_text('{"revision":true}')
        with self.assertRaises(ValueError):
            update.revision(self.next)

    def test_appearance_does_not_downgrade_upstream(self):
        with (patch.object(update, "ROOT", self.root),
              patch.object(update, "latest", return_value=("1.9.0", {})),
              patch.object(update, "current", return_value="1.10.0"),
              patch.object(update, "build") as build):
            update.update("update")
            build.assert_not_called()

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

    def test_first_install_checks_before_activation(self):
        root = self.root / "clean"
        root.mkdir()
        with (patch.object(update, "ROOT", root),
              patch.object(update, "latest", return_value=("1.10.0", {})),
              patch.object(update, "helpers") as helpers,
              patch.object(update, "build", return_value=self.next / "codex.exe"),
              patch.object(update, "smoke") as smoke,
              patch.object(update.shutil, "disk_usage") as space):
            space.return_value.free = 40 * 1024**3
            smoke.side_effect = RuntimeError("test failed")
            with self.assertRaisesRegex(RuntimeError, "test failed"):
                update.update("install")
            self.assertFalse((root / "bin").exists())
            self.assertFalse((root / self.next.name).exists())
            smoke.side_effect = None
            update.update("install")
            self.assertEqual((root / "bin/codex.exe").read_text(), "new")
            self.assertEqual(update.revision(root / "bin"), update.PATCH_REVISION)
            self.assertFalse((root / "previous").exists())
            self.assertTrue(helpers.call_args.kwargs["fetch"])

    def test_reinstall_does_not_rebuild(self):
        update.write_build(self.live, "1.10.0")
        with (patch.object(update, "ROOT", self.root),
              patch.object(update, "latest", return_value=("1.10.0", {})),
              patch.object(update, "current", return_value="1.10.0"),
              patch.object(update, "helpers") as helpers,
              patch.object(update, "build") as build,
              patch.object(update, "smoke") as smoke):
            update.update("install")
            helpers.assert_called_once_with(self.live, "1.10.0", {}, fetch=False)
            smoke.assert_called_once_with(self.live, "1.10.0")
            build.assert_not_called()

    def test_legacy_same_version_waits_then_activates_new_patch_once(self):
        legacy = self.root / "pending-1.10.0"
        legacy.mkdir()
        with (patch.object(update, "ROOT", self.root),
              patch.object(update, "latest", return_value=("1.10.0", {})),
              patch.object(update, "current", return_value="1.10.0"),
              patch.object(update, "helpers"), patch.object(update, "smoke"),
              patch.object(update, "running", side_effect=[True, False]),
              patch.object(update, "build") as build):
            update.update("update")
            self.assertEqual(self.old.read_text(), "old")
            update.update("update")
            self.assertEqual(self.old.read_text(), "new")
            update.update("update")
            build.assert_not_called()
            self.assertTrue(legacy.is_dir())

    def test_reject_stale_staged_revision(self):
        (self.next / "amber-build.json").unlink()
        with (patch.object(update, "ROOT", self.root),
              patch.object(update, "latest", return_value=("1.10.0", {})),
              patch.object(update, "current", return_value="1.10.0")):
            with self.assertRaisesRegex(RuntimeError, "patch revision"):
                update.update("update")
            self.assertEqual(self.old.read_text(), "old")

    def test_paste_check_required_for_new_patches(self):
        with (patch.object(update, "current", return_value="1.10.0"),
              patch.object(update.subprocess, "run") as run):
            run.return_value.stdout = "PASS: rendered"
            update.smoke(self.live, "1.10.0")
            run.assert_called_once()
            run.reset_mock()
            run.side_effect = [run.return_value, update.subprocess.CompletedProcess([], 0, "")]
            with self.assertRaisesRegex(RuntimeError, "--paste"):
                update.smoke(self.next, "1.10.0")
            self.assertEqual(run.call_args.args[0][-3:], ["--paste", "--multi", "--unicode"])
            run.side_effect = None
            update.smoke(self.next, "1.10.0")
            self.assertEqual(run.call_args.args[0][-3:], ["--wrap", "--style", "custom"])

    def test_insufficient_disk_space(self):
        with (patch.object(update, "ROOT", self.root),
              patch.object(update, "current", return_value="1.1.0"),
              patch.object(update, "latest", return_value=("1.2.0", {})),
              patch.object(update.shutil, "disk_usage") as space,
              patch.object(update, "build") as build):
            space.return_value.free = 1
            with self.assertRaisesRegex(RuntimeError, "30 GiB"):
                update.update("install")
            build.assert_not_called()
            self.assertEqual(self.old.read_text(), "old")

    def test_official_helpers_require_known_hash(self):
        package = self.root / ".codex/packages/standalone/releases/1.10.0-x86_64-pc-windows-msvc/bin"
        package.mkdir(parents=True)
        file = package / "codex-code-mode-host.exe"
        file.write_bytes(b"official helper")
        asset = "codex-code-mode-host-x86_64-pc-windows-msvc.exe"
        with (patch.object(update.Path, "home", return_value=self.root),
              patch.object(update, "HELPERS", ("codex-code-mode-host",)),
              patch.object(update, "download") as download,
              patch.object(update.subprocess, "run") as signature):
            update.helpers(self.live, "1.10.0", {asset: update.digest(file)}, fetch=True)
            download.assert_not_called()
            signature.assert_called_once()
            self.assertEqual((self.live / file.name).read_bytes(), file.read_bytes())
            download.side_effect = lambda url, dest: dest.write_bytes(b"wrong")
            with self.assertRaises(ValueError):
                update.helpers(self.next, "1.10.0", {asset: "invalid"}, fetch=True)
            download.assert_called_once()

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
