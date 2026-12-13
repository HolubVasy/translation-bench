-- Undo 0002_reference_rows.up.sql (AB#300).
--
-- Each delete names the values the upgrade inserted, so a value somebody
-- added later survives the downgrade. The foreign keys are RESTRICT by
-- default, so a row still used by a session, a run or a finding stops the
-- downgrade instead of being taken out from under it. That is the intended
-- behaviour: the rows go only while nothing points at them.
--
-- No BEGIN or COMMIT: Alembic runs the revision in one transaction.

DELETE FROM payment_statuses
    WHERE name IN ('created', 'paid', 'failed');

DELETE FROM payment_provider_kinds
    WHERE name IN ('real', 'promo');

DELETE FROM finding_kinds
    WHERE name IN ('untranslated', 'number', 'meaning', 'omission',
                   'addition', 'terminology', 'style', 'format', 'source');

DELETE FROM run_statuses
    WHERE name IN ('queued', 'running', 'done', 'failed');

DELETE FROM run_kinds
    WHERE name IN ('translate', 'align', 'fix', 'check', 'judge',
                   'calibrate', 'source_check');

DELETE FROM run_types
    WHERE name IN ('translation', 'evaluation');

DELETE FROM criteria
    WHERE name IN ('meaning', 'completeness', 'data', 'naturalness',
                   'flow', 'clean');

DELETE FROM session_statuses
    WHERE name IN ('created', 'running', 'done', 'failed');

DELETE FROM tool_roles
    WHERE name IN ('translator', 'fixer', 'judge', 'checker', 'splitter');

DELETE FROM vendor_kinds
    WHERE name IN ('llm', 'machine_translator', 'script', 'human');

DELETE FROM vendor_types
    WHERE name IN ('deterministic', 'nondeterministic');

DELETE FROM segment_kinds
    WHERE name IN ('heading', 'paragraph', 'list_item', 'table', 'image');

DELETE FROM document_formats
    WHERE name IN ('form', 'file');

-- The ISO 639-1 codes of the upgrade, the same list in the same order.
DELETE FROM languages WHERE code IN (
    'aa', 'ab', 'af', 'ak', 'sq', 'am', 'ar', 'an', 'hy', 'as', 'av',
    'ae', 'ay', 'az', 'ba', 'bm', 'eu', 'be', 'bn', 'bi', 'bs', 'br',
    'bg', 'my', 'ca', 'ch', 'ce', 'zh', 'cu', 'cv', 'kw', 'co', 'cr',
    'cs', 'da', 'dv', 'nl', 'dz', 'en', 'eo', 'et', 'ee', 'fo', 'fj',
    'fi', 'fr', 'fy', 'ff', 'ka', 'de', 'gd', 'ga', 'gl', 'gv', 'el',
    'gn', 'gu', 'ht', 'ha', 'he', 'hz', 'hi', 'ho', 'hr', 'hu', 'ig',
    'is', 'io', 'ii', 'iu', 'ie', 'ia', 'id', 'ik', 'it', 'jv', 'ja',
    'kl', 'kn', 'ks', 'kr', 'kk', 'km', 'ki', 'rw', 'ky', 'kv', 'kg',
    'ko', 'kj', 'ku', 'lo', 'la', 'lv', 'li', 'ln', 'lt', 'lb', 'lu',
    'lg', 'mk', 'mh', 'ml', 'mi', 'mr', 'ms', 'mg', 'mt', 'mn', 'na',
    'nv', 'nr', 'nd', 'ng', 'ne', 'nn', 'nb', 'no', 'ny', 'oc', 'oj',
    'or', 'om', 'os', 'pa', 'fa', 'pi', 'pl', 'pt', 'ps', 'qu', 'rm',
    'ro', 'rn', 'ru', 'sg', 'sa', 'si', 'sk', 'sl', 'se', 'sm', 'sn',
    'sd', 'so', 'st', 'es', 'sc', 'sr', 'ss', 'su', 'sw', 'sv', 'ty',
    'ta', 'tt', 'te', 'tg', 'tl', 'th', 'bo', 'ti', 'to', 'tn', 'ts',
    'tk', 'tr', 'tw', 'ug', 'uk', 'ur', 'uz', 've', 'vi', 'vo', 'cy',
    'wa', 'wo', 'xh', 'yi', 'yo', 'za', 'zu'
);
