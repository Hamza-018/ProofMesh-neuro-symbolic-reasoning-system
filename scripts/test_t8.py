import urllib.request
import json

data = json.dumps({"argument": "If A then B. If B then C. C is true. Therefore, A is true."}).encode()
req = urllib.request.Request("http://127.0.0.1:8000/api/verify", data=data, headers={"Content-Type": "application/json"})
res = json.loads(urllib.request.urlopen(req).read())
print("STATUS:", res["verification"])
for p in res["premises"]:
    print("  PREMISE:", p["text"], "->", (p["formal_repr"] or "").replace("→", "->"))
print("  CONCLUSION:", res["conclusion"]["text"], "->", (res["conclusion"]["formal_repr"] or "").replace("→", "->"))
