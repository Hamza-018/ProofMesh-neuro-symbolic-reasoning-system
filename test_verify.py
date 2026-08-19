import urllib.request
import json

def test_endpoints():
    print("=== Checking /api/health ===")
    try:
        req = urllib.request.urlopen("http://127.0.0.1:8000/api/health")
        data = json.loads(req.read().decode())
        print("Health response:", json.dumps(data, indent=2))
    except Exception as e:
        print("Health error:", e)

    print("\n=== Checking /api/verify ===")
    payload = json.dumps({
        "argument": "If it rains, the ground is wet. It is raining. Therefore, the ground is wet."
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/verify",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    try:
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())
        print("Verify response:", json.dumps(data, indent=2))
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        print(f"HTTP {e.code} Error: {body}")
    except Exception as e:
        print("Verify error:", e)

    print("\n=== Checking Frontend (http://127.0.0.1:5173) ===")
    try:
        req = urllib.request.urlopen("http://127.0.0.1:5173")
        print(f"Frontend HTTP Status: {req.status} OK")
    except Exception as e:
        print("Frontend error:", e)

if __name__ == "__main__":
    test_endpoints()

