"""Database tables (ORM models). One class = one table.

ER summary:
  User 1---* UserSport *---1 Sport          (preferred sports + skill level)
  Sport 1---* GameSession *---1 User(host)  (a match someone organises)
  GameSession 1---* Participation *---1 User (who joined)
  GameSession 1---* Message *---1 User       (session chat)
"""
from datetime import datetime, timezone

from ..extensions import db

SKILL_LEVELS = ("beginner", "intermediate", "advanced")


def utcnow():
    """All times are stored as naive UTC."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def iso(dt):
    """Serialize naive-UTC datetime with a Z so browsers convert it to local time."""
    return dt.isoformat() + "Z" if dt else None


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(200), nullable=False)
    bio = db.Column(db.Text, default="")
    city = db.Column(db.String(80), default="", index=True)
    area = db.Column(db.String(80), default="")
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=utcnow)

    sports = db.relationship("UserSport", back_populates="user", cascade="all, delete-orphan")

    def to_dict(self, private=False):
        data = {
            "id": self.id,
            "name": self.name,
            "bio": self.bio or "",
            "city": self.city or "",
            "area": self.area or "",
            "lat": self.lat,
            "lng": self.lng,
            "sports": [us.to_dict() for us in self.sports],
            "created_at": iso(self.created_at),
        }
        if private:
            data["email"] = self.email
        return data


class Sport(db.Model):
    __tablename__ = "sports"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    description = db.Column(db.Text, default="")
    icon = db.Column(db.String(8), default="🏅")

    def to_dict(self):
        return {"id": self.id, "name": self.name, "description": self.description, "icon": self.icon}


class UserSport(db.Model):
    """A user's preferred sport and how good they are at it."""

    __tablename__ = "user_sports"

    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    sport_id = db.Column(db.Integer, db.ForeignKey("sports.id", ondelete="CASCADE"), primary_key=True)
    skill_level = db.Column(db.String(20), default="beginner")

    user = db.relationship("User", back_populates="sports")
    sport = db.relationship("Sport")

    def to_dict(self):
        return {
            "sport_id": self.sport_id,
            "name": self.sport.name if self.sport else None,
            "icon": self.sport.icon if self.sport else None,
            "skill_level": self.skill_level,
        }


class GameSession(db.Model):
    """A sports session / match. Named GameSession to avoid clashing with the DB 'session'."""

    __tablename__ = "sessions"

    id = db.Column(db.Integer, primary_key=True)
    sport_id = db.Column(db.Integer, db.ForeignKey("sports.id"), nullable=False, index=True)
    host_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    starts_at = db.Column(db.DateTime, nullable=False, index=True)  # date + time together
    duration_minutes = db.Column(db.Integer, default=60)
    location = db.Column(db.String(160), nullable=False)  # venue name / address
    city = db.Column(db.String(80), default="", index=True)
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    max_players = db.Column(db.Integer, nullable=False, default=10)
    skill_level = db.Column(db.String(20), default="any")  # any | beginner | intermediate | advanced
    status = db.Column(db.String(20), default="open", index=True)  # open | cancelled
    created_at = db.Column(db.DateTime, default=utcnow)

    sport = db.relationship("Sport")
    host = db.relationship("User")
    participations = db.relationship("Participation", back_populates="session", cascade="all, delete-orphan")

    @property
    def joined_count(self):
        return sum(1 for p in self.participations if p.status == "joined")

    def to_dict(self, viewer_id=None, distance_km=None):
        joined = [p for p in self.participations if p.status == "joined"]
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description or "",
            "sport": self.sport.to_dict() if self.sport else None,
            "host": {"id": self.host.id, "name": self.host.name} if self.host else None,
            "starts_at": iso(self.starts_at),
            "duration_minutes": self.duration_minutes,
            "location": self.location,
            "city": self.city or "",
            "lat": self.lat,
            "lng": self.lng,
            "max_players": self.max_players,
            "skill_level": self.skill_level,
            "status": self.status,
            "joined_count": len(joined),
            "spots_left": max(self.max_players - len(joined), 0),
            "is_full": len(joined) >= self.max_players,
            "is_host": viewer_id == self.host_id,
            "is_joined": any(p.user_id == viewer_id for p in joined),
            "distance_km": round(distance_km, 1) if distance_km is not None else None,
        }


class Participation(db.Model):
    __tablename__ = "participation"
    __table_args__ = (db.UniqueConstraint("session_id", "user_id", name="uq_participation_session_user"),)

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = db.Column(db.String(20), default="joined")  # joined | cancelled
    joined_at = db.Column(db.DateTime, default=utcnow)

    session = db.relationship("GameSession", back_populates="participations")
    user = db.relationship("User")


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Integer, db.ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, index=True)

    sender = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "session_id": self.session_id,
            "sender": {"id": self.sender.id, "name": self.sender.name} if self.sender else None,
            "content": self.content,
            "created_at": iso(self.created_at),
        }
