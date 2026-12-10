import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import setup


class DeploymentTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(prefix="Sub2API 测试 ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.source = self.home / "source" / "sub2api-imagegen"
        (self.source / "scripts").mkdir(parents=True)
        (self.source / "scripts" / "generate.py").write_text("print('ok')\n", encoding="utf-8")
        (self.source / "VERSION").write_text("1.0.0\n", encoding="utf-8")
        for context in (patch.object(setup, "SOURCE", self.source),
                        patch.object(Path, "home", return_value=self.home)):
            context.start()
            self.addCleanup(context.stop)

    def test_install_reuse_upgrade_and_repair(self):
        target, action = setup.install_skill()
        self.assertEqual(action, "installed")
        self.assertEqual(setup.install_skill(), (target, "up_to_date"))
        (self.source / "VERSION").write_text("1.0.1\n", encoding="utf-8")
        self.assertEqual(setup.install_skill(), (target, "updated"))
        self.assertEqual((target / "VERSION").read_text().strip(), "1.0.1")
        versions = self.home.glob(".agents/sub2api-backups/*/sub2api-imagegen/VERSION")
        self.assertEqual([path.read_text().strip() for path in versions], ["1.0.0"])
        (target / "scripts" / "generate.py").unlink()
        self.assertEqual(setup.install_skill(), (target, "updated"))

    def test_restore_after_swap_failure(self):
        target, _ = setup.install_skill()
        (self.source / "VERSION").write_text("1.0.1\n", encoding="utf-8")
        original = Path.rename

        def rename(path, destination):
            if path.parent.name.startswith(".sub2api-install-"):
                raise OSError("simulated swap failure")
            return original(path, destination)

        with patch.object(Path, "rename", rename):
            with self.assertRaisesRegex(OSError, "swap failure"):
                setup.install_skill()
        self.assertEqual((target / "VERSION").read_text().strip(), "1.0.0")

    def test_saved_key_skips_dialog(self):
        store = Mock(read=lambda: "test-only")
        with patch.object(setup, "load_settings", return_value={"base_url": "https://example.com"}), \
             patch.object(setup, "credential_store", return_value=store), \
             patch.object(setup, "native_prompt") as prompt:
            setup.configure(False, gui=True)
        prompt.assert_not_called()
        store.write.assert_not_called()

    def test_status_contains_version_and_action(self):
        with patch.object(setup, "APP_DIR", self.home):
            setup.record_status("ready", "1.0.1", "updated")
        status = json.loads((self.home / "install-status.json").read_text())
        self.assertEqual(status, {"status": "ready", "version": "1.0.1", "action": "updated"})
