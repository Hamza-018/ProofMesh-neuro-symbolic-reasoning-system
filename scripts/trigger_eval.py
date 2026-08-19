import urllib.request
import json

req = urllib.request.Request("http://127.0.0.1:8000/api/evaluate?condition=ALL&max_examples=6", data=b"", headers={"Content-Type": "application/json"})
try:
    with urllib.request.urlopen(req, timeout=180) as resp:
        res = json.loads(resp.read().decode())
        print("EVALUATION RESULT:", res.get("status"))
        print("MESSAGE:", res.get("message"))
except Exception as e:
    print("ERROR:", e)
