"""Compare rendered programs from the Pages engine and the Python builder."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from build_pages import DESTINATION, build
from qa_program_builder import generate, markdown


def main():
    data = build()
    profiles = list(data['profiles'])
    profiles.extend([
        {'id': 'ct', 'scope': 'ct', 'features': {'sentinel_ct': 'present', 'respiratory_4dct': 'present'}},
        {'id': 'imaging-mixed', 'electron_energies_MeV': [], 'photon_energies': ['6FF'],
         'features': {'linac': 'present', 'xvi': 'absent', 'iviewgt': 'present', 'abc': 'present',
                      'abc_automatic_interface': 'absent', 'sbrt': 'present'}},
        {'id': 'xvi-unknown-mode', 'features': {'linac': 'present', 'xvi': 'present', 'xvi_3d': 'unknown'}},
        {'id': 'fully-equipped', 'features': {key: 'present' for key in data['labels']}},
        {'id': 'sparse', 'features': {'linac': 'present'}},
    ])
    result = subprocess.run(['node', '-e', '''
const fs = require('node:fs');
require('./outputs/pages/pages-engine.js');
const data = JSON.parse(fs.readFileSync('./outputs/pages/workspace-data.json', 'utf8'));
const profiles = JSON.parse(fs.readFileSync(0, 'utf8'));
const outputs = profiles.map((profile) => globalThis.eqatPages.resultForProfile(data, profile));
process.stdout.write(JSON.stringify(outputs));
'''], input=json.dumps(profiles), encoding='utf-8', cwd=ROOT, capture_output=True, check=True)
    for actual, profile in zip(json.loads(result.stdout), profiles, strict=True):
        expected = generate(machines=[profile])
        expected.pop('generated')
        assert actual['program'] == expected, f'Program mismatch for {profile["id"]}'
        assert actual['markdown'] == markdown(expected), f'Report mismatch for {profile["id"]}'
    assert {file.name for file in DESTINATION.iterdir()} == {
        '.nojekyll', 'app.js', 'index.html', 'pages-engine.js', 'style.css', 'workspace-data.json',
    }
    print(f'Pages parity: {len(profiles)} profiles x {len(data["catalog"])} tests and Markdown export')


if __name__ == '__main__':
    main()
