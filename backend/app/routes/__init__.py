"""HTTP layer (controllers). Each function: read request -> call a service -> return JSON.

No business rules and no database queries here.
"""
from flask import Blueprint, g, jsonify, request

from ..dao import SportDAO
from ..services import ai_features as ai
from ..services.core import AuthService, ChatService, SessionService, UserService
from ..utils.auth import login_optional, login_required

api = Blueprint("api", __name__, url_prefix="/api")


def body():
    return request.get_json(silent=True) or {}


def _float(value):
    try:
        return float(value) if value not in (None, "") else None
    except ValueError:
        return None


# ---------- health ----------
@api.get("/health")
def health():
    from ..services.ai_client import provider

    return jsonify({"status": "ok", "ai_provider": provider()})


# ---------- auth ----------
@api.post("/auth/register")
def register():
    return jsonify(AuthService.register(body())), 201


@api.post("/auth/login")
def login():
    return jsonify(AuthService.login(body()))


@api.get("/auth/me")
@login_required
def me():
    return jsonify(UserService.get_or_404(g.user_id).to_dict(private=True))


# ---------- users ----------
@api.put("/users/me")
@login_required
def update_me():
    return jsonify(UserService.update_profile(g.user_id, body()))


@api.get("/users/me/sessions")
@login_required
def my_sessions():
    return jsonify(UserService.my_sessions(g.user_id))


@api.get("/users/<int:user_id>")
@login_required
def get_user(user_id):
    return jsonify(UserService.get_or_404(user_id).to_dict())


# ---------- sports ----------
@api.get("/sports")
def sports():
    return jsonify([s.to_dict() for s in SportDAO.all()])


# ---------- sessions ----------
@api.get("/sessions")
@login_optional
def list_sessions():
    return jsonify(SessionService.discover(g.user_id, request.args.to_dict()))


@api.post("/sessions")
@login_required
def create_session():
    return jsonify(SessionService.create(g.user_id, body())), 201


@api.get("/sessions/<int:session_id>")
@login_optional
def get_session(session_id):
    return jsonify(SessionService.detail(g.user_id, session_id))


@api.put("/sessions/<int:session_id>")
@login_required
def update_session(session_id):
    return jsonify(SessionService.update(g.user_id, session_id, body()))


@api.post("/sessions/<int:session_id>/cancel")
@login_required
def cancel_session(session_id):
    return jsonify(SessionService.cancel(g.user_id, session_id))


@api.post("/sessions/<int:session_id>/join")
@login_required
def join_session(session_id):
    return jsonify(SessionService.join(g.user_id, session_id))


@api.post("/sessions/<int:session_id>/leave")
@login_required
def leave_session(session_id):
    return jsonify(SessionService.leave(g.user_id, session_id))


# ---------- chat ----------
@api.get("/sessions/<int:session_id>/messages")
@login_required
def list_messages(session_id):
    return jsonify(ChatService.list(g.user_id, session_id, request.args.get("after_id", type=int)))


@api.post("/sessions/<int:session_id>/messages")
@login_required
def send_message(session_id):
    return jsonify(ChatService.send(g.user_id, session_id, body().get("content"))), 201


# ---------- AI ----------
@api.get("/ai/recommendations")
@login_required
def ai_recommendations():
    return jsonify(ai.recommendations(g.user_id, _float(request.args.get("lat")), _float(request.args.get("lng"))))


@api.get("/ai/buddies")
@login_required
def ai_buddies():
    return jsonify(ai.buddies(g.user_id))


@api.post("/ai/search")
@login_required
def ai_search():
    b = body()
    return jsonify(ai.nl_search(g.user_id, b.get("query"), b.get("tz_offset", 0), _float(b.get("lat")), _float(b.get("lng"))))


@api.post("/ai/generate-session")
@login_required
def ai_generate_session():
    return jsonify(ai.generate_session(body()))


@api.post("/ai/bio")
@login_required
def ai_bio():
    return jsonify(ai.write_bio(g.user_id, body().get("notes", "")))


@api.post("/ai/chat")
@login_required
def ai_chat():
    return jsonify(ai.sportbot(g.user_id, body().get("messages", [])))


@api.get("/ai/sessions/<int:session_id>/summary")
@login_required
def ai_summary(session_id):
    return jsonify(ai.chat_summary(g.user_id, session_id))


@api.get("/ai/sessions/<int:session_id>/tips")
@login_optional
def ai_tips(session_id):
    return jsonify(ai.pregame_tips(session_id))
