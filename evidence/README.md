# Evidence: SemanticConflictOfInterestGraph Verification

This document details the local verification results, consensus binding architecture, and manual deployment instructions for `SemanticConflictOfInterestGraph`.

---

## 1. Deployment Status

- **Current Status**: `DEPLOYED AND LIVE-TESTED`
- **Network**: `studionet`
- **Contract Address**: [`0xf6cB02c79D002DC58C702b55B23c26850bd04021`](https://explorer-studio.genlayer.com/address/0xf6cB02c79D002DC58C702b55B23c26850bd04021)
- **Compiler / Runtime Target**: `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6` (v0.2.16)
- **Contract Source**: [`contracts/SemanticConflictOfInterestGraph.py`](../contracts/SemanticConflictOfInterestGraph.py)

### Finalized Studionet lifecycle

The live test used bounded synthetic disclosure evidence and an ephemeral test caller. All six writes reached `ACCEPTED / MAJORITY_AGREE`, and committed state was read back after each transaction.

| Step | Transaction |
| --- | --- |
| Create policy | [`0x0a3368...24bbb`](https://explorer-studio.genlayer.com/tx/0x0a3368584b5da40fc13bbd67d046c1a071b2c1779440bc8cb758e67681524bbb) |
| Register entity | [`0x985e01...7805a`](https://explorer-studio.genlayer.com/tx/0x985e01c062bc9d5cd743268b71b31f473e3c426987e1169408d76d7f3537805a) |
| Record disclosure | [`0xe866d7...db0e0`](https://explorer-studio.genlayer.com/tx/0xe866d707c4c2cf8d01851146750468c2ec8f2e4ec6af4dd9e74be011417db0e0) |
| Attest disclosure | [`0x5e87ae...4b4fb`](https://explorer-studio.genlayer.com/tx/0x5e87ae8cf781ccf390b6fc3261c83bfeaf301ac9f2632b94687e6dd02474b4fb) |
| Activate disclosure | [`0x34c8d9...fdd73a`](https://explorer-studio.genlayer.com/tx/0x34c8d95111df8de107cbe43c3c435d4dd22c1b5b730ee15551ef6d7e84fdd73a) |
| Check assignment | [`0x26b86b...757ee`](https://explorer-studio.genlayer.com/tx/0x26b86b3f2e915c63c2a852133c91e6d508b1dd13dbbd2bd4a0a65a6f2a3757ee) |

**Illustrative real result**: one canonical relationship edge was committed through the primary gateway. Assignment resolution returned `PROHIBITED` (code 4), highest materiality `BLOCKING`, matched category `OWNERSHIP`, and matched edge count 1.

---

## 2. Local Direct Mode Test Suite Verification

The full automated test suite was executed locally using GenLayer Direct Mode with 100% pass rate across **79 comprehensive tests**:

```text
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.1.1, pluggy-1.6.0
rootdir: G:\Genlayer\SemanticConflictOfInterestGraph
plugins: anyio-4.13.0, genlayer-test-0.29.2
collected 79 items

tests/test_atomic_validation.py::test_invalid_edge_fails_closed_and_leaves_storage_untouched PASSED [  1%]
tests/test_atomic_validation.py::test_invalid_diagnostic_fails_closed_and_leaves_storage_untouched PASSED [  2%]
tests/test_contract_static.py::test_exact_header_lines PASSED            [  3%]
tests/test_contract_static.py::test_pure_ascii_scan PASSED               [  5%]
tests/test_contract_static.py::test_ast_parse PASSED                     [  6%]
tests/test_contract_static.py::test_no_frontend_or_payable_surface PASSED [  7%]
tests/test_contract_static.py::test_storage_and_public_api_schema PASSED [  8%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[2026/08/20] PASSED [ 10%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[2026-02-30] PASSED [ 11%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[20-08-2026] PASSED [ 12%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[2026-13-01] PASSED [ 14%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[invalid-date] PASSED [ 15%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[] PASSED [ 16%]
tests/test_contract_static.py::test_malformed_iso_dates_rejected[2026-00-10] PASSED [ 17%]
tests/test_genlayer_direct.py::test_full_lifecycle_and_assignment_resolution PASSED [ 19%]
tests/test_genlayer_direct.py::test_supersession_lineage_deactivates_old_and_activates_new PASSED [ 20%]
tests/test_genlayer_direct.py::test_revocation_without_history_deletion PASSED [ 21%]
tests/test_genlayer_direct.py::test_primary_and_fallback_gateway_routes PASSED [ 23%]
tests/test_genlayer_direct.py::test_unavailable_evidence_fails_closed PASSED [ 24%]
tests/test_genlayer_direct.py::test_oversized_evidence_truncation PASSED [ 25%]
tests/test_genlayer_direct.py::test_prompt_injection_defense_boundary PASSED [ 26%]
tests/test_genlayer_direct.py::test_caller_role_guards_preserve_storage PASSED [ 28%]
tests/test_genlayer_direct.py::test_duplicate_attestation_and_activation_guards PASSED [ 29%]
tests/test_genlayer_direct.py::test_empty_evidence_produces_zero_edges PASSED [ 30%]
tests/test_genlayer_direct.py::test_malformed_llm_json_fails_closed PASSED [ 32%]
tests/test_genlayer_direct.py::test_zero_edges_and_zero_diagnostics_fails_closed PASSED [ 33%]
tests/test_genlayer_direct.py::test_zero_edges_with_contributed_diagnostic_succeeds PASSED [ 34%]
tests/test_genlayer_direct.py::test_policy_bucket_overlap_and_category_validation PASSED [ 35%]
tests/test_genlayer_direct.py::test_empty_revocation_reason_and_bounds PASSED [ 37%]
tests/test_genlayer_direct.py::test_oversized_inputs_rejected PASSED     [ 38%]
tests/test_relationship_model.py::test_multiple_edges_from_one_disclosure PASSED [ 39%]
tests/test_relationship_model.py::test_exact_edge_and_diagnostic_count_reconciliation PASSED [ 41%]
tests/test_relationship_model.py::test_get_diagnostic_auditable_and_isolated PASSED [ 42%]
tests/test_relationship_model.py::test_exact_composite_identity_deduplication PASSED [ 43%]
tests/test_relationship_model.py::test_multi_relationship_distinct_categories_preserved PASSED [ 44%]
tests/test_relationship_model.py::test_multi_relationship_different_dates_and_directions_preserved PASSED [ 46%]
tests/test_relationship_model.py::test_expired_edge_excluded_from_matching PASSED [ 47%]
tests/test_resolution_model.py::test_prohibited_resolution_on_prohibited_category PASSED [ 48%]
tests/test_resolution_model.py::test_recusal_required_resolution_on_recusal_category PASSED [ 50%]
tests/test_resolution_model.py::test_disclosure_required_resolution_on_disclosure_category PASSED [ 51%]
tests/test_resolution_model.py::test_eligible_resolution_when_counterparty_unrelated PASSED [ 52%]
tests/test_resolution_model.py::test_insufficient_evidence_when_no_active_disclosure PASSED [ 53%]
tests/test_resolution_model.py::test_insufficient_evidence_when_disclosure_expired PASSED [ 55%]
tests/test_resolution_model.py::test_activity_type_mismatch_raises_user_error PASSED [ 56%]
tests/test_resolution_model.py::test_lookback_days_window_inclusion_and_exclusion PASSED [ 57%]
tests/test_resolution_model.py::test_material_ownership_threshold_escalation PASSED [ 58%]
tests/test_resolution_model.py::test_activity_type_namespacing_and_delimiters PASSED [ 60%]
tests/test_resolution_model.py::test_lookback_boundary_zero_and_exact_days PASSED [ 61%]
tests/test_resolution_model.py::test_ownership_threshold_lower_bound_comparisons PASSED [ 62%]
tests/test_tx_waiter.py::test_waiter_pending_to_finalized_success PASSED [ 64%]
tests/test_tx_waiter.py::test_waiter_pending_to_genvm_error PASSED       [ 65%]
tests/test_tx_waiter.py::test_waiter_pending_to_rejected PASSED          [ 66%]
tests/test_tx_waiter.py::test_waiter_pending_to_canceled PASSED          [ 67%]
tests/test_tx_waiter.py::test_waiter_pending_to_undetermined PASSED      [ 69%]
tests/test_tx_waiter.py::test_waiter_evm_status_1_but_genlayer_pending_then_finalized PASSED [ 70%]
tests/test_tx_waiter.py::test_waiter_evm_status_0_reverts_immediately PASSED [ 71%]
tests/test_tx_waiter.py::test_waiter_timeout_when_never_reaches_terminal PASSED [ 73%]
tests/test_tx_waiter.py::test_poll_state_predicate_arrives_after_initial_delay PASSED [ 74%]
tests/test_tx_waiter.py::test_poll_state_predicate_timeout PASSED        [ 75%]
tests/test_validator_binding.py::test_differential_source_key_mutation PASSED [ 76%]
tests/test_validator_binding.py::test_differential_source_type_mutation PASSED [ 78%]
tests/test_validator_binding.py::test_differential_immutable_id_mutation PASSED [ 79%]
tests/test_validator_binding.py::test_differential_gateway_used_mutation PASSED [ 80%]
tests/test_validator_binding.py::test_differential_fetched_chars_and_truncation_mutation PASSED [ 82%]
tests/test_validator_binding.py::test_differential_related_entity_key_mutation PASSED [ 83%]
tests/test_validator_binding.py::test_differential_related_entity_type_mutation PASSED [ 84%]
tests/test_validator_binding.py::test_differential_relationship_category_mutation PASSED [ 85%]
tests/test_validator_binding.py::test_differential_direction_mutation PASSED [ 87%]
tests/test_validator_binding.py::test_relationship_text_is_canonicalized_from_bound_fields PASSED [ 88%]
tests/test_validator_binding.py::test_differential_benefit_type_mutation PASSED [ 89%]
tests/test_validator_binding.py::test_differential_ownership_percentage_band_mutation PASSED [ 91%]
tests/test_validator_binding.py::test_differential_materiality_band_and_code_mutation PASSED [ 92%]
tests/test_validator_binding.py::test_differential_effective_and_expiration_dates_mutation PASSED [ 93%]
tests/test_validator_binding.py::test_differential_diagnostic_key_and_category_mutation PASSED [ 94%]
tests/test_validator_binding.py::test_differential_diagnostic_severity_text_and_contributed_mutation PASSED [ 96%]
tests/test_validator_binding.py::test_differential_edge_count_and_diagnostic_count_mutation PASSED [ 97%]
tests/test_validator_binding.py::test_differential_declared_effective_and_expiration_date_mutation PASSED [ 98%]
tests/test_validator_binding.py::test_differential_previous_disclosure_and_sequence_mutation PASSED [100%]

============================= 79 passed ==============================
```

---

## 3. Consensus Binding Architecture

The contract implements **100% Deterministic Canonical JSON Binding** (`json.dumps(..., sort_keys=True, separators=(",", ":"))`). Validators agree on the exact semantic facts, edge narratives, benefit classifications, ownership bands, date ranges, and diagnostic items:

```json
{
  "declared_effective_date": "2026-01-01",
  "declared_expiration_date": "NONE",
  "diagnostic_count": 1,
  "diagnostics": [
    {
      "category": "DISCLOSURE_QUALITY",
      "contributed": true,
      "diagnostic_key": "FACT_VERIFICATION",
      "normalized_text": "Audited disclosure statement",
      "severity": "LOW"
    }
  ],
  "disclosure_id": "1",
  "edge_count": 1,
  "edges": [
    {
      "benefit_type": "EQUITY",
      "contributed_flag": true,
      "direction": "SUBJECT_TO_RELATED",
      "effective_date": "2026-01-01",
      "evidence_source_key": "ETHICS-DISCLOSURE-2026-Q3",
      "expiration_date": "NONE",
      "materiality": 3,
      "materiality_band": "BLOCKING",
      "normalized_relationship_text": "Alice Chen holds 12% direct equity ownership in Apex Defense Solutions LLC",
      "ownership_percentage_band": "5_TO_20_PERCENT",
      "related_entity_key": "ENT-VENDOR-APEX-DEFENSE",
      "related_entity_type": "VENDOR",
      "relationship_category": "OWNERSHIP"
    }
  ],
  "fallback_url": "https://gateway.ipfs.io/ipfs/QmProcurement...",
  "fetched_chars": 1240,
  "gateway_used": "PRIMARY",
  "immutable_id": "QmProcurement...",
  "kind": "IPFS",
  "previous_disclosure_id": "0",
  "primary_url": "https://cloudflare-ipfs.com/ipfs/QmProcurement...",
  "sequence": "1",
  "source_key": "ETHICS-DISCLOSURE-2026-Q3",
  "source_type": "DISCLOSURE_FILING",
  "status": "SUCCESS",
  "subject_entity_id": "1",
  "subject_key": "ENT-PERSON-ALICE-100",
  "truncated": false
}
```

---

## 4. Manual Deployment & Live Verification Workflow

1. **Deploy Contract**:
   * Open GenLayer Studio.
   * Paste the hardened contract code from [`contracts/SemanticConflictOfInterestGraph.py`](../contracts/SemanticConflictOfInterestGraph.py).
   * Deploy the contract to Studionet (Chain ID 61999) and note the new address.
2. **Upload Immutable Evidence**:
   * Manually pin [`samples/procurement-conflict.json`](../samples/procurement-conflict.json) to IPFS or Arweave.
3. **Execute Safe Lifecycle Verification**:
   * Export the environment variables:
     ```bash
     export TARGET_CONTRACT="0xYourNewContractAddress"
     export EVIDENCE_KIND="IPFS"
     export EVIDENCE_IMMUTABLE_ID="QmYourActualCID"
     export EVIDENCE_PRIMARY_URL="https://your-primary-gateway/ipfs/QmYourActualCID"
     export EVIDENCE_FALLBACK_URL="https://your-fallback-gateway/ipfs/QmYourActualCID"
     python scripts/test_user_contract.py
     ```
   * The script executes preflight checks, writes all 6 transactions, polls real GenLayer terminal finality, verifies non-empty `validator_signature`, confirms `edge_count >= 1`, and resolves the assignment check.
