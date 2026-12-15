"""The owner's rules for the repository layer, checked on the code itself.

A function of src/repo is a docstring and one return of one helper call,
with the connection first. That shape cannot hold a decision, a loop, a
second statement or a commit, so the rules do not rest on review alone.
"""
import ast
from pathlib import Path

REPO_DIR = Path(__file__).resolve().parents[1] / "src" / "repo"
HELPERS = {"fetch_one", "fetch_all", "run_many"}
HELPER_MODULE = "rows.py"


def repo_functions():
    """Yield (location, function node) for every function of the layer."""
    for path in sorted(REPO_DIR.glob("*.py")):
        if path.name == HELPER_MODULE:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                yield "src/repo/%s:%d %s" % (path.name, node.lineno, node.name), node


def body_without_docstring(node):
    body = list(node.body)
    first = body[0] if body else None
    if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)):
        return body[1:]
    return body


def helper_calls(node):
    return [
        call.func.id for call in ast.walk(node)
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name)
        and call.func.id in HELPERS
    ]


def test_the_layer_has_functions_to_check():
    assert len(list(repo_functions())) >= 10


def test_the_connection_is_the_first_parameter():
    for where, node in repo_functions():
        assert node.args.args and node.args.args[0].arg == "conn", where


def test_a_function_is_a_docstring_and_one_returned_statement():
    for where, node in repo_functions():
        assert ast.get_docstring(node), where
        body = body_without_docstring(node)
        assert len(body) == 1 and isinstance(body[0], ast.Return), where
        assert isinstance(body[0].value, ast.Call), where
        assert helper_calls(node) == [body[0].value.func.id], where


def test_the_first_argument_of_the_statement_is_the_connection():
    for where, node in repo_functions():
        call = body_without_docstring(node)[0].value
        assert isinstance(call.args[0], ast.Name) and call.args[0].id == "conn", where


def test_no_function_touches_the_transaction_or_opens_a_connection():
    forbidden = {"commit", "rollback", "close", "connect", "transaction"}
    for path in sorted(REPO_DIR.glob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        used = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
        assert not (used & forbidden), "src/repo/%s" % path.name
