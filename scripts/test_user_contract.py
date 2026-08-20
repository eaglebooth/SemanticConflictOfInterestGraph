"""
Safe, complete on-chain lifecycle verification script for SemanticConflictOfInterestGraph.

DO NOT RUN AUTOMATICALLY DURING LOCAL DEVELOPMENT.
The user may run this manually after deploying a new contract address to GenLayer Studionet.

Environment Variables:
    TARGET_CONTRACT: Deployed contract address (0x...)
    GENLAYER_PRIVATE_KEY: Optional private key (defaults to funded ephemeral account)
    EVIDENCE_KIND: "IPFS" or "ARWEAVE" (defaults to "IPFS")
    EVIDENCE_IMMUTABLE_ID: CID or Arweave Transaction ID
    EVIDENCE_PRIMARY_URL: HTTPS URL pointing to the immutable evidence
    EVIDENCE_FALLBACK_URL: HTTPS URL on a different gateway pointing to the same artifact
"""

import os
import json
import time
import urllib.request
import genlayer_py


FORBIDDEN_ECHO_HOSTS = {
    "httpbin.org",
    "eu.httpbin.org",
    "postman-echo.com",
    "mockbin.org",
    "echo.free.beeceptor.com",
    "reqres.in",
    "webhook.site",
}


def _extract_host(url: str) -> str:
    if not url.startswith("https://"):
        return ""
    rest = url[8:]
    slash_pos = rest.find("/")
    if slash_pos == -1:
        return rest.lower()
    return rest[:slash_pos].lower()


def preflight_validate_evidence(kind: str, immutable_id: str, primary_url: str, fallback_url: str):
    print("Performing safe preflight validation on immutable evidence sources...", flush=True)
    if kind not in {"IPFS", "ARWEAVE"}:
        raise ValueError(f"EVIDENCE_KIND must be IPFS or ARWEAVE, got: {kind}")
    if not primary_url.startswith("https://") or not fallback_url.startswith("https://"):
        raise ValueError("Both EVIDENCE_PRIMARY_URL and EVIDENCE_FALLBACK_URL must use HTTPS")

    host_pri = _extract_host(primary_url)
    host_fb = _extract_host(fallback_url)

    if not host_pri or not host_fb or host_pri == host_fb:
        raise ValueError("Primary and fallback URLs must have distinct valid origin hosts")

    if host_pri in FORBIDDEN_ECHO_HOSTS or host_fb in FORBIDDEN_ECHO_HOSTS:
        raise ValueError(f"Evidence URLs must not use mock/echo testing hosts: {host_pri}, {host_fb}")

    if not primary_url.endswith(immutable_id) or not fallback_url.endswith(immutable_id):
        raise ValueError(f"Both evidence URLs must end with the immutable ID ({immutable_id})")

    # Fetch and compare contents
    req_pri = urllib.request.Request(primary_url, headers={"User-Agent": "GenLayer-Audit-Verifier/1.0"})
    with urllib.request.urlopen(req_pri, timeout=10) as res_p:
        body_pri = res_p.read().decode("utf-8")

    req_fb = urllib.request.Request(fallback_url, headers={"User-Agent": "GenLayer-Audit-Verifier/1.0"})
    with urllib.request.urlopen(req_fb, timeout=10) as res_f:
        body_fb = res_f.read().decode("utf-8")

    if len(body_pri.strip()) == 0 or len(body_fb.strip()) == 0:
        raise ValueError("One or both evidence endpoints returned empty body")

    if body_pri.strip() != body_fb.strip():
        raise ValueError("Primary and fallback URLs return different content (must represent identical immutable artifact)")

    if "ENT-PERSON-ALICE-100" not in body_pri and "Alice Chen" not in body_pri:
        raise ValueError("Evidence content does not contain expected subject identifiers")

    if "ENT-VENDOR-APEX-DEFENSE" not in body_pri and "Apex Defense" not in body_pri:
        raise ValueError("Evidence content does not contain expected counterparty identifiers")

    print(f"Preflight validation SUCCESS: Verified {len(body_pri)} bytes of immutable evidence across dual gateways.", flush=True)


def safe_call(fn, *args, **kwargs):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            return fn(*args, **kwargs)
        except Exception as e:
            if attempt == max_retries - 1:
                raise e
            time.sleep(2)


def wait_for_genlayer_terminal_state(client, tx_hash, max_retries=120, poll_interval=3):
    print(f"Waiting for tx {tx_hash} to reach terminal GenLayer finality...", flush=True)
    last_status = ""
    for _ in range(max_retries):
        try:
            tx = client.get_transaction(tx_hash)
            status_name = str(tx.get("status_name", "")).upper()
            result_name = str(tx.get("result_name", "")).upper()
            current = status_name + "/" + result_name
            if current != last_status:
                print(f"  GenLayer status: {current}", flush=True)
                last_status = current
            if status_name in {"UNDETERMINED", "CANCELED", "REJECTED", "FAILED"}:
                raise RuntimeError(
                    f"Transaction {tx_hash} failed with terminal status: {current}"
                )
            if status_name in {"ACCEPTED", "FINALIZED"}:
                return tx
        except Exception as e:
            if "not found" not in str(e).lower():
                raise e
        time.sleep(poll_interval)
    raise TimeoutError(f"Transaction {tx_hash} did not reach terminal finality within allotted time.")


def poll_state_predicate(client, target, fn_name, args, predicate, desc, max_retries=20, poll_interval=2):
    for _ in range(max_retries):
        val = safe_call(client.read_contract, address=target, function_name=fn_name, args=args)
        if predicate(val):
            return val
        time.sleep(poll_interval)
    raise TimeoutError(f"State predicate for '{desc}' was not satisfied within allotted time.")


def main():
    target = os.environ.get("TARGET_CONTRACT", "").strip()
    if not target or not target.startswith("0x") or len(target) != 42:
        print("ERROR: Please set TARGET_CONTRACT environment variable with a valid 42-char address.")
        return

    kind = os.environ.get("EVIDENCE_KIND", "IPFS").strip()
    immutable_id = os.environ.get("EVIDENCE_IMMUTABLE_ID", "QmProcurementConflictProof2026XYZ9876543210AlphaBeta").strip()
    url_pri = os.environ.get("EVIDENCE_PRIMARY_URL", "").strip()
    url_fb = os.environ.get("EVIDENCE_FALLBACK_URL", "").strip()

    if not url_pri or not url_fb:
        print("ERROR: EVIDENCE_PRIMARY_URL and EVIDENCE_FALLBACK_URL must be provided.")
        print("Upload samples/procurement-conflict.json to IPFS/Arweave and set these environment variables.")
        return

    # Preflight evidence checks
    preflight_validate_evidence(kind, immutable_id, url_pri, url_fb)

    # Optional private key or ephemeral account
    priv_key = os.environ.get("GENLAYER_PRIVATE_KEY", "").strip()
    if priv_key:
        caller_account = genlayer_py.create_account(private_key=priv_key)
    else:
        caller_account = genlayer_py.create_account()

    client = genlayer_py.create_client(chain=genlayer_py.studionet, account=caller_account)
    print(f"=== VERIFYING ON-CHAIN LIFECYCLE ON: {target} ===", flush=True)
    print(f"Caller Account: {caller_account.address}", flush=True)

    if not priv_key:
        print("Funding caller account with 10 GEN from faucet...", flush=True)
        client.fund_account(caller_account.address, 10_000_000_000_000_000_000)
        time.sleep(4)

    initial_counts = safe_call(client.read_contract, address=target, function_name="get_counts", args=[])
    policy_id = int(initial_counts.get("policy_count", 0)) + 1
    entity_id = int(initial_counts.get("entity_count", 0)) + 1
    disclosure_id = int(initial_counts.get("disclosure_count", 0)) + 1
    check_id = int(initial_counts.get("check_count", 0)) + 1
    subject_key = os.environ.get("TEST_SUBJECT_KEY", "ENT-PERSON-ALICE-100").strip()

    # Step 1: Create Policy    print("\n[Step 1/6] Creating Conflict Policy...", flush=True)
    tx1 = safe_call(
        client.write_contract,
        address=target,
        function_name="create_policy",
        account=caller_account,
        args=[
            "Procurement Ethics Policy 2026",
            "PROCUREMENT_REVIEW",
            365,
            5,
            "OWNERSHIP,LITIGATION",
            "BOARD_ROLE,EMPLOYMENT,FAMILY",
            "FINANCIAL_BENEFIT,ADVISORY_ROLE",
        ]
    )
    wait_for_genlayer_terminal_state(client, tx1)
    policy = poll_state_predicate(
        client, target, "get_policy", [policy_id],
        lambda p: p.get("activity_type") == "PROCUREMENT_REVIEW",
        "Policy creation committed"
    )
    print(f"Policy verified: {policy['policy_name']} (Lookback: {policy['lookback_days']} days)", flush=True)

    # Step 2: Register Entity
    print("\n[Step 2/6] Registering Entity...", flush=True)
    tx2 = safe_call(
        client.write_contract,
        address=target,
        function_name="register_entity",
        account=caller_account,
        args=[
            subject_key,
            "Alice Chen",
            "PERSON"
        ]
    )
    wait_for_genlayer_terminal_state(client, tx2)
    entity = poll_state_predicate(
        client, target, "get_entity", [entity_id],
        lambda e: e.get("stable_entity_key") == subject_key,
        "Entity registration committed"
    )
    print(f"Entity verified: {entity['display_name']} ({entity['stable_entity_key']})", flush=True)

    # Step 3: Record Disclosure
    print("\n[Step 3/6] Recording Disclosure Source...", flush=True)
    source_payload = json.dumps({
        "source_key": "ETHICS-DISCLOSURE-2026-Q3",
        "source_type": "DISCLOSURE_FILING",
        "kind": kind,
        "immutable_id": immutable_id,
        "primary_url": url_pri,
        "fallback_url": url_fb,
    })
    tx3 = safe_call(
        client.write_contract,
        address=target,
        function_name="record_disclosure",
        account=caller_account,
        args=[
            entity_id,
            source_payload,
            "2026-01-01",
            "NONE",
            0
        ]
    )
    wait_for_genlayer_terminal_state(client, tx3)
    disc = poll_state_predicate(
        client, target, "get_disclosure", [disclosure_id],
        lambda d: d.get("lifecycle_status") == "1",
        "Disclosure recorded (status 1)"
    )
    print(f"Disclosure recorded: ID={disc['disclosure_id']}, Status={disc['lifecycle_status']}", flush=True)

    # Step 4: Attest Disclosure
    print("\n[Step 4/6] Attesting Disclosure (Intelligent Consensus)...", flush=True)
    tx4 = safe_call(
        client.write_contract,
        address=target,
        function_name="attest_disclosure",
        account=caller_account,
        args=[disclosure_id]
    )
    wait_for_genlayer_terminal_state(client, tx4)
    disc_after_attest = poll_state_predicate(
        client, target, "get_disclosure", [disclosure_id],
        lambda d: d.get("lifecycle_status") == "2" and int(d.get("edge_count", 0)) >= 1,
        "Disclosure attested with status 2 and edge_count >= 1"
    )
    assert disc_after_attest["validator_signature"] != "", "Validator signature must be non-empty"
    print(f"Attestation verified: Edges={disc_after_attest['edge_count']}, GW={disc_after_attest['gateway_used']}", flush=True)

    # Step 5: Activate Disclosure
    print("\n[Step 5/6] Activating Disclosure into Relationship Graph...", flush=True)
    tx5 = safe_call(
        client.write_contract,
        address=target,
        function_name="activate_disclosure",
        account=caller_account,
        args=[disclosure_id]
    )
    wait_for_genlayer_terminal_state(client, tx5)
    disc_after_act = poll_state_predicate(
        client, target, "get_disclosure", [disclosure_id],
        lambda d: d.get("lifecycle_status") == "3",
        "Disclosure activated (status 3)"
    )
    ent_after_act = poll_state_predicate(
        client, target, "get_entity", [entity_id],
        lambda e: e.get("latest_disclosure_id") == str(disclosure_id),
        "Entity latest_disclosure_id points to active disclosure"
    )
    print("Activation verified: Disclosure is ACTIVE in relationship graph.", flush=True)

    # Step 6: Check Assignment
    print("\n[Step 6/6] Deterministically Resolving Assignment...", flush=True)
    tx6 = safe_call(
        client.write_contract,
        address=target,
        function_name="check_assignment",
        account=caller_account,
        args=[
            policy_id,
            entity_id,
            "ENT-VENDOR-APEX-DEFENSE",
            "PROCUREMENT_REVIEW_NAVY_RADAR",
            "2026-08-20",
            "Lead Reviewer Assignment for RFP-2026-08"
        ]
    )
    wait_for_genlayer_terminal_state(client, tx6)
    check = poll_state_predicate(
        client, target, "get_assignment_check", [check_id],
        lambda c: int(c.get("matched_edge_count", 0)) >= 1,
        "Assignment check committed with matched edges >= 1"
    )
    print(f"\n=== FINAL ON-CHAIN ASSIGNMENT RESOLUTION ===")
    print(f"Verdict: {check['verdict']} (Code: {check['verdict_code']})")
    print(f"Matched Edge Count: {check['matched_edge_count']}")
    print(f"Highest Materiality: {check['highest_materiality']}")
    print(f"Matched Categories: {check['matched_categories']}")
    assert check["verdict"] in {"PROHIBITED", "RECUSAL_REQUIRED", "DISCLOSURE_REQUIRED"}, f"Unexpected verdict {check['verdict']}"
    print("\nALL 6 ON-CHAIN LIFECYCLE STEPS VERIFIED WITH 100% SUBSTANTIVE COMMITTED STATE.")


if __name__ == "__main__":
    main()
