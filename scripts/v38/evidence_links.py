"""Validate V38 relative Markdown file links and the manuscript map against Git."""
import argparse
import hashlib
import posixpath
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[2]
MAP = 'docs/v38/paper/SOURCE_MAP.md'
LINK = re.compile(r'\]\(([^)\n]+)\)')
SOURCE = re.compile(r'^\| [^|]+ \| \[[^]]+\]\(([^)]+)\) \| ([a-f0-9]{40}) \| ([a-f0-9]{64}) \|$')
SCOPE = re.compile(r'(docs/v38/.*|learn/v38_[^/]+|artifacts/10_extension/v5/post_c3b/(?:r(?:0[6-9]|[1-9]\d+)|screen\d+)/[^/]+)\.md$')


def git(*params):
    return subprocess.check_output(['git','-C',str(ROOT),*params])


def target(doc, value):
    link = urlsplit(value)
    if link.scheme in ('http','https','mailto'):
        return None
    if link.scheme or link.netloc:
        raise ValueError(f'Unsupported link in {doc}: {value}')
    path = unquote(link.path)
    if not path:
        return None
    if path.startswith('/') or '//' in path or '\\' in path or '\x00' in path:
        raise ValueError(f'Nonportable path in {doc}: {path}')
    result = posixpath.normpath(posixpath.join(posixpath.dirname(doc),path))
    if result=='..' or result.startswith('../'):
        raise ValueError(f'Path outside repository in {doc}: {path}')
    return result


def verify(worktree=False):
    paths = {}
    for row in git('ls-tree','-rz','HEAD').split(b'\0'):
        if row:
            fields, path = row.split(b'\t',1)
            mode, kind, obj = fields.decode().split()
            if mode in ('100644','100755') and kind=='blob':
                paths[path.decode()] = obj
    docs = [name for name in paths if SCOPE.fullmatch(name)]
    if MAP not in docs:
        raise ValueError('Missing source map')
    counts = dict(documents=len(docs),local_links=0,bindings=0)
    failures = []
    bindings = set()
    for name in docs:
        file = ROOT/name
        if worktree and file.is_file() and not file.is_symlink() and file.resolve().is_relative_to(ROOT):
            raw = file.read_bytes()
        else:
            raw = git('cat-file','blob',paths[name])
        for i,line in enumerate(raw.decode().splitlines(),1):
            for link in LINK.findall(line):
                try:
                    resolved = target(name,link)
                except ValueError as error:
                    failures.append(str(error))
                    continue
                if resolved is None:
                    continue
                counts['local_links'] += 1
                if resolved not in paths:
                    failures.append(f'{name} line {i}: missing tracked file {resolved}')
            if name!=MAP or not line.startswith('| ') or '](' not in line:
                continue
            match = SOURCE.fullmatch(line)
            if not match:
                failures.append(f'Source map row {i} is malformed')
                continue
            link, revision, expected = match.groups()
            f = target(name, link)
            if f not in paths or f in bindings:
                failures.append(f'Unknown or repeated binding {f}')
                continue
            subprocess.run(['git','-C',str(ROOT),'merge-base','--is-ancestor',revision,'HEAD'],check=True)
            obj = git('rev-parse',revision+':'+f).decode().strip()
            if obj != paths[f] or hashlib.sha256(git('cat-file','blob',obj)).hexdigest()!=expected:
                failures.append(f'Source map revision or digest drift for {f}')
            bindings.add(f)
    counts['bindings'] = len(bindings)
    if not bindings or not counts['local_links']:
        failures.append('Empty evidence map')
    if failures:
        raise ValueError('\n'.join(dict.fromkeys(failures)))
    return counts


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--worktree',action='store_true',
                        help='Read edits to tracked documents. Targets and map entries must already exist in HEAD.')
    print(verify(parser.parse_args().worktree))
