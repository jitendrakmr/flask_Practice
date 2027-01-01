import pytest
from unittest.mock import MagicMock
import app as app_module

@pytest.fixture
def client(monkeypatch):
    app_module.app.config.update(TESTING=True)
    return app_module.app.test_client()

def test_home_page_renders(client, monkeypatch):
    monkeypatch.setattr(app_module.mongo.db.students, 'find', lambda: [])
    response = client.get('/')
    assert response.status_code == 200
    assert b'Student Registration' in response.data

def test_add_student_form_get(client):
    response = client.get('/add')
    assert response.status_code == 200
    assert b'Add Student' in response.data

def test_add_student_post_inserts_and_redirects(client, monkeypatch):
    insert = MagicMock()
    monkeypatch.setattr(app_module.mongo.db.students, 'insert_one', insert)
    response = client.post('/add', data={'name':'Asha','email':'asha@example.com','course':'Python'})
    assert response.status_code == 302
    insert.assert_called_once_with({'name':'Asha','email':'asha@example.com','course':'Python'})

def test_health_success(client, monkeypatch):
    ping = MagicMock(return_value={'ok': 1})
    monkeypatch.setattr(app_module.mongo.cx.admin, 'command', ping)
    response = client.get('/health')
    assert response.status_code == 200
    assert response.get_json()['status'] == 'healthy'

def test_health_failure_returns_503(client, monkeypatch):
    def fail(_):
        raise RuntimeError('database unavailable')
    monkeypatch.setattr(app_module.mongo.cx.admin, 'command', fail)
    response = client.get('/health')
    assert response.status_code == 503
    assert response.get_json()['status'] == 'unhealthy'

def test_update_invalid_id_returns_400(client):
    assert client.get('/update/not-an-object-id').status_code == 400

def test_delete_invalid_id_returns_400(client):
    assert client.get('/delete/not-an-object-id').status_code == 400
