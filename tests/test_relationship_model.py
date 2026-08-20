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


def test_multiple_edges_from_one_disclosure(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-MULTI", "Multi-Interest Person", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-MULTI", CID_A), "2026-01-01", "2026-12-31", 0)

    mock_edges = [
        {
            "related_entity_key": "ENT-ORG-ALPHA",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "OWNERSHIP",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "15% equity interest in Alpha Corp",
            "benefit_type": "EQUITY",
            "ownership_percentage_band": "5_TO_20_PERCENT",
            "materiality_band": "BLOCKING",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 3,
        },
        {
            "related_entity_key": "ENT-VENDOR-BETA",
            "related_entity_type": "VENDOR",
            "relationship_category": "EMPLOYMENT",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Part-time software consultant",
            "benefit_type": "CONSULTING_FEES",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 2,
        },
        {
            "related_entity_key": "ENT-ORG-GAMMA",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "DONATION",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Annual charitable benefactor",
            "benefit_type": "GRANT",
            "ownership_percentage_band": "NONE",
            "materiality_band": "LOW",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 1,
        },
    ]
    mock_diags = [
        {"diagnostic_key": "OWNERSHIP_DOC", "category": "RELATIONSHIP_FACT", "severity": "BLOCKING", "normalized_text": "Cap table verified", "contributed": True},
        {"diagnostic_key": "EMPLOYMENT_DOC", "category": "RELATIONSHIP_FACT", "severity": "MATERIAL", "normalized_text": "W-2 verified", "contributed": True},
        {"diagnostic_key": "DONATION_DOC", "category": "RELATIONSHIP_FACT", "severity": "LOW", "normalized_text": "Receipt verified", "contributed": True},
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "Alpha Corp 15%, Beta consultant, Gamma donor."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": mock_edges, "diagnostics": mock_diags}))

    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    disc_data = contract.get_disclosure(disc_id)
    assert disc_data["edge_count"] == "3"

    edge_0 = contract.get_edge(disc_id, 0)
    assert edge_0["related_entity_key"] == "ENT-ORG-ALPHA"
    assert edge_0["relationship_category"] == "OWNERSHIP"
    assert edge_0["materiality"] == "3"

    edge_1 = contract.get_edge(disc_id, 1)
    assert edge_1["related_entity_key"] == "ENT-ORG-GAMMA"
    assert edge_1["relationship_category"] == "DONATION"
    assert edge_1["materiality"] == "1"

    edge_2 = contract.get_edge(disc_id, 2)
    assert edge_2["related_entity_key"] == "ENT-VENDOR-BETA"
    assert edge_2["relationship_category"] == "EMPLOYMENT"
    assert edge_2["materiality"] == "2"


def test_exact_edge_and_diagnostic_count_reconciliation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-RECON", "Reconciliation Person", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-RECON", CID_A), "2026-01-01", "2026-12-31", 0)

    mock_edges = [
        {
            "related_entity_key": "ENT-ORG-E1",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "BOARD_ROLE",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Board member E1",
            "benefit_type": "DIRECTOR_FEES",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 2,
        },
        {
            "related_entity_key": "ENT-ORG-E2",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "ADVISORY_ROLE",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Advisor E2",
            "benefit_type": "CONSULTING_FEES",
            "ownership_percentage_band": "NONE",
            "materiality_band": "LOW",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 1,
        }
    ]
    mock_diags = [
        {"diagnostic_key": "D1", "category": "RELATIONSHIP_FACT", "severity": "MATERIAL", "normalized_text": "D1 text", "contributed": True},
        {"diagnostic_key": "D2", "category": "RELATIONSHIP_FACT", "severity": "LOW", "normalized_text": "D2 text", "contributed": False},
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "E1 and E2 facts."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": mock_edges, "diagnostics": mock_diags}))

    contract.attest_disclosure(disc_id)
    disc_data = contract.get_disclosure(disc_id)
    assert disc_data["edge_count"] == "2"
    assert disc_data["diagnostic_count"] == "2"
    counts = contract.get_counts()
    assert counts["edge_count"] == "2"
    assert counts["diagnostic_count"] == "2"

    d0 = contract.get_diagnostic(disc_id, 0)
    assert d0["diagnostic_key"] == "EDGE_FACT_1"
    assert d0["category"] == "RELATIONSHIP_FACT"
    assert d0["severity"] == "MATERIAL"
    assert d0["normalized_text"] == "DIAG|EDGE_FACT_1|RELATIONSHIP_FACT|MATERIAL|1"
    assert d0["contributed"] is True

    d1 = contract.get_diagnostic(disc_id, 1)
    assert d1["diagnostic_key"] == "EDGE_FACT_2"
    assert d1["severity"] == "LOW"
    assert d1["contributed"] is True

    with pytest.raises(Exception, match="Diagnostic index out of bounds"):
        contract.get_diagnostic(disc_id, 2)


def test_get_diagnostic_auditable_and_isolated(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-ISO", "Isolation Tester", "PERSON")
    disc_1 = contract.record_disclosure(ent_id, _source("FILING-ISO1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)

    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing body."})
    direct_vm.mock_llm(r".*", json.dumps({
        "edges": [],
        "diagnostics": [{"diagnostic_key": "DIAG_DISC1", "category": "TIMELINE", "severity": "LOW", "normalized_text": "Disc 1 text", "contributed": True}]
    }))
    contract.attest_disclosure(disc_1)

    disc_2 = contract.record_disclosure(ent_id, _source("FILING-ISO2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    direct_vm.clear_mocks()
    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing body 2."})
    direct_vm.mock_llm(r".*", json.dumps({
        "edges": [],
        "diagnostics": [{"diagnostic_key": "DIAG_DISC2", "category": "DISCLOSURE_QUALITY", "severity": "MATERIAL", "normalized_text": "Disc 2 text", "contributed": True}]
    }))
    contract.attest_disclosure(disc_2)

    diag_1_0 = contract.get_diagnostic(disc_1, 0)
    diag_2_0 = contract.get_diagnostic(disc_2, 0)
    assert diag_1_0["diagnostic_key"] == "NO_EDGE_FACT"
    assert diag_2_0["diagnostic_key"] == "NO_EDGE_FACT"

    with pytest.raises(Exception, match="Diagnostic index out of bounds"):
        contract.get_diagnostic(disc_1, 1)

    with pytest.raises(Exception, match="Disclosure not found"):
        contract.get_diagnostic(999, 0)


def test_exact_composite_identity_deduplication(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DUP", "Deduplication Tester", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-DUP", CID_A), "2026-01-01", "2026-12-31", 0)

    # Identical composite identity: same key, category, direction, and dates -> Deduplicated to 1 edge
    duplicate_edges = [
        {
            "related_entity_key": "ENT-ORG-DUP",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "OWNERSHIP",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Primary ownership statement",
            "benefit_type": "EQUITY",
            "ownership_percentage_band": "5_TO_20_PERCENT",
            "materiality_band": "BLOCKING",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 3,
        },
        {
            "related_entity_key": "ENT-ORG-DUP",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "OWNERSHIP",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Duplicate redundant statement",
            "benefit_type": "EQUITY",
            "ownership_percentage_band": "5_TO_20_PERCENT",
            "materiality_band": "BLOCKING",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 3,
        },
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "Duplicate entries test."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": duplicate_edges, "diagnostics": [{"diagnostic_key": "D_DUP", "category": "RELATIONSHIP_FACT", "severity": "LOW", "normalized_text": "Deduplicated fact", "contributed": True}]}))

    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    disc_data = contract.get_disclosure(disc_id)
    assert disc_data["edge_count"] == "1"


def test_multi_relationship_distinct_categories_preserved(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-MULTI-CAT", "Multi Cat Person", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-MULTI-CAT", CID_A), "2026-01-01", "2026-12-31", 0)

    # Same related entity key, but distinct categories: OWNERSHIP + BOARD_ROLE -> Both preserved!
    multi_edges = [
        {
            "related_entity_key": "ENT-ORG-ACME",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "OWNERSHIP",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Direct equity ownership in Acme",
            "benefit_type": "EQUITY",
            "ownership_percentage_band": "5_TO_20_PERCENT",
            "materiality_band": "BLOCKING",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 3,
        },
        {
            "related_entity_key": "ENT-ORG-ACME",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "BOARD_ROLE",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Compensated board seat at Acme",
            "benefit_type": "DIRECTOR_FEES",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
            "materiality": 2,
        },
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "Multi relationships."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": multi_edges, "diagnostics": [{"diagnostic_key": "D_MULTI", "category": "RELATIONSHIP_FACT", "severity": "MATERIAL", "normalized_text": "Multi facts", "contributed": True}]}))

    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    disc_data = contract.get_disclosure(disc_id)
    assert disc_data["edge_count"] == "2"
    e0 = contract.get_edge(disc_id, 0)
    e1 = contract.get_edge(disc_id, 1)
    assert e0["relationship_category"] == "BOARD_ROLE"
    assert e1["relationship_category"] == "OWNERSHIP"


def test_multi_relationship_different_dates_and_directions_preserved(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DATES-DIR", "Dates and Dir Person", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-DATES-DIR", CID_A), "2024-01-01", "2028-12-31", 0)

    # Same related entity key, same category, but different date periods and directions -> Both preserved!
    distinct_period_edges = [
        {
            "related_entity_key": "ENT-ORG-BETA",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "EMPLOYMENT",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Past employment period 2024-2025",
            "benefit_type": "SALARY",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2024-01-01",
            "expiration_date": "2025-12-31",
            "materiality": 2,
        },
        {
            "related_entity_key": "ENT-ORG-BETA",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "EMPLOYMENT",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Current employment period 2026-2028",
            "benefit_type": "SALARY",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-01-01",
            "expiration_date": "2028-12-31",
            "materiality": 2,
        },
        {
            "related_entity_key": "ENT-ORG-BETA",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "EMPLOYMENT",
            "direction": "RELATED_TO_SUBJECT",
            "normalized_relationship_text": "Opposite direction contractual oversight",
            "benefit_type": "SALARY",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-01-01",
            "expiration_date": "2028-12-31",
            "materiality": 2,
        },
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "Distinct periods and direction."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": distinct_period_edges, "diagnostics": [{"diagnostic_key": "D_DISTINCT", "category": "TIMELINE", "severity": "LOW", "normalized_text": "Distinct periods", "contributed": True}]}))

    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    disc_data = contract.get_disclosure(disc_id)
    assert disc_data["edge_count"] == "3"
    assert contract.get_edge(disc_id, 0)["direction"] == "RELATED_TO_SUBJECT"
    assert contract.get_edge(disc_id, 1)["effective_date"] == "2024-01-01"
    assert contract.get_edge(disc_id, 2)["effective_date"] == "2026-01-01"


def test_expired_edge_excluded_from_matching(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    pol_id = contract.create_policy("Policy Expired", "AUDIT", 90, 5, "OWNERSHIP,EMPLOYMENT", "BOARD_ROLE", "NONE")
    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-EXP", "Expired Rel Tester", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-EXP", CID_A), "2024-01-01", "2027-12-31", 0)

    mock_edges = [
        {
            "related_entity_key": "ENT-ORG-PAST",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "EMPLOYMENT",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Former employment ended Dec 2025",
            "benefit_type": "SALARY",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2024-01-01",
            "expiration_date": "2025-12-31",
            "materiality": 2,
        }
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "Former employment ended Dec 2025."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": mock_edges, "diagnostics": []}))

    contract.attest_disclosure(disc_id)
    contract.activate_disclosure(disc_id)

    check_id = contract.check_assignment(pol_id, ent_id, "ENT-ORG-PAST", "AUDIT-2026", "2026-08-20", "Audit task")
    check_data = contract.get_assignment_check(check_id)
    assert check_data["verdict"] == "ELIGIBLE"
    assert check_data["matched_edge_count"] == "0"
