"""Exercise the LLM branches with a fake model (no API key / network needed)."""
import json

import pytest

from app.services import ai_client
from tests.test_api import client, future, register, sport_id  # noqa: F401  (fixture reuse)


@pytest.fixture()
def fake_llm(monkeypatch):
    replies = {}

    def fake_ask_text(system, prompt=None, messages=None, max_tokens=1024):
        text = (prompt or "") + json.dumps(messages or [])
        for key, value in replies.items():
            if key in system or key in text:
                return value
        return None

    monkeypatch.setattr(ai_client, "is_enabled", lambda: True)
    monkeypatch.setattr(ai_client, "provider", lambda: "fake")
    monkeypatch.setattr(ai_client, "ask_text", fake_ask_text)
    return replies


def test_llm_branches(client, fake_llm):  # noqa: F811
    h, _ = register(client, "Kiran", "kiran@x.com")
    h2, _ = register(client, "Lata", "lata@x.com")
    fb = sport_id(client, "Football")
    client.put("/api/users/me", headers=h, json={"city": "Delhi", "sports": [{"sport_id": fb, "skill_level": "beginner"}]})
    client.put("/api/users/me", headers=h2, json={"city": "Delhi", "sports": [{"sport_id": fb, "skill_level": "beginner"}]})
    s = client.post("/api/sessions", headers=h2, json={
        "sport_id": fb, "starts_at": future(20), "location": "Siri Fort", "city": "Delhi", "max_players": 10}).json

    fake_llm["convert a sports search"] = '```json\n{"sport": "Football", "city": "Delhi", "date": null, "time_of_day": null, "skill": null, "keywords": "Siri"}\n```'
    fake_llm["recommendation assistant"] = json.dumps({str(s["id"]): "Perfect beginner game in Delhi!"})
    fake_llm["ice-breaker"] = json.dumps({"2": "Fancy a kickabout, Lata?"})
    fake_llm["catchy listings"] = '{"title": "Siri Fort Sunday Kickabout", "description": "Fun game."}'
    fake_llm["moderate"] = '{"allowed": false, "reason": "spam"}'
    fake_llm["SportBot"] = "Try **Siri Fort** football!"

    res = client.post("/api/ai/search", headers=h, json={"query": "footy delhi"}).json
    assert res["source"] == "fake" and res["sessions"][0]["id"] == s["id"]

    rec = client.get("/api/ai/recommendations", headers=h).json
    assert rec["sessions"][0]["reason"] == "Perfect beginner game in Delhi!"

    assert client.get("/api/ai/buddies", headers=h).json["buddies"][0]["icebreaker"] == "Fancy a kickabout, Lata?"
    assert client.post("/api/ai/generate-session", headers=h, json={"sport_id": fb}).json["title"] == "Siri Fort Sunday Kickabout"
    assert client.post("/api/ai/chat", headers=h, json={"messages": [{"role": "user", "content": "hi"}]}).json["reply"].startswith("Try")

    r = client.post(f"/api/sessions/{s['id']}/messages", headers=h2, json={"content": "buy cheap followers at x.biz"})
    assert r.status_code == 422 and "spam" in r.json["error"]
