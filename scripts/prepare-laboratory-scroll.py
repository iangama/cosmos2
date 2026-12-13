"""Prepare the large-scale panel change against the selected sealed laboratory."""
import hashlib
import json
from pathlib import Path
import shutil
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'output/original-flow-hotfix-product0.33.0'
STAGE = ROOT / 'output/creative-laboratory-scroll-staging'
CSS = ROOT / 'scripts/creative-laboratory-v4/large-panel.css'
NAME = 'app/ui/laboratory.css'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original = json.loads((PARENT / 'build-manifest.json').read_text(encoding='utf-8'))
    assert original['candidate'] == '0.33.0' and not STAGE.exists()
    with tempfile.TemporaryDirectory(dir=STAGE.parent) as temp:
        staged = Path(temp) / 'product'
        for folder in ('app', 'data'):
            shutil.copytree(PARENT / folder, staged / folder, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        hashes = {name: digest(staged / name) for name in original['files_sha256']}
        assert hashes == original['files_sha256']
        with (staged / NAME).open('ab') as output:
            output.write(b'\n' + CSS.read_bytes())
        hashes[NAME] = digest(staged / NAME)
        proof = dict(parent=PARENT.relative_to(ROOT).as_posix(), parent_sha256=digest(PARENT / 'build-manifest.json'),
                     files_sha256=hashes, changed=[NAME], css_sha256=digest(CSS))
        (staged / 'preparation.json').write_text(json.dumps(proof, indent=2) + '\n', encoding='utf-8')
        staged.rename(STAGE)
    print(STAGE)


if __name__ == '__main__':
    main()
