#!/usr/bin/env python3
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]
output = Path(os.environ.get('CONTRACT_OUTPUT_DIR', str(root / '.contract-work')))
openapi = json.loads((output / 'openapi.json').read_text(encoding='utf-8'))
scenarios = [json.loads(path.read_text(encoding='utf-8')) for path in sorted(output.glob('*-acceptance-scenarios.json'))]
folders = []
for feature in scenarios:
    items = []
    for case in feature.get('scenarios', []):
        expected = case['expected']; request_data = case['request']
        operation = openapi['paths'][request_data['path']][request_data['method'].lower()]
        docs = f"# {case['id']} — {case['name']}\n\n## Given\n{case['given']}\n\n## When\n{case['when']}\n\n## Then\n{case['then']}\n\nИсточник: `{case['source']}`"
        request = {'method': request_data['method'], 'header': [{'key': 'X-Acceptance-Scenario', 'value': case['id']}] + [{'key': k, 'value': str(v)} for k, v in request_data.get('headers', {}).items()], 'url': {'raw': '{{baseUrl}}' + request_data['path'], 'host': ['{{baseUrl}}'], 'path': request_data['path'].lstrip('/').split('/')}, 'description': docs + f"\n\nOpenAPI operation: {operation.get('summary', '')}"}
        if request_data.get('query'): request['url']['query'] = [{'key': k, 'value': str(v)} for k, v in request_data['query'].items()]
        if request_data.get('body') is not None: request['body'] = {'mode': 'raw', 'raw': json.dumps(request_data['body'], ensure_ascii=False, indent=2), 'options': {'raw': {'language': 'json'}}}
        tests = [f"pm.test('acceptance status: {case['id']}', function () {{", f"  pm.expect(pm.response.code).to.eql({expected['status']});", '});']
        for assertion in expected.get('assertions', []):
            if isinstance(assertion, dict):
                for reason in assertion.get('reasons', []): tests.append(f"pm.test('reason {reason}', function () {{ pm.expect(pm.response.json().reason).to.eql({json.dumps(reason)}); }});")
                for field, value in assertion.get('fields', {}).items(): tests.append(f"pm.test('field {field}', function () {{ pm.expect(pm.response.json()[{json.dumps(field)}]).to.eql({json.dumps(value, ensure_ascii=False)}); }});")
        items.append({'name': f"{case['id']}: {case['name']}", 'request': request, 'event': [{'listen': 'test', 'script': {'type': 'text/javascript', 'exec': tests}}], 'response': [{'name': f"Expected response — {case['id']}", 'originalRequest': request, 'status': 'Acceptance expectation', 'code': expected['status'], '_postman_previewlanguage': 'json', 'header': [{'key': 'Content-Type', 'value': 'application/json'}], 'body': json.dumps(expected.get('body', {}), ensure_ascii=False, indent=2)}]})
    folders.append({'name': feature['feature'], 'description': f"Generated from {feature['source']}", 'item': items})

collection = {'info': {'name': 'Acceptance tests (generated)', 'description': 'Generated from openapi.json and per-feature acceptance scenarios.', 'schema': 'https://schema.getpostman.com/json/collection/v2.1.0/collection.json'}, 'auth': {'type': 'bearer', 'bearer': [{'key': 'token', 'value': '{{jwt}}', 'type': 'string'}]}, 'variable': [{'key': 'baseUrl', 'value': 'http://localhost:8080'}, {'key': 'jwt', 'value': ''}], 'item': folders}
out = output / 'acceptance.postman_collection.json'
out.write_text(json.dumps(collection, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f"generated {sum(len(x['item']) for x in folders)} requests in {len(folders)} feature folders")
