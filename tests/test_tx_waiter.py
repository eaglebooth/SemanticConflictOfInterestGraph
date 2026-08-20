import pytest
import time


def wait_for_genlayer_terminal_state(client, tx_hash, max_retries=5, poll_interval=0.01):
    for _ in range(max_retries):
        receipt = client.get_transaction_receipt(tx_hash)
        if receipt is not None:
            # Check EVM transport status
            if receipt.get("status") == 0:
                raise RuntimeError(f"Transaction {tx_hash} reverted (EVM status: 0)")

            # Check GenVM execution result
            if receipt.get("genvm_result") == "ERROR":
                raise RuntimeError(f"Transaction {tx_hash} failed GenVM execution (genvm_result: ERROR)")

            # Check GenLayer consensus / finality status
            status_name = str(receipt.get("status_name", "")).upper()
            if status_name in {"REJECTED", "CANCELED", "UNDETERMINED", "FAILED"}:
                raise RuntimeError(f"Transaction {tx_hash} failed with terminal status: {status_name}")

            if status_name == "FINALIZED" or receipt.get("finalized") is True or (receipt.get("status") == 1 and not status_name):
                return receipt

        time.sleep(poll_interval)
    raise TimeoutError(f"Transaction {tx_hash} did not reach terminal finality within allotted attempts.")


def poll_state_predicate(read_fn, predicate_fn, max_retries=5, poll_interval=0.01):
    for _ in range(max_retries):
        val = read_fn()
        if predicate_fn(val):
            return val
        time.sleep(poll_interval)
    raise TimeoutError("State predicate was not satisfied within allotted attempts.")


class FakeClient:
    def __init__(self, receipt_sequence):
        self.receipt_sequence = list(receipt_sequence)
        self.call_count = 0

    def get_transaction_receipt(self, tx_hash):
        if self.call_count < len(self.receipt_sequence):
            res = self.receipt_sequence[self.call_count]
            self.call_count += 1
            return res
        return self.receipt_sequence[-1] if self.receipt_sequence else None


def test_waiter_pending_to_finalized_success():
    client = FakeClient([
        None,  # pending
        {"status": 1, "status_name": "PENDING"},
        {"status": 1, "status_name": "FINALIZED", "genvm_result": "SUCCESS"},
    ])
    r = wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)
    assert r["status_name"] == "FINALIZED"
    assert r["genvm_result"] == "SUCCESS"


def test_waiter_pending_to_genvm_error():
    client = FakeClient([
        None,
        {"status": 1, "genvm_result": "ERROR", "status_name": "FINALIZED"},
    ])
    with pytest.raises(RuntimeError, match="failed GenVM execution"):
        wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)


def test_waiter_pending_to_rejected():
    client = FakeClient([
        {"status": 1, "status_name": "REJECTED"},
    ])
    with pytest.raises(RuntimeError, match="REJECTED"):
        wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)


def test_waiter_pending_to_canceled():
    client = FakeClient([
        {"status": 1, "status_name": "CANCELED"},
    ])
    with pytest.raises(RuntimeError, match="CANCELED"):
        wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)


def test_waiter_pending_to_undetermined():
    client = FakeClient([
        {"status": 1, "status_name": "UNDETERMINED"},
    ])
    with pytest.raises(RuntimeError, match="UNDETERMINED"):
        wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)


def test_waiter_evm_status_1_but_genlayer_pending_then_finalized():
    client = FakeClient([
        {"status": 1, "status_name": "PENDING"},
        {"status": 1, "status_name": "PENDING"},
        {"status": 1, "status_name": "FINALIZED", "genvm_result": "SUCCESS"},
    ])
    r = wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)
    assert r["status_name"] == "FINALIZED"


def test_waiter_evm_status_0_reverts_immediately():
    client = FakeClient([
        {"status": 0},
    ])
    with pytest.raises(RuntimeError, match="reverted"):
        wait_for_genlayer_terminal_state(client, "0x123", max_retries=5)


def test_waiter_timeout_when_never_reaches_terminal():
    client = FakeClient([
        {"status": 1, "status_name": "PENDING"},
    ])
    with pytest.raises(TimeoutError, match="did not reach terminal finality"):
        wait_for_genlayer_terminal_state(client, "0x123", max_retries=3)


def test_poll_state_predicate_arrives_after_initial_delay():
    states = ["1", "1", "2"]
    idx = [0]

    def read_fn():
        val = states[min(idx[0], len(states) - 1)]
        idx[0] += 1
        return val

    res = poll_state_predicate(read_fn, lambda s: s == "2", max_retries=5)
    assert res == "2"


def test_poll_state_predicate_timeout():
    def read_fn():
        return "1"

    with pytest.raises(TimeoutError, match="State predicate was not satisfied"):
        poll_state_predicate(read_fn, lambda s: s == "2", max_retries=3)
