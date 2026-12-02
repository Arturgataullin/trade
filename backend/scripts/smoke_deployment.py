"""Exercise a running API and worker using the optional demo account."""

import json
import os
import time
from urllib.request import Request, urlopen


def request(method: str, path: str, token: str | None = None, body: dict | None = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    payload = None if body is None else json.dumps(body).encode()
    url = os.environ.get("SMOKE_API_URL", "http://localhost:8000") + path
    with urlopen(Request(url, data=payload, headers=headers, method=method), timeout=10) as response:
        return json.load(response)


def main() -> None:
    email = os.environ["DEMO_EMAIL"]
    password = os.environ["DEMO_PASSWORD"]
    token = request("POST", "/api/auth/login", body={
        "email": email, "password": password,
    })["access_token"]
    simulations = request("GET", "/api/simulations", token)
    simulation = next(item for item in simulations if item["name"] == "Демо: BTC/USD и ETH/USD")
    simulation_id = simulation["id"]
    run = request("POST", f"/api/simulations/{simulation_id}/start", token)
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        current = request("GET", f"/api/simulations/{simulation_id}/run", token)
        if current["status"] == "completed":
            break
        if current["status"] != "running":
            raise RuntimeError(f"Run ended with {current['status']}: {current['error_message']}")
        time.sleep(0.5)
    else:
        raise TimeoutError("Worker did not finish the demo run in 120 seconds")

    result = request("GET", f"/api/simulations/{simulation_id}/results", token)
    orders = request("GET", f"/api/simulations/{simulation_id}/orders", token)
    if result["run_id"] != run["id"] or result["current_step"] != run["total_steps"]:
        raise AssertionError("Result does not match the completed run")
    if not orders:
        raise AssertionError("Demo run produced no orders")
    print(f"Smoke test passed: run {run['id']}, {result['current_step']} steps, "
          f"{len(orders)} orders, {result['trade_count']} trades")


if __name__ == "__main__":
    main()
