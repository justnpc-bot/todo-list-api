def test_register_returns_access_and_refresh_tokens(testclient, register_user):
    response = register_user()

    assert response.status_code == 201
    body = response.json()
    assert isinstance(body["token"], str) and body["token"]
    assert isinstance(body["refresh_token"], str) and body["refresh_token"]


def test_register_rejects_invalid_email(testclient):
    response = testclient.post(
        "/register",
        json={"name": "Test User", "email": "not-an-email", "password": "password123"},
    )

    assert response.status_code == 422


def test_register_requires_name_email_and_password(testclient):
    response = testclient.post("/register", json={"email": "user@example.com"})

    assert response.status_code == 422


def test_register_rejects_duplicate_email(testclient, register_user):
    email = "duplicate@example.com"
    first = register_user(email=email)
    duplicate = register_user(email=email)

    assert first.status_code == 201
    assert duplicate.status_code == 409


def test_login_returns_access_and_refresh_tokens(testclient, register_user):
    email = "login@example.com"
    password = "Strong-password-123"
    registration = register_user(email=email, password=password)
    login = testclient.post("/login", json={"email": email, "password": password})

    assert registration.status_code == 201
    assert login.status_code == 200
    body = login.json()
    assert isinstance(body["token"], str) and body["token"]
    assert isinstance(body["refresh_token"], str) and body["refresh_token"]


def test_login_rejects_invalid_password(testclient, register_user):
    email = "wrong-password@example.com"
    registration = register_user(email=email)
    response = testclient.post(
        "/login", json={"email": email, "password": "incorrect-password"}
    )

    assert registration.status_code == 201
    assert response.status_code == 401


def test_login_rejects_unknown_email(testclient):
    response = testclient.post(
        "/login",
        json={"email": "unknown@example.com", "password": "Strong-password-123"},
    )

    assert response.status_code == 401


def test_refresh_rotates_tokens(testclient, register_user):
    registration = register_user()
    assert registration.status_code == 201
    original = registration.json()

    refreshed = testclient.post(
        "/refresh", json={"refresh_token": original["refresh_token"]}
    )

    assert refreshed.status_code == 200
    updated = refreshed.json()
    assert updated["token"] != original["token"]
    assert updated["refresh_token"] != original["refresh_token"]


def test_refresh_rejects_invalid_token(testclient):
    response = testclient.post("/refresh", json={"refresh_token": "invalid"})

    assert response.status_code == 401


def test_login_rate_limit_blocks_sixth_failed_attempt(testclient):
    responses = [
        testclient.post(
            "/login",
            json={"email": "rate-limit@example.com", "password": "incorrect"},
        )
        for _ in range(6)
    ]

    assert [response.status_code for response in responses[:5]] == [401] * 5
    assert responses[5].status_code == 429
