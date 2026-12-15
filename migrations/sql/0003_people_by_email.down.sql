-- Undo 0003_people_by_email.up.sql (AB#300).
--
-- The last statement makes google_sub required again. It fails while a
-- person without it exists, and that is the intended behaviour: such a
-- person cannot be kept by the older schema, and removing people is not
-- something a downgrade should do without being asked.
--
-- No BEGIN or COMMIT: Alembic runs the revision in one transaction.

DROP TABLE login_codes;

DROP INDEX users_email_lower_key;

ALTER TABLE users ALTER COLUMN google_sub SET NOT NULL;
