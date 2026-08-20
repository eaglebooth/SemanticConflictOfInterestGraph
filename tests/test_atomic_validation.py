import json
import pytest

pytest.importorskip("gltest")
import gltest.direct.loader as direct_loader

CONTRACT_PATH = "contracts/SemanticConflictOfInterestGraph.py"
CID_A = "Qm" + ("1" * 44)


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


def test_invalid_edge_fails_closed_and_leaves_storage_untouched(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-ATOMIC-1", "Atomic Tester 1", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-ATOMIC-1", CID_A), "2026-01-01", "2026-12-31", 0)

    # 1 valid edge, but 2nd edge has expiration date before effective date
    mixed_edges = [
        {
            "related_entity_key": "ENT-ORG-VALID",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "BOARD_ROLE",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Valid board role",
            "benefit_type": "DIRECTOR_FEES",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-01-01",
            "expiration_date": "2026-12-31",
        },
        {
            "related_entity_key": "ENT-ORG-INVALID",
            "related_entity_type": "ORGANIZATION",
            "relationship_category": "EMPLOYMENT",
            "direction": "SUBJECT_TO_RELATED",
            "normalized_relationship_text": "Invalid edge with inverted dates",
            "benefit_type": "SALARY",
            "ownership_percentage_band": "NONE",
            "materiality_band": "MATERIAL",
            "effective_date": "2026-06-01",
            "expiration_date": "2026-01-01",  # Expiration before effective date!
        },
    ]

    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing text."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": mixed_edges, "diagnostics": []}))

    with pytest.raises(Exception, match="evaluation status was not SUCCESS"):
        contract.attest_disclosure(disc_id)

    # Zero partial edges or diagnostics must be written
    disc = contract.get_disclosure(disc_id)
    assert disc["lifecycle_status"] == "1"
    assert disc["edge_count"] == "0"
    assert disc["diagnostic_count"] == "0"
    assert disc["validator_signature"] == ""
    assert contract.get_counts()["edge_count"] == "0"
    assert contract.get_counts()["diagnostic_count"] == "0"


def test_invalid_diagnostic_fails_closed_and_leaves_storage_untouched(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-ATOMIC-2", "Atomic Tester 2", "PERSON")
    disc_id = contract.record_disclosure(ent_id, _source("FILING-ATOMIC-2", CID_A), "2026-01-01", "2026-12-31", 0)

    valid_edge = {
        "related_entity_key": "ENT-ORG-VALID",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "BOARD_ROLE",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Valid board role",
        "benefit_type": "DIRECTOR_FEES",
        "ownership_percentage_band": "NONE",
        "materiality_band": "MATERIAL",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
    }
    # Diagnostic with invalid category
    invalid_diag = {
        "diagnostic_key": "D_INVALID",
        "category": "NON_EXISTENT_CATEGORY",
        "severity": "LOW",
        "normalized_text": "Some text",
        "contributed": True,
    }

    direct_vm.mock_web(r".*", {"status": 200, "body": "Filing text."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": [valid_edge], "diagnostics": [invalid_diag]}))

    with pytest.raises(Exception, match="evaluation status was not SUCCESS"):
        contract.attest_disclosure(disc_id)

    # Verification: perfectly unmutated storage
    disc = contract.get_disclosure(disc_id)
    assert disc["lifecycle_status"] == "1"
    assert disc["edge_count"] == "0"
    assert disc["diagnostic_count"] == "0"
    assert contract.get_counts()["edge_count"] == "0"
    assert contract.get_counts()["diagnostic_count"] == "0"
