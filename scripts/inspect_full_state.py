import genlayer_py

TARGET = "0x71372F62647c54e3774c059CaCF0EECfB43eb449"
account = genlayer_py.create_account()
client = genlayer_py.create_client(chain=genlayer_py.studionet, account=account)

print(f"Inspecting contract {TARGET}...", flush=True)
try:
    counts = client.read_contract(address=TARGET, function_name="get_counts", args=[])
    print(f"get_counts: {counts}", flush=True)
except Exception as e:
    print(f"get_counts error: {e}", flush=True)

try:
    policy = client.read_contract(address=TARGET, function_name="get_policy", args=[1])
    print(f"get_policy(1): {policy}", flush=True)
except Exception as e:
    print(f"get_policy error: {e}", flush=True)

try:
    entity = client.read_contract(address=TARGET, function_name="get_entity", args=[1])
    print(f"get_entity(1): {entity}", flush=True)
except Exception as e:
    print(f"get_entity error: {e}", flush=True)

try:
    disclosure = client.read_contract(address=TARGET, function_name="get_disclosure", args=[1])
    print(f"get_disclosure(1): {disclosure}", flush=True)
except Exception as e:
    print(f"get_disclosure error: {e}", flush=True)

try:
    check = client.read_contract(address=TARGET, function_name="get_assignment_check", args=[1])
    print(f"get_assignment_check(1): {check}", flush=True)
except Exception as e:
    print(f"get_assignment_check error: {e}", flush=True)
