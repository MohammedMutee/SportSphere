"""All AI features of SportSphere.

Pattern used by every feature:
  1. Do the cheap, deterministic part in Python (scoring, filtering, DB lookups).
  2. Ask the LLM to add the "smart" part (explanations, text, parsing).
  3. If the LLM is off or fails -> use a rule-based fallback. The feature still works.
"""
import re
from datetime import datetime, timedelta

from flask import current_app

from ..dao import MessageDAO, SessionDAO, SportDAO, UserDAO
from ..models import SKILL_LEVELS, utcnow
from ..utils.errors import ApiError
from ..utils.geo import haversine_km
from . import ai_client
from .core import SessionService, UserService, parse_datetime_utc

LEVEL_INDEX = {lvl: i for i, lvl in enumerate(SKILL_LEVELS)}


def _source():
    return ai_client.provider() if ai_client.is_enabled() else "rules"


# =====================================================================
# 1. SMART RECOMMENDATIONS ("For You")
# =====================================================================
def _score_session(user, user_levels, session, lat, lng):
    score, reasons = 0, []
    if session.sport_id in user_levels:
        score += 40
        reasons.append(f"you play {session.sport.name}")
        level = user_levels[session.sport_id]
        if session.skill_level in ("any", level):
            score += 15
            reasons.append("fits your skill level")
        elif abs(LEVEL_INDEX.get(session.skill_level, 1) - LEVEL_INDEX.get(level, 0)) == 1:
            score += 5
    dist = haversine_km(lat, lng, session.lat, session.lng)
    if dist is not None:
        if dist <= 3:
            score += 25
            reasons.append(f"only {dist:.1f} km away")
        elif dist <= 10:
            score += 15
            reasons.append(f"{dist:.1f} km away")
        elif dist <= 25:
            score += 5
    elif user.city and session.city and user.city.lower() == session.city.lower():
        score += 20
        reasons.append(f"in your city ({session.city})")
    hours = (session.starts_at - utcnow()).total_seconds() / 3600
    if hours <= 48:
        score += 10
        reasons.append("happening soon")
    elif hours <= 24 * 7:
        score += 5
    spots = session.max_players - session.joined_count
    if 0 < spots <= 2:
        score += 5
        reasons.append(f"only {spots} spot{'s' if spots > 1 else ''} left")
    elif spots > 2:
        score += 3
    return score, reasons, dist


def recommendations(user_id, lat=None, lng=None, limit=6):
    user = UserService.get_or_404(user_id)
    lat = lat if lat is not None else user.lat
    lng = lng if lng is not None else user.lng
    user_levels = {us.sport_id: us.skill_level for us in user.sports}

    scored = []
    for s in SessionDAO.search(limit=300):
        if s.starts_at < utcnow() or s.host_id == user_id or s.joined_count >= s.max_players:
            continue
        if any(p.user_id == user_id and p.status == "joined" for p in s.participations):
            continue
        score, reasons, dist = _score_session(user, user_levels, s, lat, lng)
        if score > 0:
            scored.append((score, reasons, dist, s))
    scored.sort(key=lambda x: -x[0])
    top = scored[:limit]

    results = []
    for score, reasons, dist, s in top:
        item = s.to_dict(user_id, dist)
        item["match_score"] = min(score, 100)
        item["reason"] = ("Recommended because " + ", ".join(reasons) + ".") if reasons else "Popular session near you."
        results.append(item)

    # Ask the LLM to rewrite the reasons into short friendly sentences (one call for all).
    if results and ai_client.is_enabled():
        lines = "\n".join(
            f'{r["id"]}: {r["sport"]["name"]} "{r["title"]}" at {r["location"]}; facts: {r["reason"]}' for r in results
        )
        profile = ", ".join(f"{us.sport.name} ({us.skill_level})" for us in user.sports) or "no sports set yet"
        data = ai_client.ask_json(
            "You are SportSphere's recommendation assistant. Write one short, friendly, motivating sentence "
            "(max 20 words) per session explaining why it suits the player. Use only the given facts.",
            f"Player: {user.name}, plays {profile}, city {user.city or 'unknown'}.\nSessions:\n{lines}\n"
            'Return JSON object mapping session id (string) to sentence, e.g. {"12": "..."}',
            max_tokens=800,
        )
        if isinstance(data, dict):
            for r in results:
                if isinstance(data.get(str(r["id"])), str):
                    r["reason"] = data[str(r["id"])]
    return {"source": _source(), "sessions": results}


# =====================================================================
# 2. BUDDY FINDER (player matchmaking)
# =====================================================================
def buddies(user_id, limit=10):
    me = UserService.get_or_404(user_id)
    my_levels = {us.sport_id: us.skill_level for us in me.sports}
    matches = []
    for other in UserDAO.list_others(user_id):
        score, common = 0, []
        for us in other.sports:
            if us.sport_id in my_levels:
                gap = abs(LEVEL_INDEX.get(us.skill_level, 0) - LEVEL_INDEX.get(my_levels[us.sport_id], 0))
                score += 30 + (10 if gap == 0 else 5 if gap == 1 else 0)
                common.append(us.sport.name)
        dist = haversine_km(me.lat, me.lng, other.lat, other.lng)
        same_city = bool(me.city and other.city and me.city.lower() == other.city.lower())
        if dist is not None and dist <= 5:
            score += 20
        elif dist is not None and dist <= 15:
            score += 12
        elif same_city:
            score += 15
        if not common:
            continue
        reason = f"You both play {', '.join(common)}"
        if dist is not None:
            reason += f" and live {dist:.1f} km apart"
        elif same_city:
            reason += f" in {other.city}"
        matches.append(
            {
                "user": other.to_dict(),
                "match_score": min(score, 100),
                "common_sports": common,
                "distance_km": round(dist, 1) if dist is not None else None,
                "reason": reason + ".",
                "icebreaker": f"Hey {other.name.split()[0]}! Up for a game of {common[0]} sometime this week?",
            }
        )
    matches.sort(key=lambda m: (-m["match_score"], m["distance_km"] if m["distance_km"] is not None else 9999))
    matches = matches[:limit]

    if matches and ai_client.is_enabled():
        lines = "\n".join(f'{m["user"]["id"]}: {m["user"]["name"]}, common: {", ".join(m["common_sports"])}' for m in matches)
        data = ai_client.ask_json(
            "You write friendly, casual one-line ice-breaker messages (max 20 words) a player could send "
            "to invite another player for a game. No emojis overload, at most one.",
            f"I am {me.name}.\nPlayers:\n{lines}\nReturn JSON object mapping player id (string) to ice-breaker.",
            max_tokens=800,
        )
        if isinstance(data, dict):
            for m in matches:
                if isinstance(data.get(str(m["user"]["id"])), str):
                    m["icebreaker"] = data[str(m["user"]["id"])]
    return {"source": _source(), "buddies": matches}


# =====================================================================
# 3. NATURAL LANGUAGE SEARCH
# =====================================================================
TIME_OF_DAY = {"morning": (5, 12), "afternoon": (12, 17), "evening": (17, 21), "night": (19, 24)}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def _rule_parse(query, sports, local_now):
    q = query.lower()
    out = {"sport": None, "city": None, "date": None, "time_of_day": None, "skill": None, "keywords": None}
    for s in sports:
        if s.name.lower() in q or (s.name.lower() == "football" and "soccer" in q):
            out["sport"] = s.name
            break
    if "today" in q or "tonight" in q:
        out["date"] = local_now.date().isoformat()
    elif "tomorrow" in q:
        out["date"] = (local_now + timedelta(days=1)).date().isoformat()
    else:
        for i, day in enumerate(WEEKDAYS):
            if day in q:
                ahead = (i - local_now.weekday()) % 7 or 7
                out["date"] = (local_now + timedelta(days=ahead)).date().isoformat()
                break
    if "tonight" in q:
        out["time_of_day"] = "night"
    for tod in TIME_OF_DAY:
        if tod in q:
            out["time_of_day"] = tod
    for lvl in SKILL_LEVELS:
        if lvl in q:
            out["skill"] = lvl
    m = re.search(r"\b(?:in|at|near)\s+([a-z][a-z ]{2,30}?)(?:\s+(?:today|tomorrow|tonight|this|on|for|at|in)\b|$)", q)
    if m:
        out["city"] = m.group(1).strip().title()
    return out


def nl_search(user_id, query, tz_offset_minutes=0, lat=None, lng=None):
    query = (query or "").strip()
    if not query:
        raise ApiError("Type what you are looking for")
    sports = SportDAO.all()
    # Browser getTimezoneOffset(): minutes to ADD to local time to get UTC (IST = -330).
    offset = timedelta(minutes=int(tz_offset_minutes or 0))
    local_now = utcnow() - offset

    parsed = None
    if ai_client.is_enabled():
        parsed = ai_client.ask_json(
            "You convert a sports search sentence into filters for a database.",
            f"Today is {local_now.strftime('%A %Y-%m-%d %H:%M')} (user's local time).\n"
            f"Known sports: {', '.join(s.name for s in sports)}.\n"
            f'Search: "{query}"\n'
            'Return JSON: {"sport": exact known sport name or null, "city": string or null, '
            '"date": "YYYY-MM-DD" or null, "time_of_day": "morning"|"afternoon"|"evening"|"night"|null, '
            '"skill": "beginner"|"intermediate"|"advanced"|null, "keywords": extra words to match venue/title or null}',
            max_tokens=300,
        )
    source = _source() if isinstance(parsed, dict) else "rules"
    if not isinstance(parsed, dict):
        parsed = _rule_parse(query, sports, local_now)

    args = {"lat": lat, "lng": lng, "sort": "distance" if lat is not None else None}
    sport = SportDAO.find_by_name(parsed["sport"]) if parsed.get("sport") else None
    if sport:
        args["sport_id"] = sport.id
    if parsed.get("city"):
        args["city"] = parsed["city"]
    if parsed.get("skill") in SKILL_LEVELS:
        args["skill"] = parsed["skill"]
    if parsed.get("keywords"):
        args["q"] = str(parsed["keywords"])[:60]
    if parsed.get("date"):
        try:
            day = datetime.fromisoformat(parsed["date"])
            start_h, end_h = TIME_OF_DAY.get(parsed.get("time_of_day"), (0, 24))
            args["from"] = (day + timedelta(hours=start_h) + offset).isoformat()
            args["to"] = (day + timedelta(hours=end_h) + offset).isoformat()
        except ValueError:
            pass
    elif parsed.get("time_of_day"):
        pass  # time of day without date: keep results broad

    results = SessionService.discover(user_id, args)
    # Keywords are a soft filter: if nothing matches, retry without them.
    if not results and "q" in args:
        args.pop("q")
        results = SessionService.discover(user_id, args)
    return {"source": source, "filters": parsed, "sessions": results}


# =====================================================================
# 4. AI SESSION CREATOR (title + description)
# =====================================================================
def generate_session(data):
    sport = SportDAO.get(int(data.get("sport_id") or 0))
    if not sport:
        raise ApiError("Pick a sport first")
    location = (data.get("location") or "").strip() or "a local venue"
    skill = data.get("skill_level") or "any"
    players = data.get("max_players") or 10
    notes = (data.get("notes") or "").strip()[:300]
    when = ""
    if data.get("starts_at"):
        try:
            when = parse_datetime_utc(data["starts_at"]).strftime("%A")
        except ApiError:
            when = ""

    result = ai_client.ask_json(
        "You write catchy listings for local sports sessions on SportSphere. Title max 8 words. "
        "Description 2-3 short sentences: what, who it suits, what to bring. Friendly, inclusive, no hashtags.",
        f"Sport: {sport.name}. Venue: {location}. Day: {when or 'not set'}. Skill: {skill}. "
        f"Players: {players}. Host notes: {notes or 'none'}.\n"
        'Return JSON: {"title": "...", "description": "..."}',
        max_tokens=400,
    )
    if isinstance(result, dict) and result.get("title"):
        return {"source": _source(), "title": result["title"][:120], "description": result.get("description", "")[:2000]}

    level_text = "all skill levels" if skill == "any" else f"{skill} players"
    return {
        "source": "rules",
        "title": f"{when + ' ' if when else ''}{sport.name} at {location}"[:120],
        "description": (
            f"Join a friendly {sport.name.lower()} game at {location}, open to {level_text}. "
            f"We need {players} players in total. {notes + ' ' if notes else ''}"
            "Bring water and suitable shoes, and arrive 10 minutes early!"
        ),
    }


# =====================================================================
# 5. AI PROFILE BIO WRITER
# =====================================================================
def write_bio(user_id, notes=""):
    user = UserService.get_or_404(user_id)
    sports = ", ".join(f"{us.sport.name} ({us.skill_level})" for us in user.sports)
    text = ai_client.ask_text(
        "You write short, friendly first-person sports profile bios (2 sentences, max 40 words). No hashtags.",
        f"Name: {user.name}. City: {user.city or 'not set'}. Sports: {sports or 'not set'}. "
        f"Extra notes from user: {(notes or '')[:300] or 'none'}. Return only the bio.",
        max_tokens=200,
    )
    if text:
        return {"source": _source(), "bio": text.strip().strip('"')[:500]}
    first = user.name.split()[0] if user.name else "I"
    if user.sports:
        main = user.sports[0]
        bio = f"Hi, I'm {first}! I'm a {main.skill_level} {main.sport.name.lower()} player"
        if len(user.sports) > 1:
            bio += f" who also enjoys {', '.join(us.sport.name.lower() for us in user.sports[1:])}"
        bio += f"{' based in ' + user.city if user.city else ''}. Always up for a friendly game!"
    else:
        bio = f"Hi, I'm {first}! I love playing sports and meeting new people. Let's play!"
    return {"source": "rules", "bio": bio}


# =====================================================================
# 6. SPORTBOT ASSISTANT (chatbot with app context = "RAG-lite")
# =====================================================================
def _bot_fallback(text, user, upcoming):
    t = text.lower()
    if any(w in t for w in ("create", "host", "organi")):
        return "To host a game, open **Create Session**, pick a sport, time and venue. Tip: press ✨ Generate to let AI write the title and description!"
    if any(w in t for w in ("join", "find", "game", "match", "play", "session")):
        if upcoming:
            lines = "\n".join(f"• {s.sport.name}: {s.title} — {s.location}" for s in upcoming[:3])
            return f"Here are some upcoming sessions you could join:\n{lines}\nOpen **Discover** to see more and join."
        return "There are no upcoming sessions right now. Why not create one from **Create Session**?"
    if any(w in t for w in ("buddy", "partner", "friend", "player")):
        return "Check **Find Buddies** — I match you with players who share your sports and live nearby."
    if any(w in t for w in ("profile", "bio")):
        return "Go to **Profile** to add your sports, skill level and city. Better profile = better recommendations!"
    return (
        f"Hi {user.name.split()[0]}! I can help you find games, host a session, or find buddies. "
        "Try asking: 'Any football games this weekend?'"
    )


def sportbot(user_id, messages):
    user = UserService.get_or_404(user_id)
    clean = [
        {"role": m["role"], "content": str(m["content"])[:1000]}
        for m in (messages or [])[-10:]
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]
    # Conversation must start with the user turn.
    while clean and clean[0]["role"] != "user":
        clean.pop(0)
    if not clean or clean[-1]["role"] != "user":
        raise ApiError("Send a message to SportBot")

    upcoming = [s for s in SessionDAO.search(limit=30) if s.starts_at > utcnow()]
    mine = SessionDAO.joined_by(user_id)
    session_lines = "\n".join(
        f"- #{s.id} {s.sport.name} | {s.title} | {s.location}, {s.city} | {s.starts_at:%a %d %b %H:%M} UTC "
        f"| {s.skill_level} | {s.max_players - s.joined_count} spots left"
        for s in upcoming[:20]
    ) or "none"
    system = (
        "You are SportBot, the friendly assistant inside SportSphere, a community app to find and organise "
        "local sports sessions. Answer in short, simple sentences (max 120 words). You can use **bold**. "
        "App pages: Discover (search & join sessions), Create Session (host, has AI description generator), "
        "Find Buddies (AI player matching), Profile (sports, skill, city, AI bio), My Sessions. "
        "You can also give general sports, fitness, rules and warm-up advice. "
        "Only mention sessions from the list below; never invent sessions. Refer to them by title.\n\n"
        f"User: {user.name}, city: {user.city or 'unknown'}, sports: "
        f"{', '.join(f'{us.sport.name} ({us.skill_level})' for us in user.sports) or 'not set'}.\n"
        f"User's joined sessions: {', '.join(s.title for s in mine if s.starts_at > utcnow()) or 'none'}.\n"
        f"Upcoming open sessions:\n{session_lines}"
    )
    reply = ai_client.ask_text(system, messages=clean, max_tokens=600)
    if reply:
        return {"source": _source(), "reply": reply}
    return {"source": "rules", "reply": _bot_fallback(clean[-1]["content"], user, upcoming)}


# =====================================================================
# 7. CHAT MODERATION
# =====================================================================
BLOCKED_WORDS = {
    "idiot", "stupid", "moron", "dumb", "loser", "bastard", "bitch", "fuck", "shit", "asshole",
    "retard", "slut", "kill you", "hate you",
}


def moderate_message(text):
    lowered = text.lower()
    for word in BLOCKED_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            return {"allowed": False, "reason": "please keep the chat friendly and respectful", "source": "rules"}
    if ai_client.is_enabled() and current_app.config.get("AI_MODERATION", True):
        verdict = ai_client.ask_json(
            "You moderate a friendly community sports chat. Block only clear harassment, hate, threats, "
            "sexual content or spam/scams. Normal banter, sports trash-talk and slang are allowed.",
            f'Message: "{text}"\nReturn JSON: {{"allowed": true|false, "reason": "short reason if blocked"}}',
            max_tokens=100,
        )
        if isinstance(verdict, dict) and verdict.get("allowed") is False:
            return {"allowed": False, "reason": verdict.get("reason") or "inappropriate content", "source": _source()}
    return {"allowed": True, "reason": "", "source": _source()}


# =====================================================================
# 8. CHAT "CATCH ME UP" SUMMARY
# =====================================================================
def chat_summary(user_id, session_id):
    from .core import ChatService

    session = SessionService.get_or_404(session_id)
    ChatService._check_member(user_id, session)
    msgs = MessageDAO.list(session_id, limit=150)
    if not msgs:
        return {"source": "rules", "summary": "No messages yet. Say hi to your team! 👋"}
    transcript = "\n".join(f"{m.sender.name}: {m.content}" for m in msgs[-100:])
    text = ai_client.ask_text(
        "Summarise a sports session group chat for a player who missed it. Give 2-4 short bullet points "
        "(start each with '• '): decisions made, what to bring, timing/venue changes, open questions.",
        f"Session: {session.title} ({session.sport.name}).\nChat:\n{transcript}",
        max_tokens=400,
    )
    if text:
        return {"source": _source(), "summary": text}
    senders = sorted({m.sender.name for m in msgs})
    last = msgs[-3:]
    lines = [f"• {len(msgs)} messages from {', '.join(senders[:5])}{' and others' if len(senders) > 5 else ''}."]
    lines += [f"• {m.sender.name}: \"{m.content[:80]}\"" for m in last]
    return {"source": "rules", "summary": "\n".join(lines)}


# =====================================================================
# 9. PRE-GAME TIPS
# =====================================================================
DEFAULT_TIPS = {
    "Football": ["Do 10 minutes of dynamic stretches (leg swings, lunges).", "Wear studs or turf shoes for the surface.", "Agree on teams and positions before kick-off.", "Carry at least 1 litre of water."],
    "Cricket": ["Warm up shoulders before bowling.", "Bring your own gloves if you have them.", "Decide overs per innings before starting.", "Use sunscreen for day games."],
    "Badminton": ["Warm up wrists and ankles.", "Use non-marking indoor shoes.", "Bring a spare shuttle.", "Practise a few short serves first."],
    "Basketball": ["Stretch ankles and calves — they take the most load.", "Wear high-grip shoes.", "Warm up with easy layups.", "Agree on game length and scoring."],
}


def pregame_tips(session_id):
    s = SessionService.get_or_404(session_id)
    local_hint = s.starts_at.strftime("%H:%M UTC")
    text = ai_client.ask_json(
        "You are a friendly sports coach. Give practical pre-game tips for an amateur community session.",
        f"Sport: {s.sport.name}. Skill level: {s.skill_level}. Duration: {s.duration_minutes} min. "
        f"Players: {s.max_players}. Venue: {s.location}. Start: {local_hint}.\n"
        'Return JSON: {"tips": ["tip 1", "tip 2", "tip 3", "tip 4"]} (each tip max 15 words).',
        max_tokens=400,
    )
    if isinstance(text, dict) and isinstance(text.get("tips"), list) and text["tips"]:
        return {"source": _source(), "tips": [str(t) for t in text["tips"][:5]]}
    tips = DEFAULT_TIPS.get(
        s.sport.name,
        ["Warm up for 10 minutes before playing.", "Stay hydrated — bring water.", "Wear comfortable sports shoes.", "Arrive 10 minutes early to meet the team."],
    )
    return {"source": "rules", "tips": tips}
