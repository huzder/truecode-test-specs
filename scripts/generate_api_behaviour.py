#!/usr/bin/env python3
"""Deterministic fallback for feature API behaviour documents."""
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
    title = next((x[2:].strip() for x in text.splitlines() if x.startswith('# ')), path.parent.name)
    body = {'type': 'object', 'properties': {}}
    for field, field_type in re.findall(r'`([A-Za-z][A-Za-z0-9_]*)`\s*\(`([^`]+)`', text):
        kind = 'integer' if any(x in field_type.lower() for x in ('int', 'long', 'number')) else 'string'
        body['properties'][field] = {'type': kind}
    statuses = sorted(set(re.findall(r'`([1-5]\d{2})`', text))) or ['200']
    responses = {code: {'description': 'Acceptance result from the feature contract.', 'body': {'type': 'object', 'properties': {}}} for code in statuses}
    doc = {'version': 1, 'feature': path.parent.name, 'title': title, 'source': str(path.relative_to(root)), 'endpoint': {'method': method, 'path': endpoint}, 'request': {'headers': {}, 'query': {}, 'path': {}, 'body': body}, 'responses': responses, 'rules': [line[2:].strip() for line in text.splitlines() if line.startswith('- ')][:80]}
    (out / f'{path.parent.name}-api-behaviour.json').write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print('generated feature API behaviour fallbacks')
