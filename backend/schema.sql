-- SportSphere schema for Supabase (PostgreSQL).
-- Paste into Supabase -> SQL Editor -> Run.  (The Flask app can also create these tables itself
-- on first start via db.create_all(); this file is the readable / reviewable version.)

create table if not exists users (
    id            serial primary key,
    name          varchar(80)  not null,
    email         varchar(120) not null unique,
    password_hash varchar(200) not null,
    bio           text default '',
    city          varchar(80) default '',
    area          varchar(80) default '',
    lat           double precision,
    lng           double precision,
    created_at    timestamp default (now() at time zone 'utc')
);
create index if not exists ix_users_email on users (email);
create index if not exists ix_users_city on users (city);

create table if not exists sports (
    id          serial primary key,
    name        varchar(50) not null unique,
    description text default '',
    icon        varchar(8) default '🏅'
);

-- preferred sports of a user (many-to-many with extra column skill_level)
create table if not exists user_sports (
    user_id     integer references users(id) on delete cascade,
    sport_id    integer references sports(id) on delete cascade,
    skill_level varchar(20) default 'beginner',   -- beginner | intermediate | advanced
    primary key (user_id, sport_id)
);

create table if not exists sessions (
    id               serial primary key,
    sport_id         integer not null references sports(id),
    host_id          integer not null references users(id) on delete cascade,
    title            varchar(120) not null,
    description      text default '',
    starts_at        timestamp not null,          -- UTC, date + time together
    duration_minutes integer default 60,
    location         varchar(160) not null,
    city             varchar(80) default '',
    lat              double precision,
    lng              double precision,
    max_players      integer not null default 10 check (max_players between 2 and 100),
    skill_level      varchar(20) default 'any',   -- any | beginner | intermediate | advanced
    status           varchar(20) default 'open',  -- open | cancelled
    created_at       timestamp default (now() at time zone 'utc')
);
create index if not exists ix_sessions_sport_id on sessions (sport_id);
create index if not exists ix_sessions_host_id on sessions (host_id);
create index if not exists ix_sessions_starts_at on sessions (starts_at);
create index if not exists ix_sessions_city on sessions (city);
create index if not exists ix_sessions_status on sessions (status);

create table if not exists participation (
    id         serial primary key,
    session_id integer not null references sessions(id) on delete cascade,
    user_id    integer not null references users(id) on delete cascade,
    status     varchar(20) default 'joined',      -- joined | cancelled
    joined_at  timestamp default (now() at time zone 'utc'),
    constraint uq_participation_session_user unique (session_id, user_id)
);
create index if not exists ix_participation_session_id on participation (session_id);
create index if not exists ix_participation_user_id on participation (user_id);

create table if not exists messages (
    id         serial primary key,
    session_id integer not null references sessions(id) on delete cascade,
    sender_id  integer not null references users(id) on delete cascade,
    content    text not null,
    created_at timestamp default (now() at time zone 'utc')
);
create index if not exists ix_messages_session_id on messages (session_id);
create index if not exists ix_messages_created_at on messages (created_at);

-- Three-tier security: only the Flask server (using the postgres connection string) talks to the DB.
-- Enable RLS with no policies so the public anon key / Supabase REST API cannot read these tables.
alter table users enable row level security;
alter table sports enable row level security;
alter table user_sports enable row level security;
alter table sessions enable row level security;
alter table participation enable row level security;
alter table messages enable row level security;
