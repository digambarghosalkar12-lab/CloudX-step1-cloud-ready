import json
import os
import sys
from pathlib import Path

import requests

API_URL = os.getenv("STEP1_API_URL", "http://127.0.0.1:8000/interpret")
CASES = json.loads((Path(__file__).parent / "test_cases.json").read_text())


def contains_all(actual, expected):
    actual_lower = [str(v).lower() for v in actual]
    return all(str(v).lower() in actual_lower for v in expected)


passed = 0

for case in CASES:
    name = case["name"]
    expected = case["expected"]

    print(f"\n=== {name} ===")

    response = requests.post(API_URL, json=case["payload"], timeout=180)
    print("HTTP:", response.status_code)

    if not response.ok:
        print(response.text)
        continue

    data = response.json()
    print(json.dumps(data, indent=2))

    checks = []

    checks.append(("intent", data["intent"] == expected["intent"]))

    if "resolved_contains" in expected:
        checks.append(
            ("resolved_references", contains_all(data["resolved_references"], expected["resolved_contains"]))
        )

    if "unresolved_contains" in expected:
        checks.append(
            ("unresolved_references", contains_all(data["unresolved_references"], expected["unresolved_contains"]))
        )

    if expected.get("unresolved_nonempty"):
        checks.append(("unresolved_nonempty", bool(data["unresolved_references"])))

    if "constraint_contains" in expected:
        checks.append(
            ("constraints", contains_all(data["constraints"], expected["constraint_contains"]))
        )

    if "confidence_min" in expected:
        checks.append(("confidence", data["confidence"] >= expected["confidence_min"]))

    case_ok = all(ok for _, ok in checks)
    print("RESULT:", "PASS" if case_ok else "FAIL")
    for label, ok in checks:
        print(f"  {'✓' if ok else '✗'} {label}")

    if case_ok:
        passed += 1

print(f"\nPassed {passed}/{len(CASES)} test cases.")
sys.exit(0 if passed == len(CASES) else 1)
