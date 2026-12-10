#!/usr/bin/env python3
"""Deterministic fallback for per-feature acceptance scenario documents."""
import json
import os
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
out = Path(os.environ.get('CONTRACT_OUTPUT_DIR', str(root / '.contract-work')))
out.mkdir(parents=True, exist_ok=True)
for path in sorted((root / 'features').glob('*/README.md')):
    text = path.read_text(encoding='utf-8')
    route = re.search(r'`((?:GET|POST|PUT|PATCH|DELETE)\s+[^`]+)`', text)
    if not route: continue
    method, endpoint = route.group(1).split(' ', 1)
    scenarios = []
    rows = re.compile(r'^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$')
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if 'Сценарий' not in line or 'Ожидаемый результат' not in line: continue
        for raw in lines[i + 1:]:
            if not raw.startswith('|'): break
            match = rows.match(raw)
            if not match or set(match.group(2).strip()) <= {'-'}: continue
            cid, name, given, when, then = (x.strip() for x in match.groups())
            status = re.search(r'`([1-5]\d{2})`', then)
            if cid == 'ID': continue
            code = int(status.group(1)) if status else 200
            reasons = re.findall(r'`([a-z][a-z0-9-]+)`', then)
            scenarios.append({'id': cid, 'name': name, 'given': given, 'when': when, 'then': then, 'source': str(path.relative_to(root)), 'request': {'method': method, 'path': endpoint, 'headers': {}, 'query': {}, 'body': {}}, 'expected': {'status': code, 'headers': {'Content-Type': 'application/json'}, 'body': {}, 'assertions': [{'status': code, 'reasons': reasons, 'fields': {}, 'invariants': [then]}]}})
    doc = {'version': 1, 'feature': path.parent.name, 'source': str(path.relative_to(root)), 'endpoint': {'method': method, 'path': endpoint}, 'scenarios': scenarios}
    (out / f'{path.parent.name}-acceptance-scenarios.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('generated per-feature acceptance scenario fallbacks')
