"""Build the public, static EQAT workspace from the tracked catalog and UI."""

import json
from shutil import copyfile

from qa_program_builder import FEATURE_LABELS, ROOT, generate, load, requirement_groups, validate_catalog

DESTINATION = ROOT / 'outputs' / 'pages'
ASSETS = ('style.css', 'app.js', 'pages-engine.js')
PUBLIC_PROFILE_FIELDS = ('id', 'display_name', 'scope', 'features', 'photon_energies', 'electron_energies_MeV')


def build():
    validate_catalog()
    tests = load('test_definitions.json')
    rules = load('applicability_rules.json')
    profiles = [{key: p[key] for key in PUBLIC_PROFILE_FIELDS if key in p}
                for p in load('equipment_profiles.json')]
    program = generate(tests=tests, machines=[profiles[0]])
    dynamic_fields = ('requirements', 'reason', 'applicability_status')
    catalog = []
    for test, item in zip(tests, program['machine_programs'][0]['items'], strict=True):
        scope, groups = requirement_groups(test, rules['overrides'].get(test['code'], {}))
        catalog.append({
            'item': {key: value for key, value in item.items() if key not in dynamic_fields},
            'scope': scope,
            'groups': groups,
        })
    data = {
        'labels': FEATURE_LABELS,
        'profiles': profiles,
        'catalog': catalog,
        'program': {key: value for key, value in program.items() if key not in ('machine_programs', 'generated')},
    }
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    for private_marker in ('drive.google.com', 'docs.google.com', 'local_sources/', 'file://'):
        if private_marker in payload.lower():
            raise ValueError(f'Unexpected private source reference: {private_marker}')

    DESTINATION.mkdir(parents=True, exist_ok=True)
    allowed = {*ASSETS, 'index.html', 'workspace-data.json', '.nojekyll'}
    if {entry.name for entry in DESTINATION.iterdir()} - allowed:
        raise ValueError('The Pages output directory contains unexpected files')
    for filename in ASSETS:
        copyfile(ROOT / 'ui' / filename, DESTINATION / filename)
    index = (ROOT / 'ui' / 'index.html').read_text(encoding='utf-8')
    app_script = '  <script src="./app.js" defer></script>'
    if app_script not in index:
        raise ValueError('Cannot find workspace script in index.html')
    index = index.replace(app_script, '  <script src="./pages-engine.js" defer></script>\n' + app_script, 1)
    (DESTINATION / 'index.html').write_text(index, encoding='utf-8')
    (DESTINATION / 'workspace-data.json').write_text(payload, encoding='utf-8')
    (DESTINATION / '.nojekyll').touch()
    return data


if __name__ == '__main__':
    data = build()
    print(f'Pages build: {len(data["catalog"])} tests and {len(data["profiles"])} default profiles')
