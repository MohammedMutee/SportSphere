"""DAO = Data Access Objects. The ONLY layer that runs database queries.

Services call these functions; routes never touch the database directly.
If we ever switch from SQLAlchemy to the Supabase REST client, only this folder changes.
"""
from datetime import timedelta

from sqlalchemy import or_
from sqlalchemy.orm import selectinload

from ..extensions import db
from ..models import GameSession, Message, Participation, Sport, User, UserSport, utcnow


# ---------- users ----------
class UserDAO:
    @staticmethod
    def get(user_id):
        return db.session.get(User, user_id)

    @staticmethod
    def get_by_email(email):
        return User.query.filter(db.func.lower(User.email) == email.lower()).first()

    @staticmethod
    def create(name, email, password_hash):
        user = User(name=name, email=email.lower(), password_hash=password_hash)
        db.session.add(user)
        db.session.commit()
        return user

    @staticmethod
    def update(user, fields: dict):
        for key, value in fields.items():
            setattr(user, key, value)
        db.session.commit()
        return user

    @staticmethod
    def set_sports(user, sports: list):
        """sports = [{"sport_id": 1, "skill_level": "beginner"}, ...]"""
        user.sports.clear()
        db.session.flush()
        for s in sports:
            user.sports.append(UserSport(sport_id=s["sport_id"], skill_level=s["skill_level"]))
        db.session.commit()

    @staticmethod
    def list_others(user_id, limit=200):
        return (
            User.query.options(selectinload(User.sports).selectinload(UserSport.sport))
            .filter(User.id != user_id)
            .order_by(User.created_at.desc())
            .limit(limit)
            .all()
        )


# ---------- sports ----------
class SportDAO:
    @staticmethod
    def all():
        return Sport.query.order_by(Sport.name).all()

    @staticmethod
    def get(sport_id):
        return db.session.get(Sport, sport_id)

    @staticmethod
    def find_by_name(name):
        return Sport.query.filter(db.func.lower(Sport.name) == name.lower()).first()


# ---------- sessions ----------
def _session_query():
    return GameSession.query.options(
        selectinload(GameSession.sport),
        selectinload(GameSession.host),
        selectinload(GameSession.participations),
    )


class SessionDAO:
    @staticmethod
    def get(session_id):
        return _session_query().filter(GameSession.id == session_id).first()

    @staticmethod
    def create(**fields):
        s = GameSession(**fields)
        db.session.add(s)
        db.session.commit()
        return s

    @staticmethod
    def update(session, fields: dict):
        for key, value in fields.items():
            setattr(session, key, value)
        db.session.commit()
        return session

    @staticmethod
    def search(sport_id=None, city=None, start_from=None, start_to=None, q=None, skill=None, include_past=False, limit=100):
        query = _session_query().filter(GameSession.status == "open")
        if not include_past:
            query = query.filter(GameSession.starts_at >= utcnow() - timedelta(hours=2))
        if sport_id:
            query = query.filter(GameSession.sport_id == sport_id)
        if city:
            query = query.filter(GameSession.city.ilike(f"%{city}%"))
        if start_from:
            query = query.filter(GameSession.starts_at >= start_from)
        if start_to:
            query = query.filter(GameSession.starts_at < start_to)
        if skill and skill != "any":
            query = query.filter(GameSession.skill_level.in_([skill, "any"]))
        if q:
            like = f"%{q}%"
            query = query.filter(
                or_(GameSession.title.ilike(like), GameSession.description.ilike(like), GameSession.location.ilike(like))
            )
        return query.order_by(GameSession.starts_at.asc()).limit(limit).all()

    @staticmethod
    def hosted_by(user_id):
        return _session_query().filter(GameSession.host_id == user_id).order_by(GameSession.starts_at.desc()).all()

    @staticmethod
    def joined_by(user_id):
        return (
            _session_query()
            .join(Participation)
            .filter(Participation.user_id == user_id, Participation.status == "joined")
            .order_by(GameSession.starts_at.desc())
            .all()
        )


# ---------- participation ----------
class ParticipationDAO:
    @staticmethod
    def find(session_id, user_id):
        return Participation.query.filter_by(session_id=session_id, user_id=user_id).first()

    @staticmethod
    def join(session_id, user_id):
        p = ParticipationDAO.find(session_id, user_id)
        if p:
            p.status = "joined"
            p.joined_at = utcnow()
        else:
            p = Participation(session_id=session_id, user_id=user_id, status="joined")
            db.session.add(p)
        db.session.commit()
        return p

    @staticmethod
    def leave(participation):
        participation.status = "cancelled"
        db.session.commit()

    @staticmethod
    def participants(session_id):
        return (
            Participation.query.options(selectinload(Participation.user))
            .filter_by(session_id=session_id, status="joined")
            .order_by(Participation.joined_at)
            .all()
        )


# ---------- messages ----------
class MessageDAO:
    @staticmethod
    def list(session_id, after_id=None, limit=200):
        query = Message.query.options(selectinload(Message.sender)).filter_by(session_id=session_id)
        if after_id:
            query = query.filter(Message.id > after_id)
        return query.order_by(Message.id.asc()).limit(limit).all()

    @staticmethod
    def create(session_id, sender_id, content):
        m = Message(session_id=session_id, sender_id=sender_id, content=content)
        db.session.add(m)
        db.session.commit()
        return m
