def test_create_todo_requires_authentication(testclient):
    response = testclient.post(
        "/todos", json={"title": "Buy groceries", "description": "Milk and eggs"}
    )

    assert response.status_code == 401


def test_create_todo_returns_created_item(testclient, authenticated_headers):
    response = testclient.post(
        "/todos",
        headers=authenticated_headers(),
        json={"title": "Buy groceries", "description": "Milk and eggs"},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["id"] is not None
    assert body["title"] == "Buy groceries"
    assert body["description"] == "Milk and eggs"


def test_create_todo_validates_required_fields(testclient, authenticated_headers):
    response = testclient.post(
        "/todos",
        headers=authenticated_headers(),
        json={"description": "Missing title"},
    )

    assert response.status_code == 422


def test_create_todo_rejects_empty_title(testclient, authenticated_headers):
    response = testclient.post(
        "/todos",
        headers=authenticated_headers(),
        json={"title": " ", "description": "Description"},
    )

    assert response.status_code == 422


def test_list_todos_requires_authentication(testclient):
    assert testclient.get("/todos").status_code == 401


def test_list_todos_rejects_invalid_token(testclient):
    response = testclient.get(
        "/todos", headers={"Authorization": "Bearer invalid-token"}
    )

    assert response.status_code == 401


def test_list_todos_returns_paginated_result(testclient, authenticated_headers):
    headers = authenticated_headers()
    for number in range(3):
        created = testclient.post(
            "/todos",
            headers=headers,
            json={"title": f"Task {number}", "description": f"Description {number}"},
        )
        assert created.status_code == 201

    first_page = testclient.get("/todos?page=1&limit=2", headers=headers)
    second_page = testclient.get("/todos?page=2&limit=2", headers=headers)

    assert first_page.status_code == 200
    first = first_page.json()
    assert set(first) >= {"data", "page", "limit", "total"}
    assert first["page"] == 1
    assert first["limit"] == 2
    assert first["total"] == 3
    assert len(first["data"]) == 2
    assert second_page.status_code == 200
    assert second_page.json()["page"] == 2
    assert len(second_page.json()["data"]) == 1


def test_list_todos_validates_pagination(testclient, authenticated_headers):
    response = testclient.get(
        "/todos?page=0&limit=0", headers=authenticated_headers()
    )

    assert response.status_code == 422


def test_list_todos_only_returns_current_users_items(
    testclient, authenticated_headers, register_user
):
    first_user_headers = authenticated_headers()
    created = testclient.post(
        "/todos",
        headers=first_user_headers,
        json={"title": "Private task", "description": "Belongs to first user"},
    )
    assert created.status_code == 201

    second_registration = register_user()
    assert second_registration.status_code == 201
    second_user_headers = {
        "Authorization": f"Bearer {second_registration.json()['token']}"
    }
    response = testclient.get("/todos", headers=second_user_headers)

    assert response.status_code == 200
    assert response.json()["data"] == []


def test_update_todo_requires_authentication(testclient):
    response = testclient.put(
        "/todos/1", json={"title": "Updated", "description": "Updated description"}
    )

    assert response.status_code == 401


def test_update_todo_returns_updated_item(testclient, authenticated_headers):
    headers = authenticated_headers()
    created = testclient.post(
        "/todos",
        headers=headers,
        json={"title": "Original", "description": "Original description"},
    )
    assert created.status_code == 201

    response = testclient.put(
        f"/todos/{created.json()['id']}",
        headers=headers,
        json={"title": "Updated", "description": "Updated description"},
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Updated"
    assert response.json()["description"] == "Updated description"


def test_update_todo_for_another_user_is_forbidden(
    testclient, authenticated_headers, register_user
):
    owner_headers = authenticated_headers()
    created = testclient.post(
        "/todos",
        headers=owner_headers,
        json={"title": "Owned task", "description": "Owner only"},
    )
    assert created.status_code == 201

    other_user = register_user()
    assert other_user.status_code == 201
    other_headers = {"Authorization": f"Bearer {other_user.json()['token']}"}
    response = testclient.put(
        f"/todos/{created.json()['id']}",
        headers=other_headers,
        json={"title": "Stolen task", "description": "Not the owner"},
    )

    assert response.status_code == 403


def test_delete_todo_requires_authentication(testclient):
    assert testclient.delete("/todos/1").status_code == 401


def test_delete_todo_returns_no_content_and_removes_item(
    testclient, authenticated_headers
):
    headers = authenticated_headers()
    created = testclient.post(
        "/todos",
        headers=headers,
        json={"title": "Temporary", "description": "Delete me"},
    )
    assert created.status_code == 201

    deleted = testclient.delete(f"/todos/{created.json()['id']}", headers=headers)
    listing = testclient.get("/todos", headers=headers)

    assert deleted.status_code == 204
    assert deleted.content == b""
    assert all(item["id"] != created.json()["id"] for item in listing.json()["data"])


def test_delete_todo_for_another_user_is_forbidden(
    testclient, authenticated_headers, register_user
):
    owner_headers = authenticated_headers()
    created = testclient.post(
        "/todos",
        headers=owner_headers,
        json={"title": "Owned task", "description": "Owner only"},
    )
    assert created.status_code == 201

    other_user = register_user()
    assert other_user.status_code == 201
    other_headers = {"Authorization": f"Bearer {other_user.json()['token']}"}
    response = testclient.delete(
        f"/todos/{created.json()['id']}", headers=other_headers
    )

    assert response.status_code == 403
