#!/usr/bin/env python3
"""Generate OpenAPI 3.1 with concrete request/response contracts per case."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
cases = json.loads((root / 'artifacts' / 'acceptance-cases.json').read_text(encoding='utf-8'))['cases']

def schema(value):
    if isinstance(value, dict):
        return {'type': 'object', 'properties': {k: schema(v) for k, v in value.items()}, 'additionalProperties': True}
    if isinstance(value, list):
        return {'type': 'array', 'items': schema(value[0]) if value else {}}
    if isinstance(value, bool): return {'type': 'boolean'}
    if isinstance(value, int): return {'type': 'integer'}
    if isinstance(value, float): return {'type': 'number'}
    if value is None: return {'type': ['null', 'object']}
    return {'type': 'string'}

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
    feature_cases = [c for c in cases if c['source'] == source]
    operation = paths.setdefault(feature['route'], {}).setdefault(feature['method'], {'tags': [feature['title']], 'summary': feature['title'], 'description': feature['description'], 'security': [{'BearerAuth': []}], 'parameters': [], 'responses': {}})
    for part in re.findall(r'{([^}]+)}', feature['route']):
        operation['parameters'].append({'name': part, 'in': 'path', 'required': True, 'schema': {'type': 'integer'}, 'description': f'Параметр из acceptance-кейсов: `{part}`.'})
    for case in feature_cases:
        request = case['request']; expected = case['expected']
        for name, value in request.get('query', {}).items():
            if not any(p.get('name') == name and p.get('in') == 'query' for p in operation['parameters']):
                operation['parameters'].append({'name': name, 'in': 'query', 'required': False, 'schema': schema(value), 'example': value})
        for status in [str(expected['status'])]:
            response = operation['responses'].setdefault(status, {'description': f'Критерии приёмки: {case["name"]}', 'headers': {k: {'schema': schema(v), 'example': v} for k, v in expected.get('headers', {}).items()}, 'content': {'application/json': {'schema': schema(expected.get('body')), 'examples': {}}}})
            response['content']['application/json']['examples'][case['id']] = {'summary': case['name'], 'description': f"Given: {case['given']}\nWhen: {case['when']}\nThen: {case['then']}\nAssertions: {json.dumps(expected.get('assertions', []), ensure_ascii=False)}", 'value': expected.get('body')}
    if feature['method'] in {'post', 'put', 'patch'}:
        examples = {c['id']: {'summary': c['name'], 'description': f"Given: {c['given']}\nWhen: {c['when']}", 'value': c['request'].get('body')} for c in feature_cases}
        first_body = next((c['request'].get('body') for c in feature_cases if c['request'].get('body') is not None), {})
        operation['requestBody'] = {'required': True, 'description': 'Тело запроса и примеры взяты из acceptance-cases.json.', 'content': {'application/json': {'schema': schema(first_body), 'examples': examples}}}

doc = {'openapi': '3.1.0', 'info': {'title': 'Acceptance API', 'version': 'generated', 'description': 'Сгенерировано из требований и acceptance-cases.json. Примеры и проверки соответствуют каждому сценарию.'}, 'servers': [{'url': '{{baseUrl}}'}], 'tags': [{'name': f['title'], 'description': f['description']} for f in features.values()], 'security': [{'BearerAuth': []}], 'components': {'securitySchemes': {'BearerAuth': {'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT'}}}, 'paths': paths}
out = root / 'artifacts' / 'openapi.json'
out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'generated OpenAPI documentation: {len(paths)} paths')
