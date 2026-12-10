#!/usr/bin/env python3
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = json.loads((root / 'artifacts' / 'acceptance-cases.json').read_text(encoding='utf-8'))['cases']
features = {}
for path in sorted((root / 'features').glob('*/README.md')):
    text = path.read_text(encoding='utf-8')
    route = re.search(r'`((?:GET|POST|PUT|PATCH|DELETE)\s+[^`]+)`', text)
    title = next((line[2:].strip() for line in text.splitlines() if line.startswith('# ')), path.parent.name)
    if route:
        method, url = route.group(1).split(' ', 1)
        features[str(path.relative_to(root))] = {'name': title, 'method': method, 'route': url, 'description': text[:4000]}

folders = {}
for case in cases:
    feature = features[case['source']]
    folder = folders.setdefault(case['source'], {'name': feature['name'], 'description': feature['description'], 'item': []})
    status = re.search(r'`(\d{3})`', case['then'])
    expected = int(status.group(1)) if status else 200
    docs = f"# {case['id']} — {case['name']}\n\n## Given\n{case['given']}\n\n## When\n{case['when']}\n\n## Then\n{case['then']}\n\nИсточник: `{case['source']}`"
    request = {'method': feature['method'], 'header': [{'key': 'X-Acceptance-Scenario', 'value': case['id']}], 'url': {'raw': '{{baseUrl}}' + feature['route'], 'host': ['{{baseUrl}}'], 'path': feature['route'].lstrip('/').split('/')}, 'description': docs}
    folder['item'].append({'name': f"{case['id']}: {case['name']}", 'request': request, 'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': [f"pm.test('acceptance status: {case['id']}', function () {{", f'  pm.expect(pm.response.code).to.eql({expected});', '});']}}], 'response': [{'name': f"Expected result — {case['id']}", 'originalRequest': request, 'status': 'Acceptance expectation', 'code': expected, '_postman_previewlanguage': 'json', 'header': [{'key': 'Content-Type', 'value': 'application/json'}], 'body': json.dumps({'acceptanceCase': case['id'], 'expected': case['then']}, ensure_ascii=False, indent=2)}]})

collection = {'info': {'name': 'Acceptance tests (generated)', 'description': 'Generated from acceptance-cases.json. Each folder is a feature; each request is an acceptance scenario.', 'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'}, 'auth': {'type': 'bearer', 'bearer': [{'key': 'token', 'value': '{{jwt}}', 'type': 'string'}]}, 'variable': [{'key': 'baseUrl', 'value': 'http://localhost:8080'}, {'key': 'jwt', 'value': ''}], 'item': [{'name': folder['name'], 'description': folder['description'], 'item': folder['item']} for folder in folders.values()]}
out = root / 'artifacts' / 'acceptance.postman_collection.json'
out.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f"generated {sum(len(folder['item']) for folder in folders.values())} requests in {len(folders)} feature folders")
