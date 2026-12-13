"""Assemble an isolated laboratory candidate from its sealed predecessor."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import tempfile


ROOT = Path(__file__).resolve().parents[1]
RELEASES = {
    '0.33.2': ('0.33.1', 'creative-laboratory-v5', 'creative-laboratory-guidance-staging'),
    '0.33.3': ('0.33.2', 'creative-laboratory-v6', 'creative-laboratory-clock-staging'),
    '0.34.0': ('0.33.3', 'creative-laboratory-v7', 'creative-laboratory-events-staging'),
    '0.34.1': ('0.34.0', 'creative-laboratory-v8', 'creative-laboratory-overview-staging'),
    '0.35.0': ('0.34.1', 'creative-laboratory-v9', 'creative-laboratory-empty-staging'),
    '0.36.0': ('0.35.0', 'creative-laboratory-v10', 'creative-laboratory-studies-staging'),
    '0.36.1': ('0.36.0', 'creative-laboratory-v11', 'creative-laboratory-samples-staging'),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--candidate', choices=RELEASES, default='0.33.2')
    expected, overlay, folder = RELEASES[parser.parse_args().candidate]
    parent = ROOT / 'output' / ('original-flow-hotfix-product' + expected)
    source = ROOT / 'scripts' / overlay
    stage = ROOT / 'output' / folder
    previous = json.loads((parent / 'build-manifest.json').read_bytes())
    inputs = sorted(p for p in source.rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    assert previous['candidate'] == expected
    with tempfile.TemporaryDirectory(dir=stage.parent) as temporary:
        product = Path(temporary) / 'product'
        for directory in ('app', 'data'):
            shutil.copytree(parent / directory, product / directory, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        files = previous['files_sha256'].copy()
        assert all(sha(product / n) == h for n,h in files.items())
        for path in inputs:
            name = path.relative_to(source).as_posix()
            shutil.copyfile(path, product / name)
            files[name] = sha(path)
        changed = sorted(n for n,h in files.items() if previous['files_sha256'].get(n) != h)
        proof = dict(parent_sha256=sha(parent / 'build-manifest.json'), files_sha256=files, changed=changed)
        (product / 'preparation.json').write_text(json.dumps(proof, indent=2)+'\n', encoding='utf8')
        if stage.exists():
            old = stage / 'preparation.json'
            prior = json.loads(old.read_bytes())
            assert set(p.name for p in stage.iterdir()) <= {'app','data','preparation.json'}
            assert all(sha(stage/n)==h for n,h in prior['files_sha256'].items())
            if prior == proof:
                print(json.dumps(changed))
                return
            archived = stage.with_name(stage.name + '-' + sha(old)[:12])
            stage.rename(archived)
            try:
                product.rename(stage)
            except OSError:
                archived.rename(stage)
                raise
        else:
            product.rename(stage)
    print(json.dumps(changed))


if __name__ == '__main__':
    main()
