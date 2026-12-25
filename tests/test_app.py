from .conftest import PASSWORD, submit


def test_first_visit_goes_to_setup(client):
    assert client.get("/").location == "/setup"
    assert client.get("/unlock").location == "/setup"


def test_setup_validation(client, vault):
    page = submit(client, "/setup", password="short", confirm="short")
    assert "at least 8 characters" in page.text
    page = submit(client, "/setup", password=PASSWORD, confirm="different")
    assert "match" in page.text
    assert not vault.exists


def test_setup_lock_unlock(unlocked):
    home = unlocked.get("/")
    assert "Your goals" in home.text
    assert "<Button" not in home.text and "<Flashes" not in home.text
    assert home.headers["Cache-Control"] == "no-store"

    assert submit(unlocked, "/", "/lock").location == "/unlock"
    assert unlocked.get("/").location == "/unlock"

    wrong = submit(unlocked, "/unlock", password="nope")
    assert wrong.status_code == 401
    assert "Wrong password" in wrong.text

    assert submit(unlocked, "/unlock", password=PASSWORD).location == "/"
    assert unlocked.get("/").status_code == 200


def test_another_browser_needs_the_password(app, unlocked):
    other = app.test_client()
    assert other.get("/").location == "/unlock"
    assert submit(other, "/unlock", password=PASSWORD).location == "/"
    assert other.get("/").status_code == 200
    assert unlocked.get("/").status_code == 200


def test_locked_htmx_request_redirects_whole_page(client):
    response = client.get("/", headers={"HX-Request": "true"})
    assert response.headers["HX-Redirect"] == "/setup"


def test_missing_csrf_token_is_rejected(unlocked):
    assert unlocked.post("/lock").location == "/"
    assert unlocked.get("/").status_code == 200  # still unlocked


def test_untrusted_host_is_rejected(client):
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400


def test_heartbeat(unlocked, app, vault):
    app.config["WTF_CSRF_ENABLED"] = False
    assert unlocked.post("/heartbeat").status_code == 204
    vault.lock()
    assert unlocked.post("/heartbeat").status_code == 401
