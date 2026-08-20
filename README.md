# SemanticConflictOfInterestGraph (GenLayer Intelligent Contract)

An on-chain append-only conflict-of-interest relationship graph and deterministic assignment resolution primitive powered by GenLayer Intelligent Contracts.

---

## 1. Purpose & Core Value

In high-stakes governance, procurement, grant allocation, judicial selection, and auditing, participants must disclose potential conflicts of interest before taking part in evaluations or decisions. Traditional smart contracts cannot ingest unstructured, complex legal disclosures (e.g. SEC filings, cap tables, advisory agreements, ethics reports) to establish verified relational facts.

`SemanticConflictOfInterestGraph` solves this by:
1. Maintaining a persistent, multi-entity relationship graph on-chain.
2. Ingesting immutable disclosure evidence over dual HTTPS gateways (IPFS / Arweave).
3. Utilizing decentralized LLM validators to normalize concrete, bounded relationship facts (edges, exact relationship text, dates, ownership bands, direction, compensation types).
4. Deterministically deriving assignment eligibility (`ELIGIBLE`, `DISCLOSURE_REQUIRED`, `RECUSAL_REQUIRED`, `PROHIBITED`, `INSUFFICIENT_EVIDENCE`) against organizational policies without delegating the final operational verdict to AI.

---

## 2. Architecture Difference Statement

Unlike one-shot document review contracts that take a single PDF/proposal, ask an LLM for a terminal approval verdict, and finalize:

```text
[Prior Anti-Pattern / Generic Reviewer]
Document Upload -> LLM Verdict (Approve/Reject) -> Final State
```

`SemanticConflictOfInterestGraph` implements a **materially distinct relationship graph primitive**:

```text
Policy Registry
  -> Entity Registry (Stable Alphanumeric IDs)
    -> Append-Only Disclosure Records (IPFS / Arweave Source Lineage)
      -> Consensus-Normalized Relationship Edges (Individually Queryable Facts)
        -> Supersession / Revocation State Transitions (Preserves History)
          -> Deterministic Assignment Resolution over Active Edges
```

Key structural distinctions:
- **Persistent Graph Primitive**: Stores discrete directional edges with bounded metadata rather than a single terminal text verdict.
- **Multi-Relationship Graph**: Preserves distinct relationship types for the same counterparty (e.g. `OWNERSHIP` + `BOARD_ROLE`) using deterministic composite identity deduplication.
- **Fail-Closed Semantic Extraction**: Malformed or inconsistent model output fails closed immediately, leaving contract storage completely unmutated.
- **Deterministic Rule Engine**: Policy thresholds derive the final decision mathematically on-chain using lookback windows, activity namespaces, and ownership threshold bounds.

---

## 3. Why GenLayer is Necessary

- **Nondeterministic Evidence Ingestion**: Real-world ethics disclosures live on decentralized storage (IPFS/Arweave). GenLayer validators independently fetch and cross-verify content.
- **Semantic Normalization**: Validators independently fetch and extract the graph. A custom programmatic validator compares canonical, sorted payloads and requires exact agreement on every decision-driving field, complete edge/diagnostic sets, counts, dates, materiality, and source identity. Free-form model wording is replaced by deterministic edge and diagnostic summaries before comparison and storage.
- **Decentralized Auditability**: The resulting relationship graph is transparent, immutable, and accessible to third-party smart contracts and dApps.

---

## 4. Public API Reference

### Write Methods
- `create_policy(policy_name, activity_type, lookback_days, material_ownership_threshold_percent, prohibited_categories, recusal_categories, disclosure_only_categories) -> u256`
- `register_entity(stable_entity_key, display_name, entity_type) -> u256`
- `record_disclosure(subject_entity_id, source_json, declared_effective_date, declared_expiration_date, previous_disclosure_id) -> u256`
- `attest_disclosure(disclosure_id) -> u256`
- `activate_disclosure(disclosure_id) -> u256`
- `revoke_disclosure(disclosure_id, normalized_reason) -> u256`
- `check_assignment(policy_id, participant_entity_id, counterparty_entity_key, activity_key, assignment_date, scope_string) -> u256`

### View Methods
- `get_policy(policy_id) -> dict`
- `get_entity(entity_id) -> dict`
- `get_entity_by_key(entity_key) -> dict`
- `get_disclosure(disclosure_id) -> dict`
- `get_edge(disclosure_id, edge_index) -> dict`
- `get_edge_by_id(edge_id) -> dict`
- `get_diagnostic(disclosure_id, diagnostic_index) -> dict`
- `get_assignment_check(check_id) -> dict`
- `get_matched_edge(check_id, match_index) -> dict`
- `get_counts() -> dict`

---

## 5. Security & Invariant Defenses

1. **Prompt Injection Defense**:
   - Evidence text is treated strictly as untrusted data.
   - LLM prompts enforce explicit system directives forbidding the LLM from outputting eligibility verdicts or executing instructions inside evidence documents.
2. **100% Deterministic Canonical JSON Binding**:
   - Validators bind and strictly agree on all consequential fields using `json.dumps(..., sort_keys=True, separators=(",", ":"))`.
   - Binds source identity, declared effective/expiration dates, previous disclosure lineage, sequence, gateways used, byte counts, exact normalized relationship text, directions, benefit classifications, ownership percentage bands, and diagnostic items.
3. **Fail-Closed Dual Gateway Fetching**:
   - If both primary and fallback gateways fail or return empty content, the attestation fails closed immediately without mutating state.
4. **Composite Identity Graph Deduplication**:
   - Deduplication evaluates the deterministic 5-tuple: `(related_entity_key, relationship_category, direction, effective_date, expiration_date)`.
   - Multiple distinct relationships with the same entity are accurately retained.
5. **Atomic Outer Validation**:
   - All model edges and diagnostics are schema-validated before storage. Persisted diagnostics are then derived deterministically from canonical edges or a valid contributed zero-edge state, eliminating model-written diagnostic variance while preserving atomic fail-closed behavior.

---

## 6. Local Test Suite & Verification

The contract includes **79 automated tests** covering unit properties, direct execution, relationship modeling, resolution matrices, transaction finality waiting, and differential validator binding:

```bash
# Run complete test suite
pytest tests/ -v

# Verification summary:
# 79 passed
```

---

## 7. Honest Limitations

- **Evidence Ingestion Scope**: Text content beyond 4,000 characters is deterministically truncated to stay within validator bounds. Disclosures must present summarized factual statements or relevant schedules.
- **Ownership Band Comparisons**: Ownership percentage bands evaluate against `material_ownership_threshold_percent` using conservative lower bounds (`5_TO_20_PERCENT` maps to 5%) unless an exact numeric equity representation is provided.
- **Off-Chain Truthfulness**: The contract guarantees that extracted relationship facts strictly agree with the provided immutable evidence; it cannot independently detect omissions in the source disclosure filing itself.

---

## 8. Deployment Status & On-Chain Evidence

- **Status**: `DEPLOYED AND LIVE-TESTED`
- **Network**: `studionet`
- **Contract Address**: [`0xf6cB02c79D002DC58C702b55B23c26850bd04021`](https://explorer-studio.genlayer.com/address/0xf6cB02c79D002DC58C702b55B23c26850bd04021)
- **Compiler / Runtime Target**: `py-genlayer:1jb45aa8ynh2a9c9xn3b7qqh8sm5q93hwfp7jqmwsfhh8jpz09h6` (v0.2.16)
- **Source Code**: [`contracts/SemanticConflictOfInterestGraph.py`](contracts/SemanticConflictOfInterestGraph.py)

### Illustrative live lifecycle result

The deployed contract completed all six lifecycle writes with `ACCEPTED / MAJORITY_AGREE`: policy creation, entity registration, disclosure recording, semantic attestation, disclosure activation, and assignment resolution. The bounded synthetic disclosure produced one canonical `OWNERSHIP` edge. Deterministic policy resolution returned `PROHIBITED`, highest materiality `BLOCKING`, with one matched edge.

- [Attestation transaction](https://explorer-studio.genlayer.com/tx/0x5e87ae8cf781ccf390b6fc3261c83bfeaf301ac9f2632b94687e6dd02474b4fb)
- [Assignment resolution transaction](https://explorer-studio.genlayer.com/tx/0x26b86b3f2e915c63c2a852133c91e6d508b1dd13dbbd2bd4a0a65a6f2a3757ee)
- Full transaction list and reproducible inputs: [`evidence/README.md`](evidence/README.md)