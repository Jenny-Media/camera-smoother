"""Run the skill's shell resolver against disposable installations."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SKILL = Path(__file__).resolve().parents[1] / "skills/camera-move-smoothing"
RESOLVER = (SKILL / "SKILL.md").read_text().split("```sh\n", 1)[1].split("```", 1)[0]
CLI = """#!/bin/sh
case "$*" in
  --version) echo 'camera-smoother 0.1.2' ;;
  'analyze --help') echo 'analyze' ;;
  'render --help') echo '--plan --interpolate --preset' ;;
  *) exit 1 ;;
esac
"""


class SkillResolutionTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="camera skill ")
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        checkout = self.home / "source checkout"
        skill = checkout / "skills" / SKILL.name
        skill.mkdir(parents=True)
        (checkout / "smoother").mkdir()
        (checkout / "smoother/__main__.py").touch()
        self.link = self.home / "linked skill"
        self.link.symlink_to(skill)
        self.source = checkout / "camera-smoother"
        self.installed = self.home / ".local/share/camera-smoother/camera-smoother"
        self.installed.parent.mkdir(parents=True)
        for path in (self.source, self.installed):
            path.write_text(CLI)
            path.chmod(0o700)

    def resolve(self, **overrides):
        env = {"PATH": os.defpath, "HOME": str(self.home), "SKILL_DIR": str(self.link)}
        return subprocess.run(["/bin/sh", "-eu", "-c", RESOLVER + 'echo "$CS"'],
                              cwd=self.home, env={**env, **overrides}, text=True, capture_output=True)

    def test_prefers_installer_home_and_resolves_linked_checkout(self):
        self.assertEqual(self.resolve().stdout.strip(), str(self.installed))
        result = self.resolve(HOME="/unused", CAMERA_SMOOTHER_INSTALL_HOME=str(self.home))
        self.assertEqual(result.stdout.strip(), str(self.installed))
        self.installed.unlink()
        self.assertEqual(self.resolve().stdout.strip(), str(self.source))

    def test_incompatible_clis_and_unrelated_working_directory(self):
        self.installed.write_text(CLI.replace("--plan", ""))
        self.assertEqual(self.resolve().stdout.strip(), str(self.source))
        self.source.write_text(CLI.replace("camera-smoother", "other-tool"))
        unrelated = self.home / "camera-smoother"
        unrelated.write_text(CLI)
        unrelated.chmod(0o700)
        result = self.resolve()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
