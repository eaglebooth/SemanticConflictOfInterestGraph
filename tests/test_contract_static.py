import ast
import json
import os
import pytest

CONTRACT_PATH = os.path.join(os.path.dirname(__file__), "..", "contracts", "SemanticConflictOfInterestGraph.py")


def test_exact_header_lines():
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        lines = f.readlines()
    assert len(lines) >= 3, "Contract must have at least 3 lines"
    assert lines[0].strip() == "# v0.2.16", f"Line 1 mismatch: {lines[0]}"
    assert lines[1].strip() == '# { "Depends": "py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6" }', f"Line 2 mismatch: {lines[1]}"
    assert lines[2].strip() == "from genlayer import *", f"Line 3 mismatch: {lines[2]}"


def test_pure_ascii_scan():
    with open(CONTRACT_PATH, "rb") as f:
        content = f.read()
    for idx, byte_val in enumerate(content):
        assert byte_val < 128, f"Non-ASCII byte {byte_val} at position {idx}"


def test_ast_parse():
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source, filename=CONTRACT_PATH)
    assert tree is not None, "AST parse failed"


def test_custom_programmatic_consensus_is_used_for_llm_output():
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        source = f.read()
    assert "gl.vm.run_nondet_unsafe(run, validate)" in source
    assert "def validate(leader_result) -> bool:" in source
    assert "_consensus_projection(leader_payload)" in source
    assert "_consensus_projection(validator_payload)" in source
    assert "gl.eq_principle.prompt_comparative(" not in source
    assert "gl.eq_principle.strict_eq(run)" not in source


def test_no_frontend_or_payable_surface():
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        source = f.read()
    forbidden_terms = [
        "payable",
        "msg.value",
        "React",
        "useState",
        "useEffect",
        "package.json",
        "<html>",
        "<div>",
    ]
    for term in forbidden_terms:
        assert term not in source, f"Forbidden term found: {term}"


def test_storage_and_public_api_schema():
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source, filename=CONTRACT_PATH)
    
    contract_class = None
    dataclasses = []
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            if node.name == "Contract":
                contract_class = node
            else:
                dataclasses.append(node.name)

    assert contract_class is not None, "Contract class not found"
    assert "PolicyRecord" in dataclasses
    assert "EntityRecord" in dataclasses
    assert "DisclosureRecord" in dataclasses
    assert "EdgeRecord" in dataclasses
    assert "AssignmentCheckRecord" in dataclasses
    assert "DiagnosticRecord" in dataclasses

    public_methods = [
        n.name for n in contract_class.body if isinstance(n, ast.FunctionDef)
    ]
    required_writes = [
        "create_policy",
        "register_entity",
        "record_disclosure",
        "attest_disclosure",
        "activate_disclosure",
        "revoke_disclosure",
        "check_assignment",
    ]
    required_views = [
        "get_policy",
        "get_entity",
        "get_entity_by_key",
        "get_disclosure",
        "get_edge",
        "get_edge_by_id",
        "get_diagnostic",
        "get_assignment_check",
        "get_matched_edge",
        "get_counts",
    ]
    for w in required_writes:
        assert w in public_methods, f"Missing write method {w}"
    for v in required_views:
        assert v in public_methods, f"Missing view method {v}"


def _get_contract_date_validator():
    with open(CONTRACT_PATH, "r", encoding="utf-8") as f:
        source = f.read()
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == "_is_valid_iso_date":
            code = compile(ast.Module(body=[node], type_ignores=[]), "<string>", "exec")
            ns = {}
            exec(code, ns)
            return ns["_is_valid_iso_date"]
    raise RuntimeError("_is_valid_iso_date function not found in contract")


@pytest.mark.parametrize("invalid_date", [
    "2026/08/20",
    "2026-02-30",
    "20-08-2026",
    "2026-13-01",
    "invalid-date",
    "",
    "2026-00-10",
])
def test_malformed_iso_dates_rejected(invalid_date):
    validator = _get_contract_date_validator()
    assert not validator(invalid_date), f"Expected {invalid_date} to be invalid"
