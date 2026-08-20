import genlayer_py

TARGET = "0xA040e9B71f7E42f4793336B2FF40A0000A148db1"
account = genlayer_py.create_account()
client = genlayer_py.create_client(chain=genlayer_py.studionet, account=account)
print(f"Checking counts on {TARGET} using account {account.address}...")
counts = client.read_contract(address=TARGET, function_name="get_counts", args=[])
print(f"Contract get_counts response: {counts}")
