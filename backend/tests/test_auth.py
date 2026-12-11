from app.utils.security import create_access_token, decode_access_token, generate_oauth_state


def test_health_check(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "healthy"


def test_me_requires_auth(client):
    resp = client.get("/api/v1/auth/me")
    assert resp.status_code == 401


def test_me_with_valid_token(client, auth_headers):
    resp = client.get("/api/v1/auth/me", headers=auth_headers)
    assert resp.status_code == 200
    body = resp.json()
    assert body["username"] == "octocat"


def test_invalid_token_rejected(client):
    resp = client.get("/api/v1/auth/me", headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


def test_jwt_roundtrip():
    token = create_access_token(user_id=42, username="alice")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "42"
    assert payload["username"] == "alice"


def test_jwt_invalid_returns_none():
    assert decode_access_token("garbage.token.value") is None


def test_oauth_state_is_random():
    s1 = generate_oauth_state()
    s2 = generate_oauth_state()
    assert s1 != s2
    assert len(s1) > 20


def test_github_login_redirects(client):
    resp = client.get("/api/v1/auth/github", follow_redirects=False)
    assert resp.status_code in (302, 307)
    assert "github.com/login/oauth/authorize" in resp.headers["location"]
