"""Run focused UI mutants in temporary copies; never edit protected tests."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
MUTANTS = [
    ('retain-draft', 'frontend/app.js', '    draft={};', '    draft=draft;'),
    ('lose-results', 'frontend/app.js', '    draft={};', '    draft={};session=null;'),
    ('omit-focus', 'frontend/app.js', '    app.querySelector(\'[name="city"]\').focus();', '    // focus omitted'),
    ('retain-errors', 'frontend/app.js', '    renderForm();\n    app.querySelector', '    renderForm(errors);\n    app.querySelector'),
    ('submit-instead-of-clear', 'frontend/app.js', "'Очистить форму',{type:'button'", "'Очистить форму',{type:'submit'"),
    ('retain-visa', 'frontend/app.js', '    draft={};', '    draft={visa_free:true};'),
    ('invisible-caption', 'frontend/styles.css', 'margin-top:12px;color:var(--accent)', 'margin-top:12px;color:#fff'),
]


def main():
    results = []
    with tempfile.TemporaryDirectory(prefix='lab12-mutants-') as temporary:
        work = Path(temporary)
        for folder in ['src', 'frontend']:
            shutil.copytree(ROOT / folder, work / folder)
        shutil.copy2(ROOT / 'tests/acceptance/reset-form.cjs', work / 'reset-form.cjs')
        environment = {**os.environ, 'PYTHON': str(ROOT / '.venv/bin/python'),
                       'NODE_PATH': str((ROOT / 'node_modules').resolve())}
        for name, filename, before, after in MUTANTS:
            source = (ROOT / filename).read_text()
            assert source.count(before) == 1, name
            target = work / filename
            target.write_text(source.replace(before, after))
            try:
                run = subprocess.run(['node', 'reset-form.cjs'], cwd=work,
                                     env=environment, capture_output=True, text=True, timeout=45)
                cases = json.loads(run.stdout)
                failed = [case['name'] for case in cases['cases'] if case['status'] == 'FAIL']
                results.append({'mutant': name, 'exit_code': run.returncode,
                                'killed': run.returncode == 1 and bool(failed), 'failed_cases': failed})
            finally:
                target.write_text(source)
    evidence = {'source_sha': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
                'results': results, 'killed': sum(row['killed'] for row in results),
                'total': len(results)}
    (ROOT / 'lab/lab12/mutations.json').write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps(evidence, ensure_ascii=False, indent=2))
    return 0 if evidence['killed'] == evidence['total'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
