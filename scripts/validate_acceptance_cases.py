#!/usr/bin/env python3
import json
import sys
from pathlib import Path

data = json.loads(Path('artifacts/acceptance-cases.json').read_text(encoding='utf-8'))
required = {'id', 'name', 'given', 'when', 'then', 'source', 'request', 'expected'}
errors = []
for i, case in enumerate(data.get('cases', []), 1):
    missing = required - set(case)
    if missing:
        errors.append(f'case {i} ({case.get("id", "?")}): missing {sorted(missing)}')
        continue
    for key in ('method', 'path', 'headers', 'query', 'body'):
        if key not in case['request']: errors.append(f'{case["id"]}.request.{key} is required')
    for key in ('status', 'headers', 'body', 'assertions'):
        if key not in case['expected']: errors.append(f'{case["id"]}.expected.{key} is required')
    if not isinstance(case['expected'].get('status'), int): errors.append(f'{case["id"]}.expected.status must be an integer')
if errors:
    print('\n'.join(errors), file=sys.stderr)
    sys.exit(1)
print(f'validated {len(data.get("cases", []))} acceptance cases with request and expected response data')
