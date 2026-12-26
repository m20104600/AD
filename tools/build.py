#!/usr/bin/env python3
"""Offline deterministic build; validates the pinned upstream snapshots."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# (upstream dir, upstream script, wrapper, output script)
BUILDS = (
    ('upstream', 'Txvideoad.js', 'tools/egern-wrapper.js.txt',
     'scripts/txvideo-ad.egern.js'),
    ('upstream/qqmusic', 'qqmusic.js', 'tools/qqmusic-wrapper.js.txt',
     'scripts/qqmusic.egern.js'),
    ('upstream/qqmusic', 'qqmusic.js', 'tools/qqmusic-shadowrocket-wrapper.js.txt',
     'scripts/qqmusic.shadowrocket.js'),
)

for upstream_dir, script_name, wrapper_name, output_name in BUILDS:
    meta = json.loads((ROOT / upstream_dir / 'SOURCE.json').read_text())
    for name, info in meta['files'].items():
        data = (ROOT / upstream_dir / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != info['sha256']:
            raise SystemExit('Upstream checksum mismatch: ' + name)
    source = (ROOT / upstream_dir / script_name).read_text()
    wrapper = (ROOT / wrapper_name).read_text()
    assert wrapper.count('/*__UPSTREAM__*/') == 1
    output = wrapper.replace(
        '/*__UPSTREAM__*/',
        '// BEGIN UNCHANGED UPSTREAM\n' + source + '\n// END UNCHANGED UPSTREAM')
    path = ROOT / output_name
    path.parent.mkdir(exist_ok=True)
    path.write_text(output)
    print('Built', path.relative_to(ROOT), len(output.encode()), 'bytes')
