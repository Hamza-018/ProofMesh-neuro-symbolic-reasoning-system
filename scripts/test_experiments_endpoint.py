import urllib.request
import json

try:
    with urllib.request.urlopen("http://127.0.0.1:8000/api/experiments") as resp:
        data = json.loads(resp.read().decode("utf-8"))
        print("EXPERIMENTS LOADED:", len(data.get("experiments", [])))
        for item in data.get("experiments", []):
            if isinstance(item, dict):
                print("  - Keys:", list(item.keys())[:6])
except Exception as e:
    print("ERROR:", e)
