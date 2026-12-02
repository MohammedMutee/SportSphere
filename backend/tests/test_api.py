"""End-to-end API tests (SQLite in memory, AI disabled -> rule-based fallbacks).

Run: .venv/bin/pytest -q
"""
from datetime import datetime, timedelta, timezone

import pytest

from app import create_app
from app.config import TestConfig
from app.extensions import db
from seed import seed_sports


def future(hours=24):
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat().replace("+00:00", "Z")


@pytest.fixture()
def client():
    app = create_app(TestConfig)
    with app.app_context():
        seed_sports()
        yield app.test_client()
        db.session.remove()
        db.drop_all()


def register(client, name, email):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": "secret1"})
    assert r.status_code == 201, r.json
    return {"Authorization": f"Bearer {r.json['token']}"}, r.json["user"]


def sport_id(client, name):
    return next(s["id"] for s in client.get("/api/sports").json if s["name"] == name)


def test_auth_flow(client):
    h, user = register(client, "Asha", "asha@x.com")
    assert client.get("/api/auth/me", headers=h).json["email"] == "asha@x.com"
    assert client.post("/api/auth/register", json={"name": "A", "email": "ASHA@x.com", "password": "secret1"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "asha@x.com", "password": "bad"}).status_code == 401
    assert client.post("/api/auth/login", json={"email": "Asha@x.com", "password": "secret1"}).status_code == 200
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Bearer junk"}).status_code == 401


def test_profile_and_sessions_flow(client):
    host_h, _ = register(client, "Host", "host@x.com")
    p_h, _ = register(client, "Player", "player@x.com")
    third_h, _ = register(client, "Third", "third@x.com")
    fb = sport_id(client, "Football")

    r = client.put("/api/users/me", headers=p_h, json={
        "city": "Hyderabad", "lat": 17.44, "lng": 78.35,
        "sports": [{"sport_id": fb, "skill_level": "intermediate"}, {"sport_id": fb, "skill_level": "advanced"}],
    })
    assert r.status_code == 200 and len(r.json["sports"]) == 1

    # validation
    assert client.post("/api/sessions", headers=host_h, json={"sport_id": fb}).status_code == 400
    assert client.post("/api/sessions", headers=host_h, json={
        "sport_id": fb, "starts_at": "2020-01-01T10:00:00Z", "location": "X", "max_players": 4}).status_code == 400

    r = client.post("/api/sessions", headers=host_h, json={
        "sport_id": fb, "starts_at": future(), "location": "Gachibowli Turf", "city": "Hyderabad",
        "lat": 17.443, "lng": 78.348, "max_players": 2, "skill_level": "intermediate"})
    assert r.status_code == 201, r.json
    s = r.json
    assert s["is_host"] and s["joined_count"] == 1 and s["title"] == "Football at Gachibowli Turf"

    # discover + distance
    found = client.get("/api/sessions", query_string={"city": "hyder", "lat": 17.44, "lng": 78.35, "sort": "distance"}).json
    assert len(found) == 1 and found[0]["distance_km"] is not None

    # recommendations for player (prefers football, same area)
    rec = client.get("/api/ai/recommendations", headers=p_h).json
    assert rec["source"] == "rules" and rec["sessions"][0]["id"] == s["id"]

    # join, duplicate join, full, leave
    assert client.post(f"/api/sessions/{s['id']}/join", headers=p_h).json["is_joined"]
    assert client.post(f"/api/sessions/{s['id']}/join", headers=p_h).status_code == 409
    assert client.post(f"/api/sessions/{s['id']}/join", headers=third_h).status_code == 400  # full
    assert client.post(f"/api/sessions/{s['id']}/leave", headers=host_h).status_code == 400  # host can't leave

    mine = client.get("/api/users/me/sessions", headers=p_h).json
    assert len(mine["joined"]) == 1 and mine["hosting"] == []

    # chat: member ok, outsider blocked, moderation blocks abuse
    assert client.post(f"/api/sessions/{s['id']}/messages", headers=p_h, json={"content": "See you there!"}).status_code == 201
    assert client.post(f"/api/sessions/{s['id']}/messages", headers=third_h, json={"content": "hi"}).status_code == 403
    assert client.post(f"/api/sessions/{s['id']}/messages", headers=p_h, json={"content": "you are an idiot"}).status_code == 422
    msgs = client.get(f"/api/sessions/{s['id']}/messages", headers=host_h).json
    assert len(msgs) == 1
    assert client.get(f"/api/sessions/{s['id']}/messages", headers=host_h, query_string={"after_id": msgs[0]["id"]}).json == []

    assert "summary" in client.get(f"/api/ai/sessions/{s['id']}/summary", headers=p_h).json
    assert len(client.get(f"/api/ai/sessions/{s['id']}/tips").json["tips"]) >= 3

    assert client.post(f"/api/sessions/{s['id']}/leave", headers=p_h).json["is_joined"] is False
    # edit permissions
    assert client.put(f"/api/sessions/{s['id']}", headers=p_h, json={"title": "Hack"}).status_code == 403
    assert client.put(f"/api/sessions/{s['id']}", headers=host_h, json={"title": "Evening Footy"}).json["title"] == "Evening Footy"
    # cancel
    assert client.post(f"/api/sessions/{s['id']}/cancel", headers=host_h).json["status"] == "cancelled"
    assert client.get("/api/sessions").json == []
    assert client.post(f"/api/sessions/{s['id']}/join", headers=third_h).status_code == 400


def test_ai_fallbacks(client):
    h, _ = register(client, "Ravi Kumar", "ravi@x.com")
    h2, _ = register(client, "Meena", "meena@x.com")
    bd = sport_id(client, "Badminton")
    client.put("/api/users/me", headers=h, json={"city": "Pune", "sports": [{"sport_id": bd, "skill_level": "beginner"}]})
    client.put("/api/users/me", headers=h2, json={"city": "Pune", "sports": [{"sport_id": bd, "skill_level": "beginner"}]})

    bio = client.post("/api/ai/bio", headers=h, json={}).json
    assert "Ravi" in bio["bio"] and "badminton" in bio["bio"]

    gen = client.post("/api/ai/generate-session", headers=h, json={"sport_id": bd, "location": "Court 3"}).json
    assert "Badminton" in gen["title"] and gen["description"]

    buddies = client.get("/api/ai/buddies", headers=h).json["buddies"]
    assert buddies[0]["user"]["name"] == "Meena" and buddies[0]["common_sports"] == ["Badminton"]

    client.post("/api/sessions", headers=h2, json={
        "sport_id": bd, "starts_at": future(30), "location": "Court 3", "city": "Pune", "max_players": 4})
    res = client.post("/api/ai/search", headers=h, json={"query": "badminton in pune", "tz_offset": -330}).json
    assert res["filters"]["sport"] == "Badminton" and res["filters"]["city"] == "Pune" and len(res["sessions"]) == 1

    bot = client.post("/api/ai/chat", headers=h, json={"messages": [{"role": "user", "content": "how do I join a game?"}]}).json
    assert "Court 3" in bot["reply"] or "Discover" in bot["reply"]
    assert client.post("/api/ai/chat", headers=h, json={"messages": []}).status_code == 400
