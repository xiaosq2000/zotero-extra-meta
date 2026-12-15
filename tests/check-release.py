#!/usr/bin/env python3
"""Check the release pair offline, independently of the builder."""

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
BUILD = [sys.executable, str(ROOT / "scripts/build-xpi.py")]
RELEASES = "https://github.com/xiaosq2000/zotero-extra-meta/releases"


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dist = Path(tmp.name)
        self.manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        self.version = self.manifest["version"]

    def test_update_describes_the_shipped_xpi(self):
        command = [*BUILD, "--dist", str(self.dist), "--tag", f"v{self.version}"]
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        xpi = self.dist / f"zotero-extra-meta-{self.version}.xpi"
        feed = self.dist / "updates.json"
        self.assertEqual(set(self.dist.iterdir()), {xpi, feed})
        with ZipFile(xpi) as bundle:
            self.assertIsNone(bundle.testzip())
            self.assertNotIn("updates.json", bundle.namelist())
            manifest = json.loads(bundle.read("manifest.json"))
            self.assertEqual(manifest, self.manifest)

        app = manifest["applications"]["zotero"]
        self.assertEqual(app["id"], "extra-meta@dotfiles.local")
        self.assertEqual(app["update_url"], f"{RELEASES}/latest/download/updates.json")
        addons = json.loads(feed.read_bytes())["addons"]
        self.assertEqual(list(addons), [app["id"]])
        (update,) = addons[app["id"]]["updates"]
        self.assertEqual(update["version"], manifest["version"])
        self.assertEqual(
            update["update_link"], f"{RELEASES}/download/v{self.version}/{xpi.name}"
        )
        self.assertEqual(
            update["update_hash"],
            "sha256:" + hashlib.sha256(xpi.read_bytes()).hexdigest(),
        )
        self.assertEqual(
            update["applications"]["zotero"],
            {
                "strict_min_version": app["strict_min_version"],
                "strict_max_version": app["strict_max_version"],
            },
        )

        original = xpi.read_bytes(), feed.read_bytes()
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL)
        self.assertEqual((xpi.read_bytes(), feed.read_bytes()), original)

    def test_wrong_tag_writes_nothing(self):
        result = subprocess.run(
            [*BUILD, "--dist", str(self.dist), "--tag", f"v{self.version}-other"],
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not match", result.stderr)
        self.assertEqual(list(self.dist.iterdir()), [])

    def test_custom_output_does_not_publish_a_feed(self):
        xpi = self.dist / "local.xpi"
        subprocess.run([*BUILD, str(xpi)], check=True, stdout=subprocess.DEVNULL)
        self.assertEqual(list(self.dist.iterdir()), [xpi])


if __name__ == "__main__":
    unittest.main()
