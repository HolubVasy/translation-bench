-- Files of a session, kept as they are (AB#301).
--
-- Owner's decision of 2026-12-21: the pipeline still works on files, and
-- until it writes rows of its own every file a session produces is put
-- into the database whole. Nothing is parsed on the way in, so nothing can
-- be lost on the way in. Runs, findings and scores are read out of these
-- files later, by a script that can be run again.
--
-- session_files
--   One row per stored file. file_name is the path inside the folder of
--   the session, with forward slashes, such as translations/M2.json. It is
--   a name, not a key.
--   file_bytes holds the file byte for byte. size_bytes and sha256 say
--   what was stored without reading it back, the same way documents does.
--   version starts at 1. A file that changed after it was stored is stored
--   again as the next version, and the older row stays: nothing here is
--   overwritten, the same rule a cut follows. The layer above decides when
--   a file counts as changed.
--   The unique key starts with session_id, so it also serves the lookup of
--   every file of one session and no separate index is needed.
--
-- No BEGIN or COMMIT: Alembic runs the revision in one transaction.

CREATE TABLE session_files (
    id          uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id  uuid NOT NULL REFERENCES sessions (id) ON DELETE CASCADE,
    file_name   text NOT NULL CHECK (file_name <> ''),
    version     integer NOT NULL CHECK (version > 0),
    file_bytes  bytea NOT NULL,
    size_bytes  integer NOT NULL CHECK (size_bytes >= 0),
    sha256      text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now(),
    UNIQUE (session_id, file_name, version)
);
