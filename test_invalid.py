import urllib.request
import json

def test_invalid_argument():
    print("=== Testing Invalid Argument (Affirming the Consequent) ===")
    payload = json.dumps({
        "argument": "If it rains, the ground is wet. The ground is wet. Therefore, it is raining."
    }).encode("utf-8")
    req = urllib.request.Request(
        "http://127.0.0.1:8000/api/verify",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    try:
        res = urllib.request.urlopen(req)
        data = json.loads(res.read().decode())
        print("Verdict:", data["verification"]["status"])
        print("Is Valid:", data["verification"]["is_valid"])
        print("Counterexample:", data["verification"]["counterexample"])
        print("Fallacies Detected:", data["fallacies"])
        print("Explanation:", data["explanation"]["explanation"])
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    test_invalid_argument()
