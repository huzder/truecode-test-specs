#!/usr/bin/env python3
"""Build OpenAPI from per-feature API behaviour documents."""
import json
import os
from pathlib import Path

root = Path(__file__).resolve().parents[1]

def schema(value):
    if isinstance(value, dict) and 'type' in value: return value
    if isinstance(value, dict): return {'type': 'object', 'properties': {k: schema(v) for k, v in value.items()}, 'additionalProperties': True}
    if isinstance(value, list): return {'type': 'array', 'items': schema(value[0]) if value else {}}
    if isinstance(value, bool): return {'type': 'boolean'}
    if isinstance(value, int): return {'type': 'integer'}
    if isinstance(value, float): return {'type': 'number'}
    return {'type': 'string'}

paths = {}
tags = []
output = Path(os.environ.get('CONTRACT_OUTPUT_DIR', str(root / '.contract-work')))
for source in sorted(output.glob('*-api-behaviour.json')):
    behaviour = json.loads(source.read_text(encoding='utf-8'))
    endpoint = behaviour['endpoint']; method = endpoint['method'].lower(); path = endpoint['path']; feature = behaviour['feature']
    tags.append({'name': feature, 'description': behaviour.get('title', feature)})
    operation = {'tags': [feature], 'summary': behaviour.get('title', feature), 'description': '\n\n'.join(behaviour.get('rules', [])), 'security': [{'BearerAuth': []}], 'parameters': [], 'responses': {}}
    for name, value in behaviour.get('request', {}).get('path', {}).items(): operation['parameters'].append({'name': name, 'in': 'path', 'required': True, 'schema': schema(value), 'example': value})
    for name, value in behaviour.get('request', {}).get('query', {}).items(): operation['parameters'].append({'name': name, 'in': 'query', 'required': False, 'schema': schema(value), 'example': value})
    if method in {'post', 'put', 'patch'}:
        body = behaviour.get('request', {}).get('body', {})
        operation['requestBody'] = {'required': True, 'description': 'Request contract from feature API behaviour.', 'content': {'application/json': {'schema': schema(body)}}}
    for code, response in behaviour.get('responses', {}).items():
        if isinstance(response, dict) and 'body' in response:
            body = response['body']; description = response.get('description', 'Acceptance response')
        else:
            body = response; description = 'Acceptance response'
        operation['responses'][str(code)] = {'description': description, 'content': {'application/json': {'schema': schema(body), 'examples': {}}}}
    paths.setdefault(path, {})[method] = operation

doc = {'openapi': '3.1.0', 'info': {'title': 'Acceptance API', 'version': 'generated', 'description': 'Generated from per-feature *-api-behaviour.json documents.'}, 'servers': [{'url': '{{baseUrl}}'}], 'tags': tags, 'security': [{'BearerAuth': []}], 'components': {'securitySchemes': {'BearerAuth': {'type': 'http', 'scheme': 'bearer', 'bearerFormat': 'JWT'}}}, 'paths': paths}
out = output / 'openapi.json'
out.write_text(json.dumps(doc, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(f'generated OpenAPI from {len(paths)} feature endpoints')
