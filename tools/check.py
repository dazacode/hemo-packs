#!/usr/bin/env python3
"""Says whether this repository may be published as it is: python3 tools/check.py [--base REF] [--all]

    published files are as they were     whatever lies in a v1/, v2/ ... folder of REF (origin/main without it) is never changed, moved or removed
    every example says what it is        demos/KEY/README.md
    every file says whose it is          a new file is named in CREDITS.md or in the README of its folder
    nothing is too large                 GitHub takes no file above 100 MB
    nothing private                      no home folder, mail address, key or token
    source/ holds text only              pictures, sounds and models are published in a folder with a version

It reads what is new since REF, also before a commit. --all looks for private things in every file that is here.
tools/packs.py in hemo asks the same questions before it copies anything here. GitHub runs this on every push and pull request."""
import argparse, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LARGEST = 100 * 1024 * 1024  # GitHub refuses more

PRIVATE = [
    ('a home folder', re.compile(rb'(?:/Users/|/home/|[A-Za-z]:\\{1,2}Users\\{1,2})(?!Shared\b|runner\b|USER\b|NAME\b|you\b|me\b)[A-Za-z0-9][A-Za-z0-9._-]{1,31}(?=[/\\"\'\s])')),
    ('a key or token', re.compile(rb'\b(?:ghp|gho|ghs|ghu)_[A-Za-z0-9]{36}|\bgithub_pat_[A-Za-z0-9_]{60,}|\bsk-(?:ant-|proj-)?[A-Za-z0-9_-]{32,}|\bAKIA[0-9A-Z]{16}\b|\bxox[abpr]-[A-Za-z0-9-]{20,}|\bAIza[A-Za-z0-9_-]{35}\b|\bhf_[A-Za-z0-9]{34}\b|-----BEGIN [A-Z ]*PRIVATE KEY-----')),
]
MAIL = re.compile(rb'(?<![A-Za-z0-9._%+/@-])[A-Za-z0-9][A-Za-z0-9._%+-]*@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9])')
# These belong to nobody, or stand in a licence that has to stay whole.
MAIL_OK = re.compile(rb'(?i)@(?:example\.(?:com|org|net)|users\.noreply\.github\.com)$|^(?:git|noreply)@')
TEXT = {'.md', '.txt', '.json', '.csv', '.svg', '.blood', '.py', '.mjs', '.js', '.css', '.html', '.yml', '.yaml', '.sha256', ''}


def version_at(path):
    """Where the folder with the version begins in a path, or -1."""
    if path.startswith('source/'): return -1
    parts = path.split('/')
    return next((i for i, p in enumerate(parts[:-1]) if re.fullmatch(r'v\d+', p)), -1)


def private(path, data):
    """What in a file must not become public."""
    bad = ['%s: has %s in it. Take it out before you publish' % (path, what) for what, sign in PRIVATE if sign.search(data)]
    if os.path.splitext(path)[1].lower() in TEXT and os.path.basename(path) != 'LICENSE':
        if any(not MAIL_OK.search(m.group()) for m in MAIL.finditer(data)): bad.append('%s: has a mail address in it. Take it out before you publish' % path)
    return bad


def says_whose(path, read):
    """Whether a published file is named where people look for its maker. read(path) gives a text here, '' when there is none."""
    parts, at = path.split('/'), version_at(path)
    if at < 0: return []
    name = parts[-1]
    if name in ('LICENSE', 'CREDITS.txt', 'SOURCES.json') : return []
    if parts[0] == 'demos':
        page = 'demos/%s/README.md' % parts[1]
        text = read(page)
        if not text: return ['%s: write %s first. It says what the example is made of and who may use it' % (path, page)]
        return [] if name in text or name in read('CREDITS.md') else ['%s: name it in %s or in CREDITS.md, with who made it' % (path, page)]
    if parts[0] == 'instruments':
        page = '/'.join(parts[:at + 1]) + '/CREDITS.txt'
        return [] if read(page) else ['%s: %s is missing' % (path, page)]
    # Pictures that belong together may be named as one: ground/v1/grass*.webp.
    stem = re.sub(r'(-form|-rough)?\.[a-z0-9]+$', '', name)
    whole = '/'.join(parts[:-1]) + '/'
    text = read('CREDITS.md')
    return [] if name in text or whole + stem in text else ['%s: name it in CREDITS.md, with who made it' % path]


def one(path, data, read):
    """Everything there is to say against publishing one new file."""
    bad = private(path, data) + says_whose(path, read)
    if len(data) > LARGEST: bad.append('%s: %d MB. GitHub takes no file above 100 MB: make it smaller or split it' % (path, len(data) // 1048576))
    if path.startswith('source/') and os.path.splitext(path)[1].lower() not in TEXT: bad.append('%s: source/ holds text only. Publish it in a folder with a version, such as demos/KEY/v1/' % path)
    return bad


def git(*words): return subprocess.run(['git', '-C', ROOT, *words], stdout=subprocess.PIPE, check=True).stdout.decode()


def here(path):
    try:
        with open(os.path.join(ROOT, path), 'rb') as f: return f.read()
    except OSError: return b''


def text_here(path): return here(path).decode('utf-8', 'replace')


def main():
    ask = argparse.ArgumentParser(add_help=True); ask.add_argument('--base', default='origin/main'); ask.add_argument('--all', action='store_true')
    given = ask.parse_args()
    try: base = git('merge-base', given.base, 'HEAD').strip()
    except subprocess.CalledProcessError: raise SystemExit('No %s here. Fetch it, or name the branch to compare with: --base REF' % given.base)
    # Names and states only: files that a partial checkout does not hold are not fetched for this.
    words = git('diff', '--name-status', '--no-renames', '-z', base).split('\0')
    states = dict(zip(words[1::2], words[0::2]))
    for f in git('ls-files', '-z', '--others', '--exclude-standard').split('\0'):
        if f: states[f] = 'M' if states.get(f) == 'D' else 'A'
    bad = ['%s: is published and never changes. Put it back, and give the new file the next version, such as v2/' % f for f, s in sorted(states.items()) if s != 'A' and version_at(f) >= 0]
    files = {f for f in git('ls-files', '-z', '--cached', '--others', '--exclude-standard').split('\0') if f} - {f for f, s in states.items() if s == 'D'}
    for key in sorted({f.split('/')[1] for f in files if f.startswith('demos/') and f.count('/') > 1}):
        if 'demos/%s/README.md' % key not in files: bad.append('demos/%s: has no README.md. It says what the example is made of and who may use it' % key)
    for f in sorted(f for f, s in states.items() if s != 'D'): bad += one(f, here(f), text_here) if states[f] == 'A' else private(f, here(f))
    if given.all: bad += [line for f in sorted(files - set(states)) for line in private(f, here(f))]
    bad = list(dict.fromkeys(bad))
    for line in bad: print(line)
    print('check: %d problem(s)' % len(bad) if bad else 'check: ok, %d new or changed files' % sum(s != 'D' for s in states.values()))
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
