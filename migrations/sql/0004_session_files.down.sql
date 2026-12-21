-- Undo 0004_session_files.up.sql (AB#301).
--
-- The stored files are deleted with the table. Whoever runs this downgrade
-- on a database that holds sessions takes a dump first.
--
-- No BEGIN or COMMIT: Alembic runs the revision in one transaction.

DROP TABLE session_files;
