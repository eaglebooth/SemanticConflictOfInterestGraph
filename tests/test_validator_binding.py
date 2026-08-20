import json
import pytest

pytest.importorskip("gltest")
import gltest.direct.loader as direct_loader

CONTRACT_PATH = "contracts/SemanticConflictOfInterestGraph.py"


@pytest.fixture(autouse=True)
def _fd0_workaround(monkeypatch):
    original = direct_loader._inject_message_to_fd0

    def inject(vm):
        try:
            original(vm)
        except PermissionError:
            pass

    monkeypatch.setattr(direct_loader, "_inject_message_to_fd0", inject)


def _source(source_key, immutable_id, source_type="DISCLOSURE_FILING", kind="IPFS"):
    return json.dumps({
        "source_key": source_key,
        "source_type": source_type,
        "kind": kind,
        "immutable_id": immutable_id,
        "primary_url": f"https://one.example/ipfs/{immutable_id}",
        "fallback_url": f"https://two.example/ipfs/{immutable_id}",
    })


def _base_edge():
    return {
        "related_entity_key": "ENT-ORG-ACME",
        "related_entity_type": "ORGANIZATION",
        "relationship_category": "BOARD_ROLE",
        "direction": "SUBJECT_TO_RELATED",
        "normalized_relationship_text": "Board director at Acme Corp",
        "benefit_type": "DIRECTOR_FEES",
        "ownership_percentage_band": "1_TO_5_PERCENT",
        "materiality_band": "MATERIAL",
        "effective_date": "2026-01-01",
        "expiration_date": "2026-12-31",
        "materiality": 2,
    }


def _run_attestation(direct_vm, contract, disc_id, edge_dict=None, diag_dict=None, web_body="Filing body content."):
    direct_vm.clear_mocks()
    direct_vm.mock_web(r".*", {"status": 200, "body": web_body})
    edges = [edge_dict] if edge_dict is not None else []
    diags = [diag_dict] if diag_dict is not None else []
    direct_vm.mock_llm(r".*", json.dumps({"edges": edges, "diagnostics": diags}))
    contract.attest_disclosure(disc_id)
    return contract.get_disclosure(disc_id)["validator_signature"]


def test_differential_source_key_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-SK", "SourceKey Tester", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("SOURCE-ALPHA", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    disc_2 = contract.record_disclosure(ent_id, _source("SOURCE-BETA", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge())

    assert sig_1 != sig_2
    assert '"source_key":"SOURCE-ALPHA"' in sig_1
    assert '"source_key":"SOURCE-BETA"' in sig_2


def test_differential_source_type_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-ST", "SourceType Tester", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("SRC-1", "Qm" + ("1" * 44), source_type="DISCLOSURE_FILING"), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    disc_2 = contract.record_disclosure(ent_id, _source("SRC-1", "Qm" + ("2" * 44), source_type="GOVERNMENT_ETHICS_REPORT"), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge())

    assert sig_1 != sig_2
    assert '"source_type":"DISCLOSURE_FILING"' in sig_1
    assert '"source_type":"GOVERNMENT_ETHICS_REPORT"' in sig_2


def test_differential_immutable_id_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-IMMUT", "Immutable Tester", "PERSON")

    cid_1 = "Qm" + ("a" * 44)
    cid_2 = "Qm" + ("b" * 44)

    disc_1 = contract.record_disclosure(ent_id, _source("SRC", cid_1), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    disc_2 = contract.record_disclosure(ent_id, _source("SRC", cid_2), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge())

    assert sig_1 != sig_2
    assert f'"immutable_id":"{cid_1}"' in sig_1
    assert f'"immutable_id":"{cid_2}"' in sig_2


def test_differential_gateway_used_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-GW", "Gateway Tester", "PERSON")

    # Primary route succeeds
    disc_1 = contract.record_disclosure(ent_id, _source("SRC-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    direct_vm.clear_mocks()
    direct_vm.mock_web(r"https://one\.example/.*", {"status": 200, "body": "Primary body."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": [_base_edge()], "diagnostics": []}))
    contract.attest_disclosure(disc_1)
    sig_1 = contract.get_disclosure(disc_1)["validator_signature"]

    # Fallback route succeeds
    disc_2 = contract.record_disclosure(ent_id, _source("SRC-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    direct_vm.clear_mocks()
    direct_vm.mock_web(r"https://one\.example/.*", {"status": 500, "body": ""})
    direct_vm.mock_web(r"https://two\.example/.*", {"status": 200, "body": "Fallback body."})
    direct_vm.mock_llm(r".*", json.dumps({"edges": [_base_edge()], "diagnostics": []}))
    contract.attest_disclosure(disc_2)
    sig_2 = contract.get_disclosure(disc_2)["validator_signature"]

    assert sig_1 != sig_2
    assert '"gateway_used":"PRIMARY"' in sig_1
    assert '"gateway_used":"FALLBACK"' in sig_2


def test_differential_fetched_chars_and_truncation_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-CHARS", "Chars Tester", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("SRC-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge(), web_body="Short text.")

    disc_2 = contract.record_disclosure(ent_id, _source("SRC-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge(), web_body="Longer text content that has different character count.")

    assert sig_1 != sig_2
    assert '"fetched_chars":11' in sig_1


def test_differential_related_entity_key_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFF1", "Diff Tester 1", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["related_entity_key"] = "ENT-ORG-BETA"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert "ENT-ORG-ACME" in sig_1
    assert "ENT-ORG-BETA" in sig_2


def test_differential_related_entity_type_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFF1T", "Diff Tester 1T", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["related_entity_type"] = "VENDOR"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert '"related_entity_type":"ORGANIZATION"' in sig_1
    assert '"related_entity_type":"VENDOR"' in sig_2


def test_differential_relationship_category_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFF2", "Diff Tester 2", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["relationship_category"] = "OWNERSHIP"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert "BOARD_ROLE" in sig_1
    assert "OWNERSHIP" in sig_2


def test_differential_direction_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFDIR", "Diff Dir", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["direction"] = "BIDIRECTIONAL"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert '"direction":"SUBJECT_TO_RELATED"' in sig_1
    assert '"direction":"BIDIRECTIONAL"' in sig_2


def test_relationship_text_is_canonicalized_from_bound_fields(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFF3", "Diff Tester 3", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["normalized_relationship_text"] = "Different wording with the same structured fields"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    canonical = "EDGE|ENT-ORG-ACME|ORGANIZATION|BOARD_ROLE|SUBJECT_TO_RELATED|DIRECTOR_FEES|1_TO_5_PERCENT|MATERIAL|2026-01-01|2026-12-31"
    assert canonical in sig_1
    assert canonical in sig_2
    assert "Board director at Acme Corp" not in sig_1
    assert "Different wording" not in sig_2


def test_differential_benefit_type_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFBEN", "Diff Ben", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["benefit_type"] = "EQUITY"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert '"benefit_type":"DIRECTOR_FEES"' in sig_1
    assert '"benefit_type":"EQUITY"' in sig_2


def test_differential_ownership_percentage_band_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFOWN", "Diff Own", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["ownership_percentage_band"] = "20_TO_50_PERCENT"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert '"ownership_percentage_band":"1_TO_5_PERCENT"' in sig_1
    assert '"ownership_percentage_band":"20_TO_50_PERCENT"' in sig_2


def test_differential_materiality_band_and_code_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFMAT", "Diff Mat", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["materiality"] = 3
    edge_mut["materiality_band"] = "BLOCKING"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert '"materiality":2' in sig_1
    assert '"materiality":3' in sig_2


def test_differential_effective_and_expiration_dates_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFDATE", "Diff Date", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    edge_mut = _base_edge()
    edge_mut["expiration_date"] = "2028-12-31"
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, edge_mut)

    assert sig_1 != sig_2
    assert '"expiration_date":"2026-12-31"' in sig_1
    assert '"expiration_date":"2028-12-31"' in sig_2


def test_differential_diagnostic_key_and_category_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFDIAG", "Diff Diag", "PERSON")

    d1 = {"diagnostic_key": "DIAG-1", "category": "DISCLOSURE_QUALITY", "severity": "LOW", "normalized_text": "Clean", "contributed": True}
    d2 = {"diagnostic_key": "DIAG-2", "category": "TIMELINE", "severity": "MATERIAL", "normalized_text": "Gap", "contributed": False}

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge(), diag_dict=d1)

    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge(), diag_dict=d2)

    assert json.loads(sig_1)["diagnostics"] == json.loads(sig_2)["diagnostics"]
    assert "EDGE_FACT_1" in sig_1
    assert "DIAG-1" not in sig_1
    assert "DIAG-2" not in sig_2


def test_differential_diagnostic_severity_text_and_contributed_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFDIAG2", "Diff Diag 2", "PERSON")

    d1 = {"diagnostic_key": "DIAG-A", "category": "TIMELINE", "severity": "LOW", "normalized_text": "Text A", "contributed": True}
    d2 = {"diagnostic_key": "DIAG-A", "category": "TIMELINE", "severity": "BLOCKING", "normalized_text": "Text B", "contributed": False}

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge(), diag_dict=d1)

    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge(), diag_dict=d2)

    assert json.loads(sig_1)["diagnostics"] == json.loads(sig_2)["diagnostics"]
    assert '"severity":"MATERIAL"' in sig_1
    assert "Text A" not in sig_1
    assert "Text B" not in sig_2


def test_differential_edge_count_and_diagnostic_count_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFCOUNT", "Diff Count", "PERSON")

    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, None, diag_dict={"diagnostic_key": "NO_REL", "category": "DISCLOSURE_QUALITY", "severity": "LOW", "normalized_text": "None", "contributed": True})

    assert sig_1 != sig_2
    assert '"edge_count":1' in sig_1
    assert '"edge_count":0' in sig_2


def test_differential_declared_effective_and_expiration_date_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFDEC", "Diff Declared Dates", "PERSON")

    # disc 1: declared effective 2026-01-01, expiration 2026-12-31
    disc_1 = contract.record_disclosure(ent_id, _source("FILING-1", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())

    # disc 2: declared effective 2026-03-01, expiration NONE
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-2", "Qm" + ("2" * 44)), "2026-03-01", "NONE", 0)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge())

    assert sig_1 != sig_2
    assert '"declared_effective_date":"2026-01-01"' in sig_1
    assert '"declared_effective_date":"2026-03-01"' in sig_2
    assert '"declared_expiration_date":"2026-12-31"' in sig_1
    assert '"declared_expiration_date":"NONE"' in sig_2


def test_differential_previous_disclosure_and_sequence_mutation(direct_vm, direct_deploy, direct_owner, direct_alice):
    direct_vm.check_pickling = True
    direct_vm.strict_mocks = True
    direct_vm.sender = direct_owner
    contract = direct_deploy(CONTRACT_PATH)

    direct_vm.sender = direct_alice
    ent_id = contract.register_entity("ENT-PERSON-DIFFSEQ", "Diff Sequence Person", "PERSON")

    # Root disclosure: previous_disclosure_id = 0, sequence = 1
    disc_1 = contract.record_disclosure(ent_id, _source("FILING-ROOT", "Qm" + ("1" * 44)), "2026-01-01", "2026-12-31", 0)
    sig_1 = _run_attestation(direct_vm, contract, disc_1, _base_edge())
    contract.activate_disclosure(disc_1)

    # Superseding disclosure: previous_disclosure_id = 1, sequence = 2
    disc_2 = contract.record_disclosure(ent_id, _source("FILING-SUPERSEDE", "Qm" + ("2" * 44)), "2026-01-01", "2026-12-31", disc_1)
    sig_2 = _run_attestation(direct_vm, contract, disc_2, _base_edge())

    assert sig_1 != sig_2
    assert '"previous_disclosure_id":"0"' in sig_1
    assert '"previous_disclosure_id":"1"' in sig_2
    assert '"sequence":"1"' in sig_1
    assert '"sequence":"2"' in sig_2
