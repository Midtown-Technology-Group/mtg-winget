"""Exercise the local site checker with the same tools as the PR workflow."""

import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.check_site import ROOT, copy_inputs


class SiteCheckTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "working copy"
        copy_inputs(ROOT, self.root)
        self.script = self.root / "scripts/check_site.py"
        shutil.copyfile(ROOT / "scripts/check_site.py", self.script)

    def check(self, expected_status):
        markers = [self.root / "_site/index.html", self.root / "api/data/index.json"]
        for marker in markers:
            marker.parent.mkdir(parents=True)
            marker.write_text("keep me", encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(self.script)],
            cwd=self.root.parent,
            env=dict(os.environ, WINGET_DATA_ROOT=str(self.root / "missing")),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        self.assertEqual(result.returncode, expected_status, result.stdout)
        for marker in markers:
            self.assertEqual(marker.read_text(encoding="utf-8"), "keep me")
        return result.stdout

    def test_ignores_existing_outputs_and_inherited_data_root(self):
        self.assertIn("feed tests passed", self.check(0))

    def test_detects_uncommitted_edit_even_with_stale_output(self):
        (self.root / "index.html").write_text(" ", encoding="utf-8")
        self.assertIn("_site/index.html is empty", self.check(1))

    def test_stops_at_failed_api_test(self):
        (self.root / "api/test/feed.test.js").write_text("process.exit(7)", encoding="utf-8")
        self.assertNotIn("prepare_site.ps1", self.check(7))
