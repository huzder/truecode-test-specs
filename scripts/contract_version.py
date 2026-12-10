#!/usr/bin/env python3
import argparse
import json
import re
from pathlib import Path

def version_tuple(value):
    match = re.search(r'(\d+)\.(\d+)\.(\d+)', value or '')
    return tuple(map(int, match.groups())) if match else (0, 0, 0)

def schema_shape(value):
    if not isinstance(value, dict): return value
    return {k: schema_shape(v) for k, v in value.items() if k not in {'description', 'examples', 'example', 'title'}}

def compare_schema(old, new, label, breaking, minor, patch):
    if not isinstance(old, dict) or not isinstance(new, dict): return
    if old.get('type') != new.get('type') and old.get('type') and new.get('type'):
        breaking.append(f'изменён тип {label}')
        return
    if old.get('type') == 'object' and new.get('type') == 'object':
        old_props, new_props = old.get('properties', {}), new.get('properties', {})
        for name in old_props.keys() - new_props.keys(): breaking.append(f'удалено поле {label}.{name}')
        for name in new_props.keys() - old_props.keys(): minor.append(f'добавлено поле {label}.{name}')
        for name in old_props.keys() & new_props.keys(): compare_schema(old_props[name], new_props[name], f'{label}.{name}', breaking, minor, patch)
        old_required, new_required = set(old.get('required', [])), set(new.get('required', []))
        for name in new_required - old_required: breaking.append(f'поле стало обязательным {label}.{name}')
        for name in old_required - new_required: patch.append(f'поле стало необязательным {label}.{name}')
    if old.get('type') == 'array' and new.get('type') == 'array': compare_schema(old.get('items', {}), new.get('items', {}), f'{label}[]', breaking, minor, patch)

def compare(old, new):
    breaking, minor, patch = [], [], []
    old_paths, new_paths = old.get('paths', {}), new.get('paths', {})
    for path in old_paths.keys() - new_paths.keys(): breaking.append(f'удалён path {path}')
    for path in new_paths.keys() - old_paths.keys(): minor.append(f'добавлен path {path}')
    for path in old_paths.keys() & new_paths.keys():
        old_ops, new_ops = old_paths[path], new_paths[path]
        for method in old_ops.keys() - new_ops.keys(): breaking.append(f'удалена операция {method.upper()} {path}')
        for method in new_ops.keys() - old_ops.keys(): minor.append(f'добавлена операция {method.upper()} {path}')
        for method in old_ops.keys() & new_ops.keys():
            before, after = old_ops[method], new_ops[method]
            old_params = {(p.get('in'), p.get('name')): p for p in before.get('parameters', [])}
            new_params = {(p.get('in'), p.get('name')): p for p in after.get('parameters', [])}
            for key in old_params.keys() - new_params.keys(): breaking.append(f'удалён параметр {method.upper()} {path}: {key[0]}/{key[1]}')
            for key in new_params.keys() - old_params.keys():
                if new_params[key].get('required'): breaking.append(f'добавлен обязательный параметр {method.upper()} {path}: {key[0]}/{key[1]}')
                else: minor.append(f'добавлен необязательный параметр {method.upper()} {path}: {key[0]}/{key[1]}')
            if before.get('requestBody', {}).get('required') and not after.get('requestBody', {}).get('required', False): patch.append(f'ослаблено требование request body {method.upper()} {path}')
            if not before.get('requestBody', {}).get('required', False) and after.get('requestBody', {}).get('required'): breaking.append(f'добавлен обязательный request body {method.upper()} {path}')
            old_body = before.get('requestBody', {}).get('content', {}).get('application/json', {}).get('schema', {})
            new_body = after.get('requestBody', {}).get('content', {}).get('application/json', {}).get('schema', {})
            compare_schema(old_body, new_body, f'request {method.upper()} {path}', breaking, minor, patch)
            old_res, new_res = before.get('responses', {}), after.get('responses', {})
            for code in old_res.keys() - new_res.keys(): breaking.append(f'удалён ответ {code} у {method.upper()} {path}')
            for code in new_res.keys() - old_res.keys(): minor.append(f'добавлен ответ {code} у {method.upper()} {path}')
            for code in old_res.keys() & new_res.keys():
                old_schema = old_res[code].get('content', {}).get('application/json', {}).get('schema', {})
                new_schema = new_res[code].get('content', {}).get('application/json', {}).get('schema', {})
                compare_schema(old_schema, new_schema, f'response {code} {method.upper()} {path}', breaking, minor, patch)
                if schema_shape(old_res[code]) != schema_shape(new_res[code]) and old_schema == new_schema: patch.append(f'изменена схема ответа {code} у {method.upper()} {path}')
    if schema_shape(old.get('components', {})) != schema_shape(new.get('components', {})): patch.append('изменены components')
    if old.get('info', {}).get('description') != new.get('info', {}).get('description'): patch.append('изменено описание API')
    return breaking, minor, patch

parser = argparse.ArgumentParser()
parser.add_argument('--current', required=True)
parser.add_argument('--previous')
parser.add_argument('--latest-tag', default='')
parser.add_argument('--metadata', required=True)
args = parser.parse_args()
current_path = Path(args.current)
current = json.loads(current_path.read_text(encoding='utf-8'))
old = json.loads(Path(args.previous).read_text(encoding='utf-8')) if args.previous and Path(args.previous).exists() else None
latest = version_tuple(args.latest_tag)
if old is None:
    bump, changes = 'major', ['первый опубликованный контракт']
else:
    breaking, minor, patch = compare(old, current)
    bump = 'major' if breaking else 'minor' if minor else 'patch'
    changes = breaking + minor + patch or ['изменений контракта не обнаружено']
major, minor_v, patch_v = latest
if old is None: next_version = (1, 0, 0)
elif bump == 'major': next_version = (major + 1, 0, 0)
elif bump == 'minor': next_version = (major, minor_v + 1, 0)
else: next_version = (major, minor_v, patch_v + 1)
version = '.'.join(map(str, next_version))
current.setdefault('info', {})['version'] = version
current_path.write_text(json.dumps(current, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
metadata = {'version': version, 'tag': f'v{version}', 'previousVersion': args.latest_tag or None, 'bump': bump, 'changes': changes}
Path(args.metadata).write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(metadata, ensure_ascii=False))
