import json
import pytest

pytest.importorskip("gltest")
import gltest.direct.loader as direct_loader

CONTRACT_PATH = "contracts/SemanticConflictOfInterestGraph.py"
CID_A = "Qm" + ("a" * 44)


@pytest.fixture(autouse=True)
def _fd0_workaround(monkeypatch):
    original = direct_loader._inject_message_to_fd0

    def inject(vm):
        try:
            original(vm)
        except PermissionError:
            pass

    monkeypatch.setattr(direct_loader, "_inject_message_to_fd0", inject)


def _source(source_key, immutable_id):
    return json.dumps({
        "source_key": source_key,
        "source_type": "DISCLOSURE_FILING",
        "kind": "IPFS",
        "immutable_id": immutable_id,
        "primary_url": f"https://one.example/ipfs/{immutable_id}",
        "fallback_url": f"https://two.example/ipfs/{immutable_id}",
    })


def _setup_contract_with_edges(direct_vm, direct_deploy, direct_owner, direct_alice, edges):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    pol_id = contract.create_policy(
        "Standard Ethics Matrix",
        "GRANT_REVIEW",
        365,
        5,
        "OWNERSHIP,LITIGATION",
        "BOARD_ROLE,EMPLOYMENT",
        "FINANCIAL_BENEFIT,DONATION",
    )

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-MATRIX", "Matrix Reviewer", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-MATRIX", CID_A), "2026-01-01", "2026-12-31", 0)

    direct_vm.mock_web(r".*", {"status": 200, "body": "Matrix entities content."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": edges, "diagnostics": []}))

    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)
    return contract, pol_id, ent_id


def test_prohibited_resolution_on_prohibited_category(direct_vm, direct_deploy, direct_owner, direct_alice):
    edges = [{
        "related_entity_key": "ENT-PROHIBITED-CORP",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "OWNERSHIP",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "25% equity ownership",
        "benefit_type": "EQUITY",
        "ownership_percentage_band": "20_TO_50_PERCENT",
        "materiality_band": "BLOCKING",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 3,
    }]
    contract, pol_id, ent_id = _setup_contract_with_edges(direct_vm, direct_deploy, direct_owner, direct_alice, edges)
    c = contract.check_assignment(pol_id, ent_id, "ENT-PROHIBITED-CORP", "GRANT_REVIEW_APP_1", "2026-06-01", "Scope")
    r = contract.get_assignment_check(c)
    assert r["verdict"] == "PROHIBITED"
    assert r["verdict_code"] == "4"
    assert r["highest_materiality"] == "BLOCKING"
    assert r["matched_edge_count"] == "1"


def test_recusal_required_resolution_on_recusal_category(direct_vm, direct_deploy, direct_owner, direct_alice):
    edges = [{
        "related_entity_key": "ENT-RECUSAL-CORP",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "BOARD_ROLE",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Advisory board seat",
        "benefit_type": "DIRECTOR_FEES",
        "ownership_percentage_band": "NONE",
        "materiality_band": "MATERIAL",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 2,
    }]
    contract, pol_id, ent_id = _setup_contract_with_edges(direct_vm, direct_deploy, direct_owner, direct_alice, edges)
    c = contract.check_assignment(pol_id, ent_id, "ENT-RECUSAL-CORP", "GRANT_REVIEW_APP_2", "2026-06-01", "Scope")
    r = contract.get_assignment_check(c)
    assert r["verdict"] == "RECUSAL_REQUIRED"
    assert r["verdict_code"] == "3"
    assert r["highest_materiality"] == "MATERIAL"
    assert r["matched_edge_count"] == "1"


def test_disclosure_required_resolution_on_disclosure_category(direct_vm, direct_deploy, direct_owner, direct_alice):
    edges = [{
        "related_entity_key": "ENT-DISCLOSE-CORP",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "DONATION",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Minor university fellowship donation",
        "benefit_type": "GRANT",
        "ownership_percentage_band": "NONE",
        "materiality_band": "LOW",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 1,
    }]
    contract, pol_id, ent_id = _setup_contract_with_edges(direct_vm, direct_deploy, direct_owner, direct_alice, edges)
    c = contract.check_assignment(pol_id, ent_id, "ENT-DISCLOSE-CORP", "GRANT_REVIEW_APP_3", "2026-06-01", "Scope")
    r = contract.get_assignment_check(c)
    assert r["verdict"] == "DISCLOSURE_REQUIRED"
    assert r["verdict_code"] == "2"
    assert r["highest_materiality"] == "LOW"
    assert r["matched_edge_count"] == "1"


def test_eligible_resolution_when_counterparty_unrelated(direct_vm, direct_deploy, direct_owner, direct_alice):
    edges = [{
        "related_entity_key": "ENT-OTHER-CORP",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "OWNERSHIP",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Ownership in another corp",
        "benefit_type": "EQUITY",
        "ownership_percentage_band": "5_TO_20_PERCENT",
        "materiality_band": "BLOCKING",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 3,
    }]
    contract, pol_id, ent_id = _setup_contract_with_edges(direct_vm, direct_deploy, direct_owner, direct_alice, edges)
    c = contract.check_assignment(pol_id, ent_id, "ENT-CLEAN-CORP", "GRANT_REVIEW_APP_4", "2026-06-01", "Scope")
    r = contract.get_assignment_check(c)
    assert r["verdict"] == "ELIGIBLE"
    assert r["verdict_code"] == "1"
    assert r["highest_materiality"] == "NONE"
    assert r["matched_edge_count"] == "0"


def test_insufficient_evidence_when_no_active_disclosure(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    pol_id = contract.create_policy("Policy No Disc", "GRANT_REVIEW", 365, 5, "OWNERSHIP", "BOARD_ROLE", "NONE")
    direct_vm.sender = direct_alice
    ent_no_disc = contract.register_entity("ENT-PERSON-NODISC", "No Disclosure Entity", "PERSON")

    c = contract.check_assignment(pol_id, ent_no_disc, "ENT-SOME-CORP", "GRANT_REVIEW_TASK_1", "2026-06-01", "Scope")
    assert contract.get_assignment_check(c)["verdict"] == "INSUFFICIENT_EVIDENCE"


def test_insufficient_evidence_when_disclosure_expired(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    pol_id = contract.create_policy("Policy Exp Disc", "GRANT_REVIEW", 365, 5, "OWNERSHIP", "BOARD_ROLE", "NONE")
    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-EXPDISC", "Expired Disclosure Entity", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-EXPDISC", CID_A), "2025-01-01", "2025-12-31", 0)

    direct_vm.mock_web(r".*", {"status": 200, "body": "Clean filing."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": [], "diagnostics": [{"diagnostic_key": "NO_CONFLICT", "category": "DISCLOSURE_QUALITY", "severity": "LOW", "normalized_text": "No conflicts found", "contributed": True}]}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    check_id = contract.check_assignment(pol_id, ent_id, "ENT-SOME-CORP", "GRANT_REVIEW_TASK_1", "2026-08-20", "Scope")
    assert contract.get_assignment_check(check_id)["verdict"] == "INSUFFICIENT_EVIDENCE"


def test_activity_type_mismatch_raises_user_error(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    pol_id = contract.create_policy("Procurement Only", "PROCUREMENT_REVIEW", 365, 5, "OWNERSHIP", "BOARD_ROLE", "NONE")
    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-ACT", "Activity Tester", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-ACT", CID_A), "2026-01-01", "2026-12-31", 0)
    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing body"})
    direct_vm.mock_llm(r".*", json.dumps({"edges": [], "diagnostics": [{"diagnostic_key": "NO_CONFLICT", "category": "DISCLOSURE_QUALITY", "severity": "LOW", "normalized_text": "No conflicts found", "contributed": True}]}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    with pytest.raises(Exception, match="Activity key does not match policy activity type"):
        contract.check_assignment(pol_id, ent_id, "ENT-VENDOR-A", "GRANT_REVIEW_UNAUTHORIZED", "2026-06-01", "Scope")


def test_lookback_days_window_inclusion_and_exclusion(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    # Policy with 90-day lookback window
    pol_id = contract.create_policy("Lookback Policy", "AUDIT", 90, 5, "FORMER_EMPLOYMENT", "NONE", "NONE")
    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-LB", "Lookback Auditor", "PERSON")

    disc_id = contract.record_disclosure(ent_id, _source("FILING-LB", CID_A), "2026-01-01", "2026-12-31", 0)
    # Edge expired on 2026-05-01
    edges = [{
        "related_entity_key": "ENT-TARGET-CORP",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "FORMER_EMPLOYMENT",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Former Senior Consultant",
        "benefit_type": "SALARY",
        "ownership_percentage_band": "NONE",
        "materiality_band": "MATERIAL",
        "effective_date": "2025-01-01",
        "expiration_date": "2026-05-01",
        "materiality": 2,
    }]
    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing body"})
    direct_vm.mock_llm(r".*", json.dumps({"edges": edges, "diagnostics": []}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    # 1. Check at 2026-06-01 (31 days past expiration -> within 90-day lookback) -> PROHIBITED
    c1 = contract.check_assignment(pol_id, ent_id, "ENT-TARGET-CORP", "AUDIT_2026_Q2", "2026-06-01", "Scope")
    r1 = contract.get_assignment_check(c1)
    assert r1["verdict"] == "PROHIBITED"
    assert r1["matched_edge_count"] == "1"

    # 2. Check at 2026-10-01 (153 days past expiration -> outside 90-day lookback) -> ELIGIBLE
    c2 = contract.check_assignment(pol_id, ent_id, "ENT-TARGET-CORP", "AUDIT_2026_Q4", "2026-10-01", "Scope")
    r2 = contract.get_assignment_check(c2)
    assert r2["verdict"] == "ELIGIBLE"
    assert r2["matched_edge_count"] == "0"


def test_material_ownership_threshold_escalation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    # Policy with 5% ownership threshold: ownership is in disclosure_only list, but >5% threshold escalates to RECUSAL
    pol_id = contract.create_policy("Threshold Policy", "GRANT_REVIEW", 365, 5, "LITIGATION", "BOARD_ROLE", "OWNERSHIP")
    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-OWNER", "Equity Holder", "PERSON")

    disc_id = contract.record_disclosure(ent_id, _source("FILING-OWN", CID_A), "2026-01-01", "2026-12-31", 0)
    # Edge with 10% ownership (5_TO_20_PERCENT band)
    edges = [{
        "related_entity_key": "ENT-STARTUP-X",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "OWNERSHIP",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "10% founder equity grant",
        "benefit_type": "EQUITY",
        "ownership_percentage_band": "5_TO_20_PERCENT",
        "materiality_band": "MATERIAL",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 2,
    }]
    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing body"})
    direct_vm.mock_llm(r".*", json.dumps({"edges": edges, "diagnostics": []}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    c = contract.check_assignment(pol_id, ent_id, "ENT-STARTUP-X", "GRANT_REVIEW_SERIES_A", "2026-06-01", "Scope")
    r = contract.get_assignment_check(c)
    assert r["verdict"] == "RECUSAL_REQUIRED", "Ownership >= 5% must escalate above disclosure-only to RECUSAL_REQUIRED"
    assert r["verdict_code"] == "3"


def test_activity_type_namespacing_and_delimiters(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    pol_id = contract.create_policy("Audit Only", "AUDIT", 30, 5, "OWNERSHIP", "BOARD_ROLE", "NONE")
    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-ACT-NAMES", "Namespacing Tester", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-NAMES", CID_A), "2026-01-01", "2026-12-31", 0)
    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing body"})
    direct_vm.mock_llm(r".*", json.dumps({"edges": [], "diagnostics": [{"diagnostic_key": "NO_CONFLICT", "category": "DISCLOSURE_QUALITY", "severity": "LOW", "normalized_text": "No conflicts found", "contributed": True}]}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    # 1. Exact match -> SUCCESS
    contract.check_assignment(pol_id, ent_id, "ENT-CORP-A", "AUDIT", "2026-06-01", "Scope")

    # 2. Delimited match: '-' -> SUCCESS
    contract.check_assignment(pol_id, ent_id, "ENT-CORP-A", "AUDIT-2026", "2026-06-01", "Scope")

    # 3. Delimited match: '_' -> SUCCESS
    contract.check_assignment(pol_id, ent_id, "ENT-CORP-A", "AUDIT_FINANCIAL", "2026-06-01", "Scope")

    # 4. Delimited match: ':' -> SUCCESS
    contract.check_assignment(pol_id, ent_id, "ENT-CORP-A", "AUDIT:Q3", "2026-06-01", "Scope")

    # 5. Delimited match: '/' -> SUCCESS
    contract.check_assignment(pol_id, ent_id, "ENT-CORP-A", "AUDIT/INTERNAL", "2026-06-01", "Scope")

    # 6. Invalid non-delimited extension (AUDITXYZ) -> Reverts with UserError
    with pytest.raises(Exception, match="Activity key does not match policy activity type"):
        contract.check_assignment(pol_id, ent_id, "ENT-CORP-A", "AUDITXYZ", "2026-06-01", "Scope")


def test_lookback_boundary_zero_and_exact_days(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    # 1. Policy with lookback_days = 0
    pol_0 = contract.create_policy("Zero Lookback", "AUDIT", 0, 5, "OWNERSHIP", "BOARD_ROLE", "NONE")
    # 2. Policy with lookback_days = 10
    pol_10 = contract.create_policy("10 Day Lookback", "AUDIT", 10, 5, "BOARD_ROLE", "NONE", "NONE")

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-BOUND-LB", "Bound Lookback", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-BOUND-LB", CID_A), "2026-01-01", "2026-12-31", 0)

    # Edge expiring on 2026-06-10
    edge = [{
        "related_entity_key": "ENT-CORP-BOUND",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "BOARD_ROLE",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Board role",
        "benefit_type": "DIRECTOR_FEES",
        "ownership_percentage_band": "NONE",
        "materiality_band": "MATERIAL",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-06-10",
        "materiality": 2,
    }]
    direct_vm.mock_web(r".*", {"status": 200, "body": "Body"})
    direct_vm.mock_llm(r".*", json.dumps({"edges": edge, "diagnostics": []}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    # For zero lookback: on 2026-06-11 (1 day after expiration), days_expired = 1 > 0 -> Excluded -> ELIGIBLE
    c_zero = contract.check_assignment(pol_0, ent_id, "ENT-CORP-BOUND", "AUDIT", "2026-06-11", "Scope")
    assert contract.get_assignment_check(c_zero)["verdict"] == "ELIGIBLE"

    # For 10-day lookback: on 2026-06-20 (exact 10 days after expiration), days_expired = 10 <= 10 -> Included -> PROHIBITED
    c_exact = contract.check_assignment(pol_10, ent_id, "ENT-CORP-BOUND", "AUDIT", "2026-06-20", "Scope")
    assert contract.get_assignment_check(c_exact)["verdict"] == "PROHIBITED"

    # For 10-day lookback: on 2026-06-21 (11 days after expiration, lookback+1), days_expired = 11 > 10 -> Excluded -> ELIGIBLE
    c_past = contract.check_assignment(pol_10, ent_id, "ENT-CORP-BOUND", "AUDIT", "2026-06-21", "Scope")
    assert contract.get_assignment_check(c_past)["verdict"] == "ELIGIBLE"


def test_ownership_threshold_lower_bound_comparisons(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    # 5_TO_20_PERCENT band has lower bound of 5%
    # Policy A: threshold = 5% (equal to lower bound) -> escalates
    pol_equal = contract.create_policy("Equal Threshold", "AUDIT", 30, 5, "LITIGATION", "BOARD_ROLE", "OWNERSHIP")
    # Policy B: threshold = 6% (above lower bound 5) -> does NOT escalate by threshold
    pol_above = contract.create_policy("Above Threshold", "AUDIT", 30, 6, "LITIGATION", "BOARD_ROLE", "OWNERSHIP")

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-BOUND-OWN", "Bound Ownership", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-BOUND-OWN", CID_A), "2026-01-01", "2026-12-31", 0)

    edge = [{
        "related_entity_key": "ENT-STARTUP-BOUND",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "OWNERSHIP",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Minor equity stake in startup",
        "benefit_type": "EQUITY",
        "ownership_percentage_band": "5_TO_20_PERCENT",
        "materiality_band": "LOW",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 1,
    }]
    direct_vm.mock_web(r".*", {"status": 200, "body": "Body"})
    direct_vm.mock_llm(r".*", json.dumps({"edges": edge, "diagnostics": []}))
    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    # Check against Policy A (threshold 5% == band min 5%) -> Escalates to RECUSAL_REQUIRED
    c_eq = contract.check_assignment(pol_equal, ent_id, "ENT-STARTUP-BOUND", "AUDIT", "2026-06-01", "Scope")
    assert contract.get_assignment_check(c_eq)["verdict"] == "RECUSAL_REQUIRED"

    # Check against Policy B (threshold 6% > band min 5%) -> Stays at DISCLOSURE_REQUIRED
    c_ab = contract.check_assignment(pol_above, ent_id, "ENT-STARTUP-BOUND", "AUDIT", "2026-06-01", "Scope")
    assert contract.get_assignment_check(c_ab)["verdict"] == "DISCLOSURE_REQUIRED"
