"""Business logic for auth, profiles, sessions and chat.

Rules live here (validation, permissions, capacity checks). Routes only parse HTTP and call these.
"""
import re
from datetime import datetime, timezone

import bcrypt

from ..dao import MessageDAO, ParticipationDAO, SessionDAO, SportDAO, UserDAO
from ..models import SKILL_LEVELS, utcnow
from ..utils.auth import create_token
from ..utils.errors import ApiError
from ..utils.geo import haversine_km

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _require(data, *keys):
    missing = [k for k in keys if not str(data.get(k) or "").strip()]
    if missing:
        raise ApiError(f"Missing required field(s): {', '.join(missing)}")


def parse_datetime_utc(value) -> datetime:
    """Accept ISO strings like '2026-12-02T12:30:00.000Z' and return naive UTC."""
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        raise ApiError("Invalid date/time format")
    if dt.tzinfo:
        dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


# ================= AUTH =================
class AuthService:
    @staticmethod
    def register(data):
        _require(data, "name", "email", "password")
        email = data["email"].strip().lower()
        if not EMAIL_RE.match(email):
            raise ApiError("Please enter a valid email")
        if len(data["password"]) < 6:
            raise ApiError("Password must be at least 6 characters")
        if UserDAO.get_by_email(email):
            raise ApiError("An account with this email already exists", 409)
        hashed = bcrypt.hashpw(data["password"].encode(), bcrypt.gensalt()).decode()
        user = UserDAO.create(data["name"].strip()[:80], email, hashed)
        return {"token": create_token(user.id), "user": user.to_dict(private=True)}

    @staticmethod
    def login(data):
        _require(data, "email", "password")
        user = UserDAO.get_by_email(data["email"].strip())
        if not user or not bcrypt.checkpw(data["password"].encode(), user.password_hash.encode()):
            raise ApiError("Wrong email or password", 401)
        return {"token": create_token(user.id), "user": user.to_dict(private=True)}


# ================= USERS =================
class UserService:
    @staticmethod
    def get_or_404(user_id):
        user = UserDAO.get(user_id)
        if not user:
            raise ApiError("User not found", 404)
        return user

    @staticmethod
    def update_profile(user_id, data):
        user = UserService.get_or_404(user_id)
        fields = {}
        for key, limit in (("name", 80), ("bio", 500), ("city", 80), ("area", 80)):
            if key in data and data[key] is not None:
                fields[key] = str(data[key]).strip()[:limit]
        if "name" in fields and not fields["name"]:
            raise ApiError("Name cannot be empty")
        for key in ("lat", "lng"):
            if key in data:
                fields[key] = float(data[key]) if data[key] not in (None, "") else None
        UserDAO.update(user, fields)

        if "sports" in data:
            cleaned, seen = [], set()
            for s in data["sports"] or []:
                sid = int(s.get("sport_id", 0))
                level = s.get("skill_level", "beginner")
                if sid in seen or not SportDAO.get(sid):
                    continue
                if level not in SKILL_LEVELS:
                    level = "beginner"
                seen.add(sid)
                cleaned.append({"sport_id": sid, "skill_level": level})
            UserDAO.set_sports(user, cleaned)
        return user.to_dict(private=True)

    @staticmethod
    def my_sessions(user_id):
        hosting = SessionDAO.hosted_by(user_id)
        joined = [s for s in SessionDAO.joined_by(user_id) if s.host_id != user_id]
        return {
            "hosting": [s.to_dict(user_id) for s in hosting],
            "joined": [s.to_dict(user_id) for s in joined],
        }


# ================= SESSIONS =================
class SessionService:
    @staticmethod
    def get_or_404(session_id):
        s = SessionDAO.get(session_id)
        if not s:
            raise ApiError("Session not found", 404)
        return s

    @staticmethod
    def _validate(data, partial=False):
        fields = {}
        if not partial:
            _require(data, "sport_id", "starts_at", "location", "max_players")
        if "sport_id" in data:
            if not SportDAO.get(int(data["sport_id"])):
                raise ApiError("Unknown sport")
            fields["sport_id"] = int(data["sport_id"])
        if "starts_at" in data:
            starts = parse_datetime_utc(data["starts_at"])
            if starts < utcnow():
                raise ApiError("Session time must be in the future")
            fields["starts_at"] = starts
        if "max_players" in data:
            mp = int(data["max_players"])
            if not 2 <= mp <= 100:
                raise ApiError("Players must be between 2 and 100")
            fields["max_players"] = mp
        if "duration_minutes" in data:
            fields["duration_minutes"] = max(15, min(int(data["duration_minutes"] or 60), 600))
        if "skill_level" in data:
            lvl = data["skill_level"] or "any"
            fields["skill_level"] = lvl if lvl in SKILL_LEVELS + ("any",) else "any"
        for key, limit in (("title", 120), ("description", 2000), ("location", 160), ("city", 80)):
            if key in data and data[key] is not None:
                fields[key] = str(data[key]).strip()[:limit]
        for key in ("lat", "lng"):
            if key in data:
                fields[key] = float(data[key]) if data[key] not in (None, "") else None
        return fields

    @staticmethod
    def create(user_id, data):
        fields = SessionService._validate(data)
        if not fields.get("title"):
            sport = SportDAO.get(fields["sport_id"])
            fields["title"] = f"{sport.name} at {fields['location']}"[:120]
        session = SessionDAO.create(host_id=user_id, **fields)
        ParticipationDAO.join(session.id, user_id)  # host is automatically a player
        return SessionDAO.get(session.id).to_dict(user_id)

    @staticmethod
    def update(user_id, session_id, data):
        s = SessionService.get_or_404(session_id)
        if s.host_id != user_id:
            raise ApiError("Only the host can edit this session", 403)
        fields = SessionService._validate(data, partial=True)
        if "max_players" in fields and fields["max_players"] < s.joined_count:
            raise ApiError(f"{s.joined_count} players already joined; max players can't be lower")
        SessionDAO.update(s, fields)
        return s.to_dict(user_id)

    @staticmethod
    def cancel(user_id, session_id):
        s = SessionService.get_or_404(session_id)
        if s.host_id != user_id:
            raise ApiError("Only the host can cancel this session", 403)
        SessionDAO.update(s, {"status": "cancelled"})
        return s.to_dict(user_id)

    @staticmethod
    def join(user_id, session_id):
        s = SessionService.get_or_404(session_id)
        if s.status != "open":
            raise ApiError("This session was cancelled")
        if s.starts_at < utcnow():
            raise ApiError("This session has already started")
        existing = ParticipationDAO.find(session_id, user_id)
        if existing and existing.status == "joined":
            raise ApiError("You already joined this session", 409)
        if s.joined_count >= s.max_players:
            raise ApiError("Sorry, this session is full")
        ParticipationDAO.join(session_id, user_id)
        return SessionDAO.get(session_id).to_dict(user_id)

    @staticmethod
    def leave(user_id, session_id):
        s = SessionService.get_or_404(session_id)
        if s.host_id == user_id:
            raise ApiError("Host can't leave. Cancel the session instead.")
        p = ParticipationDAO.find(session_id, user_id)
        if not p or p.status != "joined":
            raise ApiError("You are not part of this session")
        ParticipationDAO.leave(p)
        return SessionDAO.get(session_id).to_dict(user_id)

    @staticmethod
    def detail(viewer_id, session_id):
        s = SessionService.get_or_404(session_id)
        data = s.to_dict(viewer_id)
        data["participants"] = [
            {"id": p.user.id, "name": p.user.name, "city": p.user.city} for p in ParticipationDAO.participants(session_id)
        ]
        return data

    @staticmethod
    def discover(viewer_id, args):
        """Search sessions. Optional lat/lng sorts by distance and adds distance_km."""
        start_from = parse_datetime_utc(args["from"]) if args.get("from") else None
        start_to = parse_datetime_utc(args["to"]) if args.get("to") else None
        sessions = SessionDAO.search(
            sport_id=int(args["sport_id"]) if args.get("sport_id") else None,
            city=args.get("city"),
            start_from=start_from,
            start_to=start_to,
            q=args.get("q"),
            skill=args.get("skill"),
        )
        lat, lng = args.get("lat"), args.get("lng")
        lat = float(lat) if lat not in (None, "") else None
        lng = float(lng) if lng not in (None, "") else None
        results = [(s, haversine_km(lat, lng, s.lat, s.lng)) for s in sessions]
        max_km = args.get("max_km")
        if max_km:
            results = [(s, d) for s, d in results if d is None or d <= float(max_km)]
        if lat is not None and args.get("sort") == "distance":
            results.sort(key=lambda x: (x[1] is None, x[1] or 0))
        return [s.to_dict(viewer_id, d) for s, d in results]


# ================= CHAT =================
class ChatService:
    @staticmethod
    def _check_member(user_id, session):
        p = ParticipationDAO.find(session.id, user_id)
        if session.host_id != user_id and not (p and p.status == "joined"):
            raise ApiError("Join this session to see and send messages", 403)

    @staticmethod
    def list(user_id, session_id, after_id=None):
        s = SessionService.get_or_404(session_id)
        ChatService._check_member(user_id, s)
        return [m.to_dict() for m in MessageDAO.list(session_id, after_id)]

    @staticmethod
    def send(user_id, session_id, content):
        from .ai_features import moderate_message  # local import avoids a cycle

        s = SessionService.get_or_404(session_id)
        ChatService._check_member(user_id, s)
        content = (content or "").strip()
        if not content:
            raise ApiError("Message is empty")
        if len(content) > 1000:
            raise ApiError("Message is too long (max 1000 characters)")
        verdict = moderate_message(content)
        if not verdict["allowed"]:
            raise ApiError(f"Message blocked by AI moderation: {verdict['reason']}", 422)
        return MessageDAO.create(session_id, user_id, content).to_dict()
