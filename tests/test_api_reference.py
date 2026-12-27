"""Verify the maintained reference against the implemented local API."""
import importlib
import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[1]


def test_spec_and_navigation():
    spec = json.loads((ROOT / 'api-reference/openapi.json').read_text())
    validate(spec)
    assert 'security' not in spec
    assert 'webhooks' not in spec
    config = json.loads((ROOT / 'docs.json').read_text())
    api = next(tab for tab in config['navigation']['tabs'] if tab['tab'] == 'API reference')
    documented = set()
    for group in api['groups']:
        for page in group['pages']:
            content = (ROOT / f'{page}.mdx').read_text()
            for line in content.splitlines():
                if line.startswith('openapi:'):
                    method, path = line.split("'", 2)[1].split(' ', 1)
                    assert method.lower() in spec['paths'][path]
                    documented.add((method.lower(), path))
    assert documented == {(method, path) for path, methods in spec['paths'].items() for method in methods}


def test_reference_matches_routes_and_success_responses(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.syspath_prepend(str(ROOT / 'src'))
    module = importlib.import_module('deepcore.api.main')
    spec = json.loads((ROOT / 'api-reference/openapi.json').read_text())
    actual = {(method.lower(), route.path) for route in module.app.routes
              if route.path in module.app.openapi()['paths'] for method in route.methods}
    expected = {(method, path) for path, methods in spec['paths'].items() for method in methods}
    assert actual == expected

    try:
        event = spec['paths']['/events']['post']['requestBody']['content']['application/json']['example']
        calls = [('get', '/health', module.health),
                 ('post', '/events', lambda: module.add_event(event)),
                 ('get', '/state', module.get_state),
                 ('get', '/state/hash', module.get_state_hash),
                 ('post', '/replay', module.replay)]
        for method, path, call in calls:
            schema = spec['paths'][path][method]['responses']['200']['content']['application/json']['schema']
            Draft202012Validator({'components': spec['components'], **schema}).validate(call())
        assert module.get_state() == {'example': {'updated': {'value': 1}}}
        assert module.replay() == module.get_state()
    finally:
        module.store.conn.close()
        sys.modules.pop('deepcore.api.main', None)
