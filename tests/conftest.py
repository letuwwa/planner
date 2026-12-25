import re

import pytest

from planner import create_app

PASSWORD = "correct horse battery"


@pytest.fixture
def app(tmp_path):
    app = create_app({"TESTING": True, "DATA_DIR": str(tmp_path)})
    yield app
    app.extensions["vault"].lock()


@pytest.fixture
def vault(app):
    return app.extensions["vault"]


@pytest.fixture
def client(app):
    return app.test_client()


def submit(client, page, url=None, **data):
    """Post a form with the CSRF token of the page it is on."""
    html = client.get(page).text
    token = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', html)[1]
    data = {"csrf_token": token, **data}
    return client.post(url or page, data=data)


@pytest.fixture
def unlocked(client):
    response = submit(client, "/setup", password=PASSWORD, confirm=PASSWORD)
    assert response.status_code == 302
    return client
