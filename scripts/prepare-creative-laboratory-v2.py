"""Prepare a separate laboratory work area; never select or change a live product."""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'output/original-flow-hotfix-product0.32.6'
TARGET = ROOT / 'output/creative-laboratory-staging-v2'
SOURCE = ROOT / 'scripts/creative-laboratory'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def replace_once(source, old, new):
    assert source.count(old) == 1, old[:100]
    return source.replace(old, new, 1)


def main():
    assert not TARGET.exists()
    previous = json.loads((PARENT / 'build-manifest.json').read_text())
    assert all(sha(PARENT / n) == h for n, h in previous['files_sha256'].items())
    for name in ('app', 'data'):
        shutil.copytree(PARENT / name, TARGET / name, ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
    shutil.copy2(SOURCE / 'experiment_composer.py', TARGET / 'app/experiment_composer.py')
    p = TARGET / 'app/worker.py'
    source = p.read_text()
    source = replace_once(source, 'from session import Session', 'from session import Session\nimport experiment_composer')
    source = replace_once(source, '        state=session.state()', '        state=session.state()\n        state[\'composition\']=experiment_composer.summary(session)')
    source = replace_once(source, '            elif name == "rate":' if '            elif name == "rate":' in source else "            elif name == 'rate':", '''            elif name == 'compose_interventions':
                try:
                    if not paused:
                        raise ValueError('Pause o experimento antes de combinar alterações.')
                    result = experiment_composer.apply(session, {k:v for k,v in command.items() if k != 'id'})
                    paused, effective_rate = True, 0.0
                    integration_notice = None
                except (ValueError, TypeError, OSError, KeyError, RuntimeError) as error:
                    emit({'type':'error', 'id':command.get('id'), 'message':str(error)})
                    continue
            elif name == 'rate':''')
    p.write_text(source, encoding='utf8')
    p = TARGET / 'app/laboratory.py'
    source = p.read_text()
    source = replace_once(source, "'load_experiment','pause','resume','reset','set_mass','set_body'", "'load_experiment','pause','resume','reset','set_mass','compose_interventions','set_body'")
    p.write_text(source, encoding='utf8')
    changes = [n for n, h in previous['files_sha256'].items() if sha(TARGET / n) != h]
    assert set(changes) == {'app/worker.py', 'app/laboratory.py'}
    files = {p.relative_to(TARGET).as_posix(): sha(p) for name in ('app', 'data') for p in (TARGET / name).rglob('*') if p.is_file() and '__pycache__' not in p.parts}
    receipt = dict(accepted=True, completed=True, installed=False, native_user_flow_accepted=False,
                   parent=PARENT.relative_to(ROOT).as_posix(), parent_manifest_sha256=sha(PARENT / 'build-manifest.json'),
                   source_sha256={p.relative_to(ROOT).as_posix(): sha(p) for p in (SOURCE / 'experiment_composer.py', Path(__file__))},
                   files_sha256=files, changed_files=changes, added_files=['app/experiment_composer.py'],
                   scope='Atomic composition through existing body-editor physics; no scientific solver or source data changed. UI work follows separately.')
    (TARGET / 'preparation.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    print(json.dumps({k: receipt[k] for k in ('accepted', 'installed', 'changed_files')}))


if __name__ == '__main__':
    main()
