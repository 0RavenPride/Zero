#!/usr/bin/env python3
"""Rebuilds the private @offgrid/* packages into <repo>/shared and points package.json/metro at them.
Usage: python3 install_shared.py <repo-root>"""
import subprocess, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
here = Path(__file__).parent
dst = root / 'shared'
subprocess.check_call([sys.executable, str(here / 'build_shared.py'), str(here / 'runtime_names.json'), str(dst)])
(dst / 'node_modules').mkdir(exist_ok=True)
(dst / 'node_modules' / '.gitkeep').write_text('')
def sub(path, a, b):
    p = root / path
    if not p.exists(): print('skip', path); return
    s = p.read_text(encoding='utf-8'); n = s.replace(a, b)
    if n != s: p.write_text(n, encoding='utf-8'); print('edited', path)
    else: print('nochange', path)
sub('package.json', 'file:../shared/packages/', 'file:./shared/packages/')
sub('package-lock.json', '../shared/packages/', 'shared/packages/')
sub('metro.config.js', "const linked = path.resolve(__dirname, '../shared');", "const linked = path.resolve(__dirname, 'shared');")
print('shared/ ready')
