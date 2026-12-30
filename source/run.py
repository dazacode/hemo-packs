#!/usr/bin/env python3
"""Runs the makers of the examples together with hemo.

    python3 source/run.py                    every example comes out byte for byte as it was (tools/dump -- --check)
    python3 source/run.py test               the tests of the examples
    python3 source/run.py dump KEY > FILE    the project file of one example
    python3 source/run.py write              after a change that is meant: new checksums in tools/dump/golden.sha256
    python3 source/run.py recipe             after a change of visual/cast/ferry.blood: tools/cast/courier.json again
    python3 source/run.py -- COMMAND ...     any other command, such as: -- node tools/arrival/render.mjs ...

It needs a checkout of hemo beside this repository (../hemo). For one somewhere else: --hemo PATH first, or HEMO=PATH.

Blood takes packages only from real folders inside one checkout. So this puts a copy of hemo and of source/ together in
out/hemo-packs, a folder of the checkout of hemo that git ignores, and works there. Change files here, never in that copy."""
import json, os, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# About source/ itself. Everything else goes into the copy.
OWN = {'README.md', 'LICENSE', 'THIRD-PARTY-NOTICES.md', 'run.py'}
# What the makers have no use for.
SKIP = ('docs/', 'docs-site/', '.github/')


def stop(why): raise SystemExit(why)


def listed(folder):
    out = subprocess.run(['git', '-C', folder, 'ls-files', '-z', '--cached', '--others', '--exclude-standard'], stdout=subprocess.PIPE, check=True).stdout
    return sorted({f for f in out.decode().split('\0') if f and os.path.isfile(os.path.join(folder, f))})


def members(names, text):
    """workspace.blood of hemo, with the packages of source/ in it."""
    here = [os.path.dirname(n) for n in names if os.path.basename(n) == 'package.blood']
    return text.replace('members: [', 'members: [' + ''.join('"%s", ' % p for p in here), 1)


def put(hemo):
    """Brings the copy up to date and says where it is. What has not changed is left alone, so Blood does not build it again."""
    to = os.path.join(hemo, 'out', 'hemo-packs'); note = os.path.join(to, '.copied.json')
    theirs = {f: hemo for f in listed(hemo) if not f.startswith(SKIP)}
    ours = {f: HERE for f in listed(HERE) if f not in OWN}
    both = sorted(set(theirs) & set(ours))
    if both: stop('hemo has these files too. Each belongs in one repository only:\n  ' + '\n  '.join(both))
    # The built app is not in git, and what draws an example needs it.
    if os.path.isfile(os.path.join(hemo, 'site', 'hemo.wasm')): theirs['site/hemo.wasm'] = hemo
    files = {**theirs, **ours}
    os.makedirs(to, exist_ok=True)
    was = json.load(open(note)) if os.path.isfile(note) else []
    for f in was:
        if f not in files and os.path.isfile(os.path.join(to, f)): os.remove(os.path.join(to, f))
    for f, root in files.items():
        at, there = os.path.join(root, f), os.path.join(to, f)
        if f == 'workspace.blood':
            text = members(ours, open(at, encoding='utf-8').read())
            if not os.path.isfile(there) or open(there, encoding='utf-8').read() != text:
                with open(there, 'w', encoding='utf-8') as out: out.write(text)
            continue
        a = os.stat(at)
        if os.path.isfile(there):
            b = os.stat(there)
            if a.st_size == b.st_size and a.st_mtime_ns == b.st_mtime_ns: continue
        os.makedirs(os.path.dirname(there), exist_ok=True); shutil.copy2(at, there)
    with open(note, 'w') as out: json.dump(sorted(files), out)
    # The tools read and write packs/ of hemo itself.
    packs = os.path.join(to, 'packs')
    if not os.path.lexists(packs): os.symlink(os.path.join('..', '..', 'packs'), packs)
    return to


def main():
    words = sys.argv[1:]; hemo = os.environ.get('HEMO') or os.path.join(HERE, '..', '..', 'hemo')
    if words[:1] == ['--hemo']:
        if len(words) < 2: stop('--hemo needs a path')
        hemo, words = words[1], words[2:]
    if words[:1] and words[0] in ('-h', '--help', 'help'): print(__doc__); return 0
    hemo = os.path.abspath(hemo)
    if not os.path.isfile(os.path.join(hemo, 'workspace.blood')): stop('No checkout of hemo beside this repository. Name one: python3 source/run.py --hemo PATH')
    own = os.path.expanduser('~/.blood/bin/blood'); blood = own if os.path.isfile(own) else 'blood'
    what, rest = (words[0] if words else 'check'), words[1:]
    dump = [blood, 'run', 'tools/dump', '--']
    if what == 'check' and not rest: run = dump + ['--check']
    elif what == 'write' and not rest: run = dump + ['--write']
    elif what == 'dump' and len(rest) == 1: run = dump + rest
    elif what == 'recipe' and not rest: run = dump + ['--recipe']
    elif what == 'test': run = [blood, 'test', 'demos', 'demos/arrival', 'demos/desk', 'tools/arrival', 'tools/dump', 'tools/plan', 'visual/cast/ferry_tests.blood', 'tools/cast', '--release'] + rest
    elif what == '--' and rest: run = rest
    else: print(__doc__); return 2
    to = put(hemo)
    if what == 'recipe':
        text = subprocess.run(run, cwd=to, stdout=subprocess.PIPE, check=True).stdout
        with open(os.path.join(HERE, 'tools', 'cast', 'courier.json'), 'wb') as out: out.write(text)
        print('Wrote source/tools/cast/courier.json'); return 0
    code = subprocess.run(run, cwd=to).returncode
    if what == 'write' and code == 0: shutil.copy2(os.path.join(to, 'tools', 'dump', 'golden.sha256'), os.path.join(HERE, 'tools', 'dump', 'golden.sha256'))
    return code


if __name__ == '__main__': sys.exit(main())
