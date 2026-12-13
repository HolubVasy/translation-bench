-- The reference rows of every enumeration in the schema (AB#300).
--
-- The wiki page "Translator interview diagrams" names these tables as
-- reference tables and says a migration fills them, so this is that
-- migration. A new value later is a new row, never a change to the schema
-- and never a plain string in the row that uses it.
--
-- Every name here is lower case with an underscore, because it is a code the
-- application matches on, not a label on a screen. The description is the one
-- line a reader needs; comment is left empty for whoever has something to add.
--
-- No BEGIN or COMMIT: Alembic runs the revision in one transaction.

-- ------------------------------------------------------------- documents --

INSERT INTO document_formats (name, description) VALUES
    ('form', 'Text typed into the form on the site'),
    ('file', 'A file the visitor uploaded, pdf or docx');

-- A table and an image are segments too, so no part of a document is
-- dropped without a trace. An image is stored and counted, not translated.
INSERT INTO segment_kinds (name, description) VALUES
    ('heading', 'A section heading'),
    ('paragraph', 'A paragraph of running text'),
    ('list_item', 'One item of a list'),
    ('table', 'A table, kept whole'),
    ('image', 'An image, stored and counted, not translated yet');

-- ----------------------------------------------------------------- tools --

INSERT INTO vendor_types (name, description) VALUES
    ('deterministic', 'The same input gives the same result'),
    ('nondeterministic', 'The same input may give a different result');

INSERT INTO vendor_kinds (vendor_type_id, name, description)
SELECT t.id, v.name, v.description
FROM (VALUES
    ('llm', 'A large language model behind an API',
     'nondeterministic'),
    ('machine_translator', 'A machine translation service',
     'deterministic'),
    ('script', 'Our own code: the splitter, the checks, the arithmetic',
     'deterministic'),
    ('human', 'A person, the visitor included',
     'nondeterministic')
) AS v (name, description, type_name)
JOIN vendor_types AS t ON t.name = v.type_name;

-- A tool has no role of its own: the role is set per session in
-- session_tools, so the same model can translate in one session and judge
-- in another.
INSERT INTO tool_roles (name, description) VALUES
    ('translator', 'Translates the segments of the cut'),
    ('fixer', 'Proofreads a translation another tool produced'),
    ('judge', 'Scores the translations and reports what is wrong'),
    ('checker', 'Runs the deterministic checks over a translation'),
    ('splitter', 'Cuts a document into segments');

-- -------------------------------------------------------------- sessions --

INSERT INTO session_statuses (name, description) VALUES
    ('created', 'The row exists, no run has started'),
    ('running', 'At least one run is in flight'),
    ('done', 'Every run has finished'),
    ('failed', 'A run failed and the session cannot go on');

-- The six criteria of skills/judge.md, in the order the judge is asked for
-- them. src/judge.py and src/aggregate.py hold the same six names.
INSERT INTO criteria (name, description) VALUES
    ('meaning',
     'Every statement kept, negation, modality and who did what included'),
    ('completeness', 'Nothing omitted and nothing added'),
    ('data', 'Numbers, dates, names and links match the source exactly'),
    ('naturalness', 'Reads like the target language, no calque'),
    ('flow', 'Coherent, good rhythm, consistent terminology'),
    ('clean', 'No untranslated fragments, no meta-text, placeholders kept');

-- ------------------------------------------------------------------ runs --

-- The two classes of work. What differs is where the result lands: a run of
-- type translation gives run_outputs, one of type evaluation gives scores
-- and findings. The type is also the guard on scores and findings.
INSERT INTO run_types (name, description) VALUES
    ('translation', 'Produces text for the segments of the cut'),
    ('evaluation', 'Produces scores and findings about other runs');

INSERT INTO run_kinds (run_type_id, name, description)
SELECT t.id, k.name, k.description
FROM (VALUES
    ('translate', 'One tool translates the whole cut',
     'translation'),
    ('align', 'The visitor own translation laid onto the segments',
     'translation'),
    ('fix', 'A translation proofread by another tool',
     'translation'),
    ('check', 'The deterministic checks over one translation',
     'evaluation'),
    ('judge', 'A judge scores the translations of the session',
     'evaluation'),
    ('calibrate', 'A judge reads a copy with planted errors',
     'evaluation'),
    ('source_check', 'The file is checked against the extracted text',
     'evaluation')
) AS k (name, description, type_name)
JOIN run_types AS t ON t.name = k.type_name;

-- A run is queued before the tool is called, so a row exists while
-- started_at is still empty. A failed run keeps its row and the repeat is a
-- new run.
INSERT INTO run_statuses (name, description) VALUES
    ('queued', 'The row exists, the tool has not been called'),
    ('running', 'The call is in flight'),
    ('done', 'The call returned and the output is stored'),
    ('failed', 'The call failed; the repeat is a new run');

-- -------------------------------------------------- findings and scores --

-- The eight kinds a judge may report are the "type" values of
-- skills/judge.md, so a judge reply can be stored as it arrives. source is
-- the ninth, reported by the source check, which no judge sees.
-- The mechanical check reports through the same kinds: numbers as number,
-- a glossary miss as terminology, residue as untranslated, a lost segment
-- as omission, a broken list as format.
INSERT INTO finding_kinds (name, description) VALUES
    ('untranslated', 'A fragment left in the source language'),
    ('number', 'A number, unit or date changed or lost'),
    ('meaning', 'Meaning distorted: flipped negation, wrong relation'),
    ('omission', 'Content missing'),
    ('addition', 'Content added that is not in the source'),
    ('terminology', 'A wrong or inconsistent term'),
    ('style', 'Unnatural phrasing or broken flow'),
    ('format', 'Broken structure: headings, lists, markup'),
    ('source', 'The source itself is damaged, found before translation');

-- -------------------------------------------------------------- payments --

-- A promo code goes through the same path as a payment: a payment row with
-- the promo provider and amount 0. The funnel counts paid only where the
-- provider kind is real, so money and promo never mix in the numbers.
INSERT INTO payment_provider_kinds (name, description) VALUES
    ('real', 'A provider that moves money'),
    ('promo', 'A code that unlocks the same thing for nothing');

INSERT INTO payment_statuses (name, description) VALUES
    ('created', 'The payment was started, no answer yet'),
    ('paid', 'The provider confirmed the money arrived'),
    ('failed', 'The provider refused or the visitor gave up');

-- ------------------------------------------------------------- languages --

-- The whole ISO 639-1 list, 183 codes, names in English only, taken from the
-- Library of Congress list at
-- https://www.loc.gov/standards/iso639-2/ISO-639-2_utf-8.txt and read as the
-- 639-1 column of it. Every language is offered and nothing is restricted:
-- which pairs people actually ask for is read from the sessions they start,
-- not decided here. Two names are spelled without their diacritics, Bokmal
-- and Volapuk, because this repository is ASCII only.
--
-- language_pairs stays empty on purpose. It is the record of which pairs
-- have been benchmarked, and at launch none has been, so every pair reads
-- as not benchmarked.

INSERT INTO languages (code, name) VALUES
    ('aa', 'Afar'),
    ('ab', 'Abkhazian'),
    ('af', 'Afrikaans'),
    ('ak', 'Akan'),
    ('sq', 'Albanian'),
    ('am', 'Amharic'),
    ('ar', 'Arabic'),
    ('an', 'Aragonese'),
    ('hy', 'Armenian'),
    ('as', 'Assamese'),
    ('av', 'Avaric'),
    ('ae', 'Avestan'),
    ('ay', 'Aymara'),
    ('az', 'Azerbaijani'),
    ('ba', 'Bashkir'),
    ('bm', 'Bambara'),
    ('eu', 'Basque'),
    ('be', 'Belarusian'),
    ('bn', 'Bengali'),
    ('bi', 'Bislama'),
    ('bs', 'Bosnian'),
    ('br', 'Breton'),
    ('bg', 'Bulgarian'),
    ('my', 'Burmese'),
    ('ca', 'Catalan'),
    ('ch', 'Chamorro'),
    ('ce', 'Chechen'),
    ('zh', 'Chinese'),
    ('cu', 'Church Slavic'),
    ('cv', 'Chuvash'),
    ('kw', 'Cornish'),
    ('co', 'Corsican'),
    ('cr', 'Cree'),
    ('cs', 'Czech'),
    ('da', 'Danish'),
    ('dv', 'Divehi'),
    ('nl', 'Dutch'),
    ('dz', 'Dzongkha'),
    ('en', 'English'),
    ('eo', 'Esperanto'),
    ('et', 'Estonian'),
    ('ee', 'Ewe'),
    ('fo', 'Faroese'),
    ('fj', 'Fijian'),
    ('fi', 'Finnish'),
    ('fr', 'French'),
    ('fy', 'Western Frisian'),
    ('ff', 'Fulah'),
    ('ka', 'Georgian'),
    ('de', 'German'),
    ('gd', 'Gaelic'),
    ('ga', 'Irish'),
    ('gl', 'Galician'),
    ('gv', 'Manx'),
    ('el', 'Modern Greek (1453-)'),
    ('gn', 'Guarani'),
    ('gu', 'Gujarati'),
    ('ht', 'Haitian'),
    ('ha', 'Hausa'),
    ('he', 'Hebrew'),
    ('hz', 'Herero'),
    ('hi', 'Hindi'),
    ('ho', 'Hiri Motu'),
    ('hr', 'Croatian'),
    ('hu', 'Hungarian'),
    ('ig', 'Igbo'),
    ('is', 'Icelandic'),
    ('io', 'Ido'),
    ('ii', 'Sichuan Yi'),
    ('iu', 'Inuktitut'),
    ('ie', 'Interlingue'),
    ('ia', 'Interlingua (International Auxiliary Language Association)'),
    ('id', 'Indonesian'),
    ('ik', 'Inupiaq'),
    ('it', 'Italian'),
    ('jv', 'Javanese'),
    ('ja', 'Japanese'),
    ('kl', 'Kalaallisut'),
    ('kn', 'Kannada'),
    ('ks', 'Kashmiri'),
    ('kr', 'Kanuri'),
    ('kk', 'Kazakh'),
    ('km', 'Central Khmer'),
    ('ki', 'Kikuyu'),
    ('rw', 'Kinyarwanda'),
    ('ky', 'Kirghiz'),
    ('kv', 'Komi'),
    ('kg', 'Kongo'),
    ('ko', 'Korean'),
    ('kj', 'Kuanyama'),
    ('ku', 'Kurdish'),
    ('lo', 'Lao'),
    ('la', 'Latin'),
    ('lv', 'Latvian'),
    ('li', 'Limburgan'),
    ('ln', 'Lingala'),
    ('lt', 'Lithuanian'),
    ('lb', 'Luxembourgish'),
    ('lu', 'Luba-Katanga'),
    ('lg', 'Ganda'),
    ('mk', 'Macedonian'),
    ('mh', 'Marshallese'),
    ('ml', 'Malayalam'),
    ('mi', 'Maori'),
    ('mr', 'Marathi'),
    ('ms', 'Malay'),
    ('mg', 'Malagasy'),
    ('mt', 'Maltese'),
    ('mn', 'Mongolian'),
    ('na', 'Nauru'),
    ('nv', 'Navajo'),
    ('nr', 'South Ndebele'),
    ('nd', 'North Ndebele'),
    ('ng', 'Ndonga'),
    ('ne', 'Nepali'),
    ('nn', 'Norwegian Nynorsk'),
    ('nb', 'Norwegian Bokmal'),
    ('no', 'Norwegian'),
    ('ny', 'Chichewa'),
    ('oc', 'Occitan (post 1500)'),
    ('oj', 'Ojibwa'),
    ('or', 'Oriya'),
    ('om', 'Oromo'),
    ('os', 'Ossetian'),
    ('pa', 'Panjabi'),
    ('fa', 'Persian'),
    ('pi', 'Pali'),
    ('pl', 'Polish'),
    ('pt', 'Portuguese'),
    ('ps', 'Pushto'),
    ('qu', 'Quechua'),
    ('rm', 'Romansh'),
    ('ro', 'Romanian'),
    ('rn', 'Rundi'),
    ('ru', 'Russian'),
    ('sg', 'Sango'),
    ('sa', 'Sanskrit'),
    ('si', 'Sinhala'),
    ('sk', 'Slovak'),
    ('sl', 'Slovenian'),
    ('se', 'Northern Sami'),
    ('sm', 'Samoan'),
    ('sn', 'Shona'),
    ('sd', 'Sindhi'),
    ('so', 'Somali'),
    ('st', 'Sotho, Southern'),
    ('es', 'Spanish'),
    ('sc', 'Sardinian'),
    ('sr', 'Serbian'),
    ('ss', 'Swati'),
    ('su', 'Sundanese'),
    ('sw', 'Swahili'),
    ('sv', 'Swedish'),
    ('ty', 'Tahitian'),
    ('ta', 'Tamil'),
    ('tt', 'Tatar'),
    ('te', 'Telugu'),
    ('tg', 'Tajik'),
    ('tl', 'Tagalog'),
    ('th', 'Thai'),
    ('bo', 'Tibetan'),
    ('ti', 'Tigrinya'),
    ('to', 'Tonga (Tonga Islands)'),
    ('tn', 'Tswana'),
    ('ts', 'Tsonga'),
    ('tk', 'Turkmen'),
    ('tr', 'Turkish'),
    ('tw', 'Twi'),
    ('ug', 'Uighur'),
    ('uk', 'Ukrainian'),
    ('ur', 'Urdu'),
    ('uz', 'Uzbek'),
    ('ve', 'Venda'),
    ('vi', 'Vietnamese'),
    ('vo', 'Volapuk'),
    ('cy', 'Welsh'),
    ('wa', 'Walloon'),
    ('wo', 'Wolof'),
    ('xh', 'Xhosa'),
    ('yi', 'Yiddish'),
    ('yo', 'Yoruba'),
    ('za', 'Zhuang'),
    ('zu', 'Zulu');
