"""The repository layer: the only code that sends SQL to the database.

The rules are the owner's. tests/test_repo_rules.py checks them on every
function of this package, so they do not depend on a reviewer noticing.

1. One function is one SQL statement.
2. The connection is the first parameter. A function never opens, commits,
   rolls back or closes it. The caller owns the transaction.
3. No decisions. A function does not choose between statements, does not
   loop, does not retry and does not fill in a value. What to store, and
   when, is decided above this layer.
4. A row comes back as a plain dict, a missing row as None, many rows as a
   list of dicts.
5. A function knows its tables and nothing about the pipeline.

Each module covers one part of the schema:

    reference   the reference tables and the languages
    people      users and sign-in codes
    tools       vendors and tools
    documents   documents, cuts and segments
    sessions    sessions, their tools and their criteria
    prompts     the versions of every prompt
    runs        runs and what each run returned per segment
    judgments   findings and scores

rows.py holds the three helpers every function ends in.
"""
