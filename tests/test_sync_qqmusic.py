import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('sync_qqmusic', ROOT / 'tools/sync_qqmusic.py')
sync = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync)


class QQMusicSyncSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR'))
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        (self.root / 'upstream/qqmusic').mkdir(parents=True)
        self.snippet = (b'#!name = QQ\n'
                        b'^https://u6.example/ url script-request-body https://a/qqmusic.js\n'
                        b'hostname = u6.example\n')
        self.script = b'$prefs.valueForKey("k"); $done({});\n'
        (self.root / 'upstream/qqmusic/qqmusic.snippet').write_bytes(self.snippet)
        (self.root / 'upstream/qqmusic/qqmusic.js').write_bytes(self.script)
        (self.root / 'upstream/qqmusic/SOURCE.json').write_text(json.dumps({'files': {}}))
        (self.root / 'modules').mkdir()
        (self.root / 'modules/qqmusic.egern.yaml').write_text(
            'name: QQ音乐签到与金币领奖 v1.0.0\n')
        (self.root / 'modules/qqmusic.shadowrocket.module').write_text(
            '#!name=QQ音乐签到与金币领奖 v1.0.0\n')
        self.sha = 'b' * 40
        self.calls = []

    def fetch(self, url):
        self.calls.append(url)
        if '/commits/main' in url:
            return json.dumps({'sha': self.sha}).encode()
        return self.snippet if url.endswith('.snippet') else self.script

    def test_unchanged_upstream_does_not_write(self):
        before = (self.root / 'upstream/qqmusic/SOURCE.json').read_bytes()
        self.assertFalse(sync.sync(self.root, self.fetch))
        self.assertEqual((self.root / 'upstream/qqmusic/SOURCE.json').read_bytes(), before)
        # Snippet is fetched from its docs/qx path at the pinned revision.
        self.assertTrue(any(u.endswith('/' + self.sha + '/docs/qx/qqmusic.snippet')
                            for u in self.calls))

    def test_rule_change_is_blocked_before_write(self):
        self.snippet = self.snippet.replace(b'hostname = u6.example',
                                            b'hostname = u6.example, tmead.example')
        with self.assertRaisesRegex(ValueError, 'manual Egern'):
            sync.sync(self.root, self.fetch)
        self.assertNotIn(b'tmead', (self.root / 'upstream/qqmusic/qqmusic.snippet').read_bytes())

    def test_version_cache_buster_is_not_a_rule_change(self):
        bumped = self.snippet.replace(b'qqmusic.js', b'qqmusic.js?v=2.0.1')
        sync.validate_candidate(self.snippet, bumped, self.script)

    def test_new_qx_global_is_blocked(self):
        self.script = b'$persistentStore.read("k"); $done({});\n'
        with self.assertRaisesRegex(ValueError, 'does not shim'):
            sync.sync(self.root, self.fetch)

    def test_check_mode_never_publishes(self):
        self.script = b'$notify("t", "s", "b"); $done();\n'
        self.assertTrue(sync.sync(self.root, self.fetch, check=True))
        self.assertNotIn(b'$notify', (self.root / 'upstream/qqmusic/qqmusic.js').read_bytes())

    def test_success_copies_only_validated_artifacts(self):
        self.script = b"const VERSION = '2.0.1'; $notify('t', 's', 'b'); $done();\n"

        def validated(command, cwd, **kwargs):
            for name in ('qqmusic.egern.js', 'qqmusic.shadowrocket.js'):
                target = cwd / 'scripts' / name
                target.parent.mkdir(exist_ok=True)
                target.write_text('validated build')

        with patch.object(sync.subprocess, 'run', side_effect=validated) as run:
            (self.root / 'scripts').mkdir()
            self.assertTrue(sync.sync(self.root, self.fetch))
            self.assertEqual(run.call_count, 5)
        self.assertEqual((self.root / 'upstream/qqmusic/qqmusic.js').read_bytes(), self.script)
        self.assertEqual((self.root / 'scripts/qqmusic.egern.js').read_text(), 'validated build')
        meta = json.loads((self.root / 'upstream/qqmusic/SOURCE.json').read_text())
        self.assertEqual(meta['revision'], self.sha)
        self.assertIn('/docs/qx/qqmusic.snippet', meta['files']['qqmusic.snippet']['url'])
        self.assertIn('name: QQ音乐签到与金币领奖 v2.0.1',
                      (self.root / 'modules/qqmusic.egern.yaml').read_text())
        self.assertIn('#!name=QQ音乐签到与金币领奖 v2.0.1',
                      (self.root / 'modules/qqmusic.shadowrocket.module').read_text())


if __name__ == '__main__':
    unittest.main()
