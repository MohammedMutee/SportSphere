"""Fill the database with sports (always) and demo users/sessions (with --demo).

Usage:
  python seed.py          # just the sports list (run once on a new database)
  python seed.py --demo   # + demo players, sessions and chat (password for all: demo123)
"""
import sys
from datetime import timedelta

import bcrypt

from app import create_app
from app.extensions import db
from app.models import GameSession, Message, Participation, Sport, User, UserSport, utcnow

SPORTS = [
    ("Football", "The beautiful game. 5-a-side to full 11-a-side.", "⚽"),
    ("Cricket", "Box cricket, tennis-ball or leather-ball matches.", "🏏"),
    ("Badminton", "Singles or doubles on indoor courts.", "🏸"),
    ("Basketball", "Half-court 3v3 or full-court 5v5.", "🏀"),
    ("Tennis", "Singles and doubles on hard or clay courts.", "🎾"),
    ("Volleyball", "Indoor or beach volleyball.", "🏐"),
    ("Table Tennis", "Fast-paced ping pong.", "🏓"),
    ("Running", "Group runs, 5K to half marathons.", "🏃"),
    ("Cycling", "Group rides around the city.", "🚴"),
    ("Kabaddi", "Traditional contact team sport.", "🤼"),
    ("Swimming", "Lap swimming and pool sessions.", "🏊"),
    ("Yoga", "Outdoor and park yoga groups.", "🧘"),
]

# Hyderabad area coordinates for realistic "nearby" demo data
DEMO_USERS = [
    ("Arjun Reddy", "arjun@demo.com", "Hyderabad", "Gachibowli", 17.4401, 78.3489, [("Football", "intermediate"), ("Cricket", "advanced")]),
    ("Priya Sharma", "priya@demo.com", "Hyderabad", "Madhapur", 17.4483, 78.3915, [("Badminton", "advanced"), ("Yoga", "intermediate")]),
    ("Rahul Verma", "rahul@demo.com", "Hyderabad", "Kondapur", 17.4622, 78.3568, [("Football", "beginner"), ("Basketball", "intermediate")]),
    ("Sneha Iyer", "sneha@demo.com", "Hyderabad", "Jubilee Hills", 17.4326, 78.4071, [("Tennis", "intermediate"), ("Running", "advanced")]),
    ("Vikram Singh", "vikram@demo.com", "Hyderabad", "Kukatpally", 17.4849, 78.4138, [("Cricket", "intermediate"), ("Kabaddi", "advanced")]),
    ("Ayesha Khan", "ayesha@demo.com", "Hyderabad", "Banjara Hills", 17.4156, 78.4347, [("Badminton", "beginner"), ("Football", "intermediate")]),
]

DEMO_SESSIONS = [
    # host email, sport, title, venue, lat, lng, days ahead, hour(UTC), max, skill, description
    ("arjun@demo.com", "Football", "Sunday 5-a-side Showdown", "Gachibowli Stadium Turf", 17.4436, 78.3483, 1, 12, 10, "intermediate", "Fast 5-a-side games, rotating teams every 10 minutes. Bring a light and dark t-shirt."),
    ("priya@demo.com", "Badminton", "Evening Doubles Rally", "Madhapur Sports Arena", 17.4478, 78.3925, 2, 13, 8, "any", "Friendly doubles, all levels welcome. Shuttles provided."),
    ("vikram@demo.com", "Cricket", "Box Cricket League Night", "Kukatpally Box Arena", 17.4875, 78.4105, 3, 14, 12, "intermediate", "6 overs a side, tennis ball. Teams decided on the spot."),
    ("sneha@demo.com", "Running", "Necklace Road 5K Run", "Necklace Road", 17.4239, 78.4738, 4, 1, 20, "any", "Easy-pace morning 5K. Coffee after!"),
    ("rahul@demo.com", "Basketball", "3v3 Half-Court Hoops", "Kondapur Sports Complex", 17.4630, 78.3590, 2, 12, 6, "beginner", "Chill 3v3 for beginners. Learn and have fun."),
    ("ayesha@demo.com", "Football", "Women's Football Kickabout", "Banjara Hills Turf", 17.4120, 78.4380, 5, 11, 10, "any", "Beginner-friendly football for women. Coaching tips included."),
]


def seed_sports():
    added = 0
    for name, desc, icon in SPORTS:
        if not Sport.query.filter_by(name=name).first():
            db.session.add(Sport(name=name, description=desc, icon=icon))
            added += 1
    db.session.commit()
    print(f"Sports: {added} added, {Sport.query.count()} total")


def seed_demo():
    if User.query.filter_by(email="arjun@demo.com").first():
        print("Demo data already present, skipping.")
        return
    sports = {s.name: s for s in Sport.query.all()}
    pw = bcrypt.hashpw(b"demo123", bcrypt.gensalt()).decode()
    users = {}
    for name, email, city, area, lat, lng, prefs in DEMO_USERS:
        u = User(name=name, email=email, password_hash=pw, city=city, area=area, lat=lat, lng=lng,
                 bio=f"{name.split()[0]} from {area}, loves {prefs[0][0].lower()}.")
        for sport_name, level in prefs:
            u.sports.append(UserSport(sport_id=sports[sport_name].id, skill_level=level))
        db.session.add(u)
        users[email] = u
    db.session.flush()

    now = utcnow().replace(minute=30, second=0, microsecond=0)
    for host, sport, title, venue, lat, lng, days, hour, mx, skill, desc in DEMO_SESSIONS:
        s = GameSession(
            sport_id=sports[sport].id, host_id=users[host].id, title=title, description=desc,
            starts_at=(now + timedelta(days=days)).replace(hour=hour), duration_minutes=90,
            location=venue, city="Hyderabad", lat=lat, lng=lng, max_players=mx, skill_level=skill,
        )
        db.session.add(s)
        db.session.flush()
        db.session.add(Participation(session_id=s.id, user_id=users[host].id))
    db.session.flush()

    first = GameSession.query.filter_by(title="Sunday 5-a-side Showdown").first()
    for email in ("rahul@demo.com", "ayesha@demo.com"):
        db.session.add(Participation(session_id=first.id, user_id=users[email].id))
    for email, text in [
        ("arjun@demo.com", "Hey team! Turf is booked for 90 mins. Split is ₹100 each."),
        ("rahul@demo.com", "Count me in. Should I bring a ball?"),
        ("arjun@demo.com", "Yes please, bring one ball. I'll bring bibs."),
        ("ayesha@demo.com", "I might be 10 mins late, start without me!"),
    ]:
        db.session.add(Message(session_id=first.id, sender_id=users[email].id, content=text))
    db.session.commit()
    print(f"Demo: {len(DEMO_USERS)} users, {len(DEMO_SESSIONS)} sessions. Login e.g. arjun@demo.com / demo123")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        seed_sports()
        if "--demo" in sys.argv:
            seed_demo()
