#!/usr/bin/env python3
"""Generate OpenAPI 3.1 documentation from acceptance cases and feature specs."""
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
        features[str(path.relative_to(root))] = {'title': title, 'method': method.lower(), 'route': url, 'description': text[:4000]}

paths = {}
for source, feature in features.items():
    operation = paths.setdefault(feature['route'], {}).setdefault(feature['method'], {'tags': [feature['title']], 'summary': feature['title'], 'description': feature['description'], 'security': [{'BearerAuth': []}], 'parameters': [], 'responses': {}})
    for part in re.findall(r'{([^}]+)}', feature['route']):
        if not any(p.get('name') == part for p in operation['parameters']):
            operation['parameters'].append({'name': part, 'in': 'path', 'required': True, 'schema': {'type': 'integer'}, 'description': f'Идентификатор ресурса `{part}`.'})
    for case in (c for c in cases if c['source'] == source):
        status = re.search(r'`(\d{3})`', case['then'])
        code = status.group(1) if status else '200'
        example = {'id': case['id'], 'name': case['name'], 'given': case['given'], 'when': case['when'], 'then': case['then']}
        response = operation['responses'].setdefault(code, {'description': f'Критерии приёмки: {case["name"]}', 'content': {'application/json': {'examples': {}}}})
        response['content']['application/json']['examples'][case['id']] = {'summary': case['name'], 'description': f"Given: {case['given']}\nWhen: {case['when']}\nThen: {case['then']}", 'value': example}
    if feature['method'] in {'post', 'put', 'patch'}:
        operation['requestBody'] = {'required': True, 'description': 'Тело запроса определяется контрактом фичи и проверяется сценариями приёмки.', 'content': {'application/json': {'schema': {'type': 'object'}, 'examples': {c['id']: {'summary': c['name'], 'description': c['when'], 'value': {'acceptanceCase': c['id']}} for c in cases if c['source'] == source}}}}

doc = {'openapi': '3.1.0', 'info': {'title': 'Acceptance API', 'version': 'generated', 'description': 'Документация сгенерирована из требований и acceptance-cases.json.'}, 'servers': [{'url': '{{baseUrl}}'}], 'tags': [{'name': f['title'], 'description': f['description']} for f in features.values()], 'security': [{'BearerAuth': []}], 'components': {'securitySchemes': {'BearerAuth': {'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT'}}}, 'paths': paths}
out = root / 'artifacts' / 'openapi.json'
out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'generated OpenAPI documentation: {len(paths)} paths')
