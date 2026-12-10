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
    expected = case['expected']
    docs = f"# {case['id']} — {case['name']}\n\n## Given\n{case['given']}\n\n## When\n{case['when']}\n\n## Then\n{case['then']}\n\nИсточник: `{case['source']}`"
    request_data = case['request']
    request = {'method': request_data['method'], 'header': [{'key': 'X-Acceptance-Scenario', 'value': case['id']}] + [{'key': k, 'value': str(v)} for k, v in request_data['headers'].items()], 'url': {'raw': '{{baseUrl}}' + request_data['path'], 'host': ['{{baseUrl}}'], 'path': request_data['path'].lstrip('/').split('/')}, 'description': docs}
    if request_data['body'] is not None:
        request['body'] = {'mode': 'raw', 'raw': json.dumps(request_data['body'], ensure_ascii=False, indent=2), 'options': {'raw': {'language': 'json'}}}
    tests = [f"pm.test('acceptance status: {case['id']}', function () {{", f"  pm.expect(pm.response.code).to.eql({expected['status']});", '});']
    for assertion in expected['assertions']:
        if isinstance(assertion, dict):
            for reason in assertion.get('reasons', []): tests.append(f"pm.test('reason {reason}', function () {{ pm.expect(pm.response.json().reason).to.eql({json.dumps(reason)}); }});")
            for field, value in assertion.get('fields', {}).items(): tests.append(f"pm.test('field {field}', function () {{ pm.expect(pm.response.json()[{json.dumps(field)}]).to.eql({json.dumps(value, ensure_ascii=False)}); }});")
    folder['item'].append({'name': f"{case['id']}: {case['name']}", 'request': request, 'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': tests}}], 'response': [{'name': f"Expected result — {case['id']}", 'originalRequest': request, 'status': 'Acceptance expectation', 'code': expected['status'], '_postman_previewlanguage': 'json', 'header': [{'key': 'Content-Type', 'value': 'application/json'}], 'body': json.dumps(expected['body'], ensure_ascii=False, indent=2)}]})

collection = {'info': {'name': 'Acceptance tests (generated)', 'description': 'Generated from acceptance-cases.json. Each folder is a feature; each request is an acceptance scenario.', 'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'}, 'auth': {'type': 'bearer', 'bearer': [{'key': 'token', 'value': '{{jwt}}', 'type': 'string'}]}, 'variable': [{'key': 'baseUrl', 'value': 'http://localhost:8080'}, {'key': 'jwt', 'value': ''}], 'item': [{'name': folder['name'], 'description': folder['description'], 'item': folder['item']} for folder in folders.values()]}
out = root / 'artifacts' / 'acceptance.postman_collection.json'
out.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f"generated {sum(len(folder['item']) for folder in folders.values())} requests in {len(folders)} feature folders")
