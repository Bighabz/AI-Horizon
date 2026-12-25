import asyncio
import json

from fastapi.testclient import TestClient

from src.api import main as api


def test_evidence_error_does_not_return_provider_details(monkeypatch):
    monkeypatch.setattr(api, 'client', object())
    monkeypatch.setattr(api, 'EVIDENCE_STORE_NAME', 'fileSearchStores/test')

    def fail(*args, **kwargs):
        raise RuntimeError('private-provider-connection-detail')

    monkeypatch.setattr(api, 'call_with_retry', fail)
    response = asyncio.run(api.get_evidence.__wrapped__(None, 'TEST-TASK'))
    assert response['evidence'] == []
    assert 'error' in response
    assert 'private-provider-connection-detail' not in json.dumps(response)


def test_evidence_route_is_rate_limited(monkeypatch):
    """Each call can cost a paid model request, so one visitor cannot repeat it without end."""
    monkeypatch.setattr(api, 'client', None)
    api.limiter.reset()
    browser = TestClient(api.app, raise_server_exceptions=False)
    codes = [browser.get('/api/evidence/TEST-TASK').status_code for _ in range(21)]
    api.limiter.reset()
    assert codes[:20] == [500] * 20
    assert codes[20] == 429
