#!/usr/bin/env python3
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = json.loads((root / 'artifacts' / 'acceptance-cases.json').read_text(encoding='utf-8'))['cases']
routes = {}
for path in sorted((root / 'features').glob('*/README.md')):
    match = re.search(r'`((?:GET|POST|PUT|PATCH|DELETE)\s+[^`]+)`', path.read_text(encoding='utf-8'))
    if match:
        routes[str(path.relative_to(root))] = match.group(1).split(' ', 1)
items = []
for case in cases:
    method, route = routes[case['source']]
    status = re.search(r'`(\d{3})`', case['then'])
    expected = status.group(1) if status else '200'
    items.append({
        'name': f"{case['id']}: {case['name']}",
        'request': {'method': method, 'header': [{'key': 'Authorization', 'value': 'Bearer {{jwt}}'}, {'key': 'X-Acceptance-Scenario', 'value': case['id']}], 'url': {'raw': '{{baseUrl}}' + route, 'host': ['{{baseUrl}}'], 'path': route.lstrip('/').split('/')}},
        'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': [f"pm.test('status for {case['id']}', function () {{", f'  pm.expect(pm.response.code).to.eql({expected});', '});']}}],
        'description': f"Given: {case['given']}\nWhen: {case['when']}\nThen: {case['then']}"
    })
out = root / 'artifacts' / 'acceptance.postman_collection.json'
out.write_text(json.dumps({'info': {'name': 'Acceptance tests (generated)', 'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'}, 'variable': [{'key': 'baseUrl', 'value': 'http://localhost:8080'}, {'key': 'jwt', 'value': ''}], 'item': items}, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'generated {len(items)} Postman requests')
