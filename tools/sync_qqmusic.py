#!/usr/bin/env python3
"""Stage a pinned QQ Music upstream update; publish only after offline validation.

Same safety gates as the Tencent Video sync: a script-only upstream change is
rebuilt, tested and published automatically, but any change to the snippet's
functional lines (capture routes / MITM hostnames) or a new QX global the
Egern wrapper does not shim blocks the sync for manual adapter review.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sync_upstream as base

ROOT = Path(__file__).resolve().parents[1]
REPO = 'ZenmoFeiShi/Qx'
# Local file name -> path inside the upstream repository.
FILES = {
    'qqmusic.snippet': 'docs/qx/qqmusic.snippet',
    'qqmusic.js': 'qqmusic.js',
}
OUTPUTS = ('upstream/qqmusic/qqmusic.snippet', 'upstream/qqmusic/qqmusic.js',
           'upstream/qqmusic/SOURCE.json', 'scripts/qqmusic.egern.js',
           'modules/qqmusic.egern.yaml', 'scripts/qqmusic.shadowrocket.js',
           'modules/qqmusic.shadowrocket.module')
# QX globals the Egern wrapper (tools/qqmusic-wrapper.js.txt) provides.
SHIMMED_GLOBALS = {'$request', '$prefs', '$task', '$notify', '$done'}


def validate_candidate(old_snippet, new_snippet, script):
    # Adapter URL dispatch and module mapping must be reviewed together.
    if base.functional_lines(old_snippet) != base.functional_lines(new_snippet):
        raise ValueError('Upstream rules changed; manual Egern rule/adapter review required')
    if not script.strip() or b'$done' not in script:
        raise ValueError('Upstream JS is empty or no longer a QX callback script')
    used = set(re.findall(r'\$[A-Za-z_][A-Za-z0-9_]*', script.decode('utf-8', 'replace')))
    unknown = used - SHIMMED_GLOBALS
    if unknown:
        raise ValueError(
            'Upstream JS uses QX globals the Egern wrapper does not shim: '
            + ', '.join(sorted(unknown)) + '; manual Egern adapter review required')


def sync(root=ROOT, fetch=base.download, check=False, revision=None):
    head = base.resolve_revision(fetch) if revision is None else revision
    if not isinstance(head, str) or not re.fullmatch(r'[0-9a-f]{40}', head):
        raise ValueError('Invalid upstream revision')
    # Both files are read at the same immutable revision, never two moving main URLs.
    candidate = {name: fetch(f'https://raw.githubusercontent.com/{REPO}/{head}/{path}')
                 for name, path in FILES.items()}
    validate_candidate((root / 'upstream/qqmusic/qqmusic.snippet').read_bytes(),
                       candidate['qqmusic.snippet'], candidate['qqmusic.js'])
    changed = any((root / 'upstream/qqmusic' / name).read_bytes() != candidate[name]
                  for name in FILES)
    if not changed:
        print('NO_CHANGE: QQ Music upstream source files are unchanged')
        return False
    if check:
        print('UPDATE_AVAILABLE:', head)
        return True
    scratch = Path(os.environ.get('TMPDIR', str(Path.home() / '.cache/ad-sync')))
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ad-qqmusic-sync-', dir=scratch) as folder:
        stage = Path(folder) / 'repo'
        shutil.copytree(root, stage, ignore=shutil.ignore_patterns(
            '.git', '.venv', '__pycache__', 'node_modules'))
        meta = json.loads((stage / 'upstream/qqmusic/SOURCE.json').read_text())
        meta['revision'] = head
        for name, data in candidate.items():
            (stage / 'upstream/qqmusic' / name).write_bytes(data)
            meta['files'][name] = {
                'url': f'https://raw.githubusercontent.com/{REPO}/{head}/{FILES[name]}',
                'sha256': hashlib.sha256(data).hexdigest(),
            }
        (stage / 'upstream/qqmusic/SOURCE.json').write_text(
            json.dumps(meta, ensure_ascii=False, indent=2) + '\n')
        version = re.search(r"const VERSION = '([0-9]+(?:\.[0-9]+)*)'",
                            candidate['qqmusic.js'].decode('utf-8', 'replace'))
        stamp = 'v' + version.group(1) if version else ''
        base.stamp_module_name(stage, 'modules/qqmusic.egern.yaml', 'QQ音乐签到与金币领奖', stamp)
        base.stamp_module_name(stage, 'modules/qqmusic.shadowrocket.module',
                               'QQ音乐签到与金币领奖', stamp)
        commands = [
            ['python3', 'tools/build.py'],
            ['node', '--check', 'scripts/qqmusic.egern.js'],
            ['node', '--check', 'scripts/qqmusic.shadowrocket.js'],
            ['node', '--test', *[str(p.relative_to(stage))
                                 for p in sorted((stage / 'tests').glob('*.test.mjs'))]],
            ['python3', 'tests/validate_module.py'],
        ]
        for command in commands:
            subprocess.run(command, cwd=stage, check=True, timeout=180)
        for name in OUTPUTS:
            shutil.copy2(stage / name, root / name)
    print('UPDATED_AND_VALIDATED:', head)
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check without changing files')
    parser.add_argument('--revision', help='Use a pinned SHA without querying the API')
    args = parser.parse_args()
    sync(check=args.check, revision=args.revision)
