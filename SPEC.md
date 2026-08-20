# Specification: SemanticConflictOfInterestGraph

`SemanticConflictOfInterestGraph` is a production-quality GenLayer Intelligent Contract implementing a decentralized, append-only conflict-of-interest relationship graph and deterministic assignment resolution engine.

---

## 1. Domain Entities & Storage Layout

### 1.1 PolicyRecord
- `policy_id: u256` — Monotonically increasing primary key.
- `owner: str` — Policy administrator address.
- `policy_name: str` — Descriptive policy name (1-64 ASCII chars).
- `activity_type: str` — Whitelisted activity type (`GRANT_REVIEW`, `PROCUREMENT_REVIEW`, `AUDIT`, `CLAIM_ADJUDICATION`, `JURY_SERVICE`, `GOVERNANCE_VOTE`). Enforced against incoming assignment requests via exact match or explicit delimiters (`-`, `_`, `:`, `/`).
- `lookback_days: u256` — Lookback window for historical relationships past expiration date (max 3650 days).
- `material_ownership_threshold_percent: u256` — Minimum percentage threshold triggering automatic severity escalation (e.g. 5%).
- `prohibited_categories: str` — Canonical normalized comma-separated categories triggering `PROHIBITED`.
- `recusal_categories: str` — Canonical normalized comma-separated categories triggering `RECUSAL_REQUIRED`.
- `disclosure_only_categories: str` — Canonical normalized comma-separated categories triggering `DISCLOSURE_REQUIRED`.
- `status: u256` — Policy status (`1 = ACTIVE`, `2 = PAUSED`, `3 = DEPRECATED`).
- `created_at: u256` — Creation timestamp.

### 1.2 EntityRecord
- `entity_id: u256` — Monotonically increasing entity ID.
- `owner: str` — Registrant address authorized to manage disclosures.
- `stable_entity_key: str` — Unique normalized alphanumeric key (e.g. `ENT-PERSON-ALICE-100`).
- `display_name: str` — Human-readable display label (1-128 chars).
- `entity_type: str` — Entity classification (`PERSON`, `ORGANIZATION`, `VENDOR`, `APPLICANT`, `CLAIMANT`, `BENEFICIARY`).
- `status: u256` — Status (`1 = ACTIVE`, `2 = INACTIVE`).
- `disclosure_count: u256` — Number of disclosures recorded.
- `latest_disclosure_id: u256` — Pointer to currently active disclosure (0 if none).
- `registered_at: u256` — Timestamp.

### 1.3 DisclosureRecord
- `disclosure_id: u256` — Primary key.
- `subject_entity_id: u256` — Foreign key referencing subject entity.
- `source_key: str`, `source_type: str`, `kind: str` (`IPFS` / `ARWEAVE`), `immutable_id: str`.
- `primary_url: str`, `fallback_url: str`.
- `declared_effective_date: str` (YYYY-MM-DD), `declared_expiration_date: str` (YYYY-MM-DD or `NONE`).
- `previous_disclosure_id: u256` — Lineage pointer (0 if root, >0 if superseding an existing active disclosure).
- `sequence: u256` — Per-entity disclosure sequence number.
- `lifecycle_status: u256` — `1 = RECORDED`, `2 = ATTESTED`, `3 = ACTIVE`, `4 = SUPERSEDED`, `5 = REVOKED`.
- `edge_count: u256` — Number of normalized edges extracted.
- `revocation_reason: str` — Explicit audit reason if revoked (1-256 chars).
- `attested_at: u256`, `activated_at: u256`, `revoked_at: u256`.
- `validator_signature: str` — Accepted leader JSON after independent extraction and exact programmatic comparison of canonical payloads.
- `gateway_used: str` — Route utilized (`PRIMARY` or `FALLBACK`).
- `fetched_chars: u256` — Total characters retrieved from source.
- `truncated: bool` — Boolean flag indicating evidence body truncation at 4000 chars.
- `diagnostic_count: u256` — Exact count of auditable diagnostic records.
- `evaluation_status: str` — Final execution status (`SUCCESS`).

### 1.4 EdgeRecord
- `edge_id: u256` — Global unique edge ID.
- `disclosure_id: u256`, `subject_entity_id: u256`.
- `related_entity_key: str` — Counterparty entity key.
- `related_entity_type: str` — Counterparty type.
- `relationship_category: str` — (`OWNERSHIP`, `EMPLOYMENT`, `BOARD_ROLE`, `FAMILY`, `FINANCIAL_BENEFIT`, `ADVISORY_ROLE`, `LITIGATION`, `CONTRACTUAL_RELATIONSHIP`, `FORMER_EMPLOYMENT`, `DONATION`, `OTHER_MATERIAL_RELATIONSHIP`).
- `direction: str` — (`SUBJECT_TO_RELATED`, `RELATED_TO_SUBJECT`, `BIDIRECTIONAL`).
- `normalized_relationship_text: str` — Deterministic `EDGE|...` summary derived from the exact bound relationship fields.
- `benefit_type: str` — (`EQUITY`, `SALARY`, `DIRECTOR_FEES`, `CONSULTING_FEES`, `GRANT`, `GIFT`, `NONE`, `OTHER`).
- `ownership_percentage_band: str` — (`NONE`, `LESS_THAN_1_PERCENT`, `1_TO_5_PERCENT`, `5_TO_20_PERCENT`, `20_TO_50_PERCENT`, `GREATER_THAN_50_PERCENT`).
- `materiality_band: str` — (`LOW`, `MATERIAL`, `BLOCKING`).
- `effective_date: str`, `expiration_date: str`.
- `materiality: u256` — Derived deterministically from `materiality_band` (Strategy A: `LOW=1`, `MATERIAL=2`, `BLOCKING=3`).
- `is_active: bool` — Active graph membership flag.
- `contributed_flag: bool` — Diagnostic contribution flag.
- `evidence_source_key: str` — Evidence identifier.

### 1.5 DiagnosticRecord
- `diagnostic_id: u256` — Global unique diagnostic ID.
- `disclosure_id: u256` — Foreign key to parent disclosure.
- `diagnostic_key: str` — Identifier (1-32 chars).
- `category: str` — (`DISCLOSURE_QUALITY`, `RELATIONSHIP_FACT`, `TIMELINE`, `SOURCE_RETRIEVAL`).
- `severity: str` — (`LOW`, `MATERIAL`, `BLOCKING`).
- `normalized_text: str` — Deterministic `DIAG|...` summary derived from the canonical edge, or `NO_EDGE_FACT` after a valid contributed zero-edge reason.
- `contributed: bool` — Strict JSON boolean flag.

---

## 2. Fail-Closed Model Execution & Semantic Validation

1. **Malformed LLM Output Defense**:
   - If model output fails JSON parsing, is not a JSON object root, lacks `edges` or `diagnostics`, contains non-list items, or has missing/oversized/invalid fields, the runner returns a canonical failure payload with `"status": "EVALUATION_FAILED"` and an auditable diagnostic.
   - Outer deterministic contract code raises `UserError`, leaving disclosure in `RECORDED` state with 0 persisted edges, 0 diagnostics, and empty `validator_signature`.
2. **Zero-Edge Policy**:
   - Zero edges with zero diagnostics fails closed.
   - Zero edges succeeds if and only if model output contains at least one valid diagnostic with `contributed: true`; persisted output is normalized to one canonical `NO_EDGE_FACT` record.
3. **Multi-Relationship Graph Preservation & Composite Deduplication**:
   - Multiple distinct relationships between the same subject and related entity (e.g. `OWNERSHIP` and `BOARD_ROLE`) are fully preserved as separate graph edges.
   - Deduplication evaluates the exact 5-tuple composite identity:
     `(related_entity_key, relationship_category, direction, effective_date, expiration_date)`.
   - Distinct categories, directions, or date ranges are preserved as separate queryable edges.

---

## 3. Comprehensive Consensus Binding Matrix

Every consequential and auditable field persisted into contract storage is bound inside the accepted `validator_signature`. Each validator independently fetches and extracts the evidence. Contract code canonicalizes free-form text, sorts edges, derives persisted diagnostics from the canonical edge set (or a valid contributed zero-edge reason), normalizes successful gateway routes for comparison, and requires exact equality of the complete projected payload. No LLM performs the final equivalence judgment. The accepted leader payload is serialized deterministically with `json.dumps(..., sort_keys=True, separators=(",", ":"))`:

| Field | Source | Persisted? | Downstream Effect | Validator Binding Mechanism | Differential Test |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `disclosure_id` | Contract Storage | Yes | Disclosure primary key identity | Bound in canonical signature header | `test_differential_source_key_mutation` |
| `subject_entity_id` / `subject_key` | Storage / Registrant | Yes | Subject identity confirmation | Bound in canonical signature header | `test_differential_source_key_mutation` |
| `source_key` | Caller / Source | Yes | Source identifier provenance | Bound in canonical signature header | `test_differential_source_key_mutation` |
| `source_type` | Caller / Source | Yes | Regulatory source classification | Bound in canonical signature header | `test_differential_source_type_mutation` |
| `kind` / `immutable_id` | Caller / Source | Yes | Content deduplication & integrity | Bound in canonical signature header | `test_differential_immutable_id_mutation` |
| `primary_url` / `fallback_url` | Caller / Source | Yes | Verified dual gateway routes | Bound in canonical signature header | `test_differential_gateway_used_mutation` |
| `declared_effective_date` / `declared_expiration_date` | Caller / Storage | Yes | Lineage time bounds | Bound in canonical signature header | `test_differential_declared_effective_and_expiration_date_mutation` |
| `previous_disclosure_id` / `sequence` | Storage Lineage | Yes | Lineage chain integrity | Bound in canonical signature header | `test_differential_previous_disclosure_and_sequence_mutation` |
| `gateway_used` | Network fetch | Yes | Availability & route auditability | Bound in canonical signature header | `test_differential_gateway_used_mutation` |
| `fetched_chars` / `truncated` | Network fetch | Yes | Data bounding verification | Bound in canonical signature header | `test_differential_fetched_chars_and_truncation_mutation` |
| `edge_count` / `diagnostic_count` | Aggregator | Yes | Index reconciliation | Bound in canonical signature header | `test_differential_edge_count_and_diagnostic_count_mutation` |
| `related_entity_key` | LLM Fact Extractor | Yes | Counterparty matching in `check_assignment` | Bound in edge item of canonical JSON | `test_differential_related_entity_key_mutation` |
| `related_entity_type` | LLM Fact Extractor | Yes | Entity typing & categorization | Bound in edge item of canonical JSON | `test_differential_related_entity_type_mutation` |
| `relationship_category` | LLM Fact Extractor | Yes | Policy rule classification | Bound in edge item of canonical JSON | `test_differential_relationship_category_mutation` |
| `direction` | LLM Fact Extractor | Yes | Relational directional semantics | Bound in edge item of canonical JSON | `test_differential_direction_mutation` |
| `normalized_relationship_text` | Deterministic derivation | Yes | Auditable canonical edge summary | Derived from all bound edge fields and exact-compared | `test_relationship_text_is_canonicalized_from_bound_fields` |
| `benefit_type` | LLM Fact Extractor | Yes | Compensation & equity classification | Bound in edge item of canonical JSON | `test_differential_benefit_type_mutation` |
| `ownership_percentage_band`| LLM Fact Extractor | Yes | `material_ownership_threshold_percent` evaluation | Bound in edge item of canonical JSON | `test_differential_ownership_percentage_band_mutation` |
| `materiality_band` | LLM Fact Extractor | Yes | Canonical source of numeric materiality | Bound in edge item of canonical JSON | `test_differential_materiality_band_and_code_mutation` |
| `effective_date` / `expiration_date` | LLM Fact Extractor | Yes | Temporal bounding & `lookback_days` | Bound in edge item of canonical JSON | `test_differential_effective_and_expiration_dates_mutation` |
| `materiality` (1, 2, 3) | Derived from band | Yes | Severity level override | Bound in edge item of canonical JSON | `test_differential_materiality_band_and_code_mutation` |
| `diagnostics` (key, cat, sev, text, cont) | Deterministic derivation | Yes | Edge/zero-edge audit index | Derived from canonical edges or valid zero-edge state and exact-compared | `test_differential_diagnostic_key_and_category_mutation` |

---

## 4. Policy Resolution Matrix & Deterministic Rules

When `check_assignment(policy_id, participant_id, counterparty_key, activity_key, assignment_date, scope)` is executed:

1. **Activity Type Scope Validation**:
   - `activity_key` must match `policy.activity_type` exactly or have a valid delimiter prefix (`-`, `_`, `:`, `/`). Invalid arbitrary extensions (e.g. `AUDITXYZ`) revert with `UserError("Activity key does not match policy activity type")`.
2. **Disclosure Pre-Check**:
   - If participant has no active disclosure, or active disclosure has expired: return **`INSUFFICIENT_EVIDENCE`** (Code 5).
3. **Active Edge Scan with Lookback Days**:
   - Filter active edges for `edge.related_entity_key == counterparty_key.upper()`.
   - Check date bounds:
     - `edge.effective_date <= assignment_date`.
     - If `edge.expiration_date != "NONE"` and `edge.expiration_date < assignment_date`:
       - Calculate `days_expired = days_between(edge.expiration_date, assignment_date)`.
       - If `days_expired > policy.lookback_days`: exclude edge (outside historical lookback).
       - If `days_expired <= policy.lookback_days`: include edge (within historical lookback window).
4. **Ownership Threshold Evaluation (Conservative Lower-Bound Model)**:
   - Ownership bands are evaluated against `policy.material_ownership_threshold_percent` using conservative lower-bound mapping:
     - `LESS_THAN_1_PERCENT` $\rightarrow 0\%$
     - `1_TO_5_PERCENT` $\rightarrow 1\%$
     - `5_TO_20_PERCENT` $\rightarrow 5\%$
     - `20_TO_50_PERCENT` $\rightarrow 20\%$
     - `GREATER_THAN_50_PERCENT` $\rightarrow 50\%$
   - `is_material_ownership = (edge.relationship_category == "OWNERSHIP" or band_pct > 0) and band_pct >= policy.material_ownership_threshold_percent`.
   - If `category in policy.prohibited_categories` OR `materiality == 3` (BLOCKING) OR (`is_material_ownership` and `threshold > 0` and `"OWNERSHIP" in prohibited_set`): candidate is **`PROHIBITED`** (Code 4).
   - Else if `category in policy.recusal_categories` OR `materiality == 2` (MATERIAL) OR `is_material_ownership`: candidate is **`RECUSAL_REQUIRED`** (Code 3).
   - Else if `category in policy.disclosure_only_categories` OR `materiality == 1` (LOW): candidate is **`DISCLOSURE_REQUIRED`** (Code 2).
5. **Final Resolution**:
   - If 0 matching edges: **`ELIGIBLE`** (Code 1).
   - Otherwise, return highest priority candidate verdict (`PROHIBITED` > `RECUSAL_REQUIRED` > `DISCLOSURE_REQUIRED` > `ELIGIBLE`).
