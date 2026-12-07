def _create_todo(testclient, headers, title, description, completed=False):
    return testclient.post(
        "/todos",
        headers=headers,
        json={
            "title": title,
            "description": description,
            "completed": completed,
        },
    )


def test_filter_todos_by_completion(testclient, authenticated_headers):
    headers = authenticated_headers()
    completed = _create_todo(
        testclient, headers, "Finished report", "Submitted", completed=True
    )
    pending = _create_todo(
        testclient, headers, "Write report", "Drafting", completed=False
    )
    assert completed.status_code == pending.status_code == 201

    response = testclient.get("/todos?completed=true", headers=headers)

    assert response.status_code == 200
    assert all(item["completed"] is True for item in response.json()["data"])


def test_filter_todos_by_title_search(testclient, authenticated_headers):
    headers = authenticated_headers()
    matching = _create_todo(
        testclient, headers, "Buy groceries", "Milk and bread"
    )
    other = _create_todo(testclient, headers, "Pay bills", "Electricity")
    assert matching.status_code == other.status_code == 201

    response = testclient.get("/todos?search=groceries", headers=headers)

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["data"]] == ["Buy groceries"]


def test_sort_todos_by_title_ascending(testclient, authenticated_headers):
    headers = authenticated_headers()
    for title in ("Zebra task", "Apple task", "Mango task"):
        created = _create_todo(testclient, headers, title, title)
        assert created.status_code == 201

    response = testclient.get(
        "/todos?sort_by=title&order=asc", headers=headers
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["data"]] == [
        "Apple task",
        "Mango task",
        "Zebra task",
    ]


def test_sort_todos_by_title_descending(testclient, authenticated_headers):
    headers = authenticated_headers()
    for title in ("Zebra task", "Apple task", "Mango task"):
        created = _create_todo(testclient, headers, title, title)
        assert created.status_code == 201

    response = testclient.get(
        "/todos?sort_by=title&order=desc", headers=headers
    )

    assert response.status_code == 200
    assert [item["title"] for item in response.json()["data"]] == [
        "Zebra task",
        "Mango task",
        "Apple task",
    ]


def test_sort_todos_rejects_unsupported_field(testclient, authenticated_headers):
    response = testclient.get(
        "/todos?sort_by=not_a_field&order=asc", headers=authenticated_headers()
    )

    assert response.status_code == 422
