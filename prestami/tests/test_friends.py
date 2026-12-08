"""Tests for friendships: adding is instant and works in both directions."""

from db import get_db


def _friend_pairs(app):
    """All (user_id, friend_id) rows in the friendships table."""
    with app.app_context():
        rows = get_db().execute(
            "SELECT user_id, friend_id FROM friendships ORDER BY user_id"
        ).fetchall()
    return [(row["user_id"], row["friend_id"]) for row in rows]


def _register_three(auth):
    """Create fede (1), giulia (2) and marco (3); stay logged in as fede."""
    auth.register("giulia")
    auth.logout()
    auth.register("marco")
    auth.logout()
    auth.register("fede")


def test_add_friend_is_mutual(app, client, auth):
    _register_three(auth)
    response = client.post("/friends/1/add")  # fede adds giulia (id 1)
    assert response.get_json() == {"ok": True, "is_friend": True}
    assert _friend_pairs(app) == [(1, 3), (3, 1)]


def test_add_friend_twice_is_harmless(app, client, auth):
    _register_three(auth)
    client.post("/friends/1/add")
    client.post("/friends/1/add")
    assert len(_friend_pairs(app)) == 2


def test_cannot_befriend_self(app, client, auth):
    _register_three(auth)
    response = client.post("/friends/3/add")  # fede is user 3
    assert response.status_code == 400
    assert _friend_pairs(app) == []


def test_remove_friend_removes_both_directions(app, client, auth):
    _register_three(auth)
    client.post("/friends/1/add")
    response = client.post("/friends/1/remove")
    assert response.get_json() == {"ok": True, "is_friend": False}
    assert _friend_pairs(app) == []


def test_friends_page_lists_friends_first(client, auth):
    _register_three(auth)
    client.post("/friends/2/add")  # fede adds marco
    page = client.get("/friends").get_data(as_text=True)
    # marco is a friend, so he comes before giulia even if "g" < "m".
    assert page.index("marco") < page.index("giulia")
