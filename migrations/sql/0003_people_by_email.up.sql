-- People by email and one-time sign-in codes (AB#300).
--
-- Owner's decision of 2026-12-14: in the first version a person is known by
-- an email address and signs in through a link sent to it. There is no
-- Google sign-in yet, so users.google_sub can no longer be required.
--
-- users
--   google_sub stays, and stays unique, for the day Google sign-in is
--   added. It may now be empty. PostgreSQL lets any number of rows hold
--   NULL in a unique column, so people without it do not collide.
--   An email is one person whatever its letter case, so uniqueness is on
--   lower(email). The value itself is stored as the person typed it.
--
-- login_codes
--   One row per sign-in link. The code from the link is never stored, only
--   its hash, so a copy of this table does not let anybody sign in.
--   expires_at is set by the application when the row is written. used_at
--   is empty until the link is used and is written once: a code is good
--   for one sign-in. Old rows are kept, they say who asked to sign in and
--   when.
--
-- No BEGIN or COMMIT: Alembic runs the revision in one transaction.

ALTER TABLE users ALTER COLUMN google_sub DROP NOT NULL;

CREATE UNIQUE INDEX users_email_lower_key ON users (lower(email));

CREATE TABLE login_codes (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    code_hash   text NOT NULL UNIQUE,
    expires_at  timestamptz NOT NULL,
    used_at     timestamptz,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX login_codes_user_id_idx ON login_codes (user_id);
