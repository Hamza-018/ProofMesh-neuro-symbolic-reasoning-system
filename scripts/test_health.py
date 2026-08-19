import urllib.request
import json

try:
    with urllib.request.urlopen("http://127.0.0.1:8000/api/health") as response:
        data = json.loads(response.read().decode())
        print("HEALTH CHECK SUCCESS:", json.dumps(data, indent=2))
except Exception as e:
    print("HEALTH CHECK ERROR:", e)
