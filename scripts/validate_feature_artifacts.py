#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = Path(os.environ.get('CONTRACT_OUTPUT_DIR', str(root / '.contract-work')))
errors = []
behaviours = sorted(output.glob('*-api-behaviour.json'))
scenarios = sorted(output.glob('*-acceptance-scenarios.json'))
if not behaviours: errors.append('no *-api-behaviour.json files')
if not scenarios: errors.append('no *-acceptance-scenarios.json files')
for path in behaviours:
    try: data = json.loads(path.read_text(encoding='utf-8'))
    except Exception as e: errors.append(f'{path.name}: invalid JSON: {e}'); continue
    for key in ('feature', 'endpoint', 'request', 'responses', 'rules'):
        if key not in data: errors.append(f'{path.name}: missing {key}')
    if not data.get('endpoint', {}).get('method') or not data.get('endpoint', {}).get('path'): errors.append(f'{path.name}: endpoint method/path is required')
    if not isinstance(data.get('responses'), dict) or not data['responses']: errors.append(f'{path.name}: responses must be non-empty object')
for path in scenarios:
    try: data = json.loads(path.read_text(encoding='utf-8'))
    except Exception as e: errors.append(f'{path.name}: invalid JSON: {e}'); continue
    for i, case in enumerate(data.get('scenarios', []), 1):
        for key in ('id', 'given', 'when', 'then', 'request', 'expected'):
            if key not in case: errors.append(f'{path.name} case {i}: missing {key}')
        if not isinstance(case.get('expected', {}).get('status'), int): errors.append(f'{path.name} case {i}: expected.status must be integer')
if errors:
    print('\n'.join(errors), file=sys.stderr); sys.exit(1)
print(f'validated {len(behaviours)} behaviour files and {len(scenarios)} scenario files')
