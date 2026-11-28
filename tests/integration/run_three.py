"""Run three Verified Apply demos plus tamper and cancellation checks.

Start scripts/dev.sh first and coordinate exclusive use of the demo server.
Run from the repo root: python tests/integration/run_three.py | tee qa.jsonl
"""
import argparse
import json
import re
import time
from contextlib import contextmanager
from pathlib import Path

import httpx
from jsonschema import Draft202012Validator

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
TAMPER_POLL_SECONDS = 2.2
ANSWER = "yes"


def read_contract(name):
    return json.loads((CONTRACTS / name).read_text(encoding="utf-8-sig"))


def evidence(scenario, **data):
    print(json.dumps({"scenario": scenario, **data}), flush=True)


def post(client, action, **payload):
    client.post(f"/api/{action}", json=payload).raise_for_status()


@contextmanager
def run(client, scenario, timeout):
    deadline = time.monotonic() + timeout
    # A cancelled filler can still be unwinding its H session.
    retry_until = min(deadline, time.monotonic() + 35)
    while True:
        response = client.post("/api/run", json={})
        if response.status_code != 409 or time.monotonic() >= retry_until:
            response.raise_for_status()
            break
        time.sleep(1)
    try:
        # The server replays this run's history, which it clears on POST /run.
        with client.stream("GET", "/api/stream") as response:
            response.raise_for_status()

            def events():
                for line in response.iter_lines():
                    if time.monotonic() > deadline:
                        raise TimeoutError(f"{scenario} exceeded {timeout} seconds")
                    if line.startswith("data:"):
                        event = json.loads(line[5:])
                        evidence(scenario, event=event)
                        if event["type"] == "error" or event.get("state") == "failed":
                            raise RuntimeError(f"{scenario} failed: {event}")
                        yield event
                raise RuntimeError(f"{scenario}: event stream closed")

            yield events()
    except BaseException:
        try:
            client.post("/api/cancel", json={}, timeout=5)
        except httpx.HTTPError:
            pass
        raise


def wait_for(events, event_type, **fields):
    for event in events:
        if event["type"] == event_type and all(event.get(key) == value for key, value in fields.items()):
            return event
        if event.get("state") in {"done", "cancelled"}:
            raise RuntimeError(f"Expected {event_type}, got terminal event {event}")


def answer_and_wait_for_approval(client, events):
    question = wait_for(events, "question")
    assert question["field"] == "right_to_work", question
    post(client, "answer", call_id=question["call_id"], answer=ANSWER)
    return wait_for(events, "approval")


def check_receipt(receipt, seen):
    Draft202012Validator(read_contract("schemas/receipt.schema.json")).validate(receipt)
    reference = receipt["confirmation_id"]
    assert receipt["submitted"] and re.fullmatch(r"VA-[A-Z0-9]{6}", reference), receipt
    assert reference not in seen, f"Repeated confirmation {reference}"
    assert receipt["verifier_session"] and receipt["replay_url"].startswith(("https://", "http://"))
    assert receipt["counts"] == {"from_cv": 6, "from_user": 1, "blank": 1}, receipt["counts"]

    expected = {fact["field"]: (fact["id"], fact["value"]) for fact in read_contract("facts.json")["facts"]}
    expected.update(right_to_work=("user", ANSWER), cover_note=("blank", ""))
    actual = {row["field"]: (row["source"], row["value"]) for row in receipt["fields"]}
    assert len(actual) == len(receipt["fields"]), "Duplicate fields in receipt"
    for fields in (actual, expected):
        if "skills" in fields:
            source, value = fields["skills"]
            fields["skills"] = (source, sorted(part.strip() for part in value.split(",")))
    assert actual == expected, (actual, expected)
    assert all(row["checked"] for row in receipt["fields"]), receipt["fields"]
    seen.add(reference)


def clean_run(client, scenario, timeout, seen):
    with run(client, scenario, timeout) as events:
        approval = answer_and_wait_for_approval(client, events)
        post(client, "approve", call_id=approval["call_id"], approved=True)
        wait_for(events, "approval_result", approved=True)
        receipt = wait_for(events, "receipt")["receipt"]
        check_receipt(receipt, seen)
        response = client.get("/api/receipt").raise_for_status()
        assert response.json() == receipt, "Receipt endpoint differs from the current SSE receipt"
        wait_for(events, "status", state="done")
        evidence(scenario, passed=True, confirmation=receipt["confirmation_id"],
                 replay=receipt["replay_url"], verifier_replay=receipt.get("verifier_replay_url"))


def cancel_run(client, timeout):
    with run(client, "cancel", timeout) as events:
        wait_for(events, "narration")
        post(client, "cancel")
        steps = set()
        for event in events:
            if event["type"] == "narration":
                steps.add(event["step"])
            if event["type"] == "status" and event["state"] == "cancelled":
                break
        assert len(steps) <= 1, f"More than one narrated step before cancellation: {steps}"
        evidence("cancel", passed=True, steps_before_cancelled=len(steps))


def tamper_run(client, timeout):
    with run(client, "tamper", timeout) as events:
        approval = answer_and_wait_for_approval(client, events)
        post(client, "tamper", on=True)
        try:
            # The cloud review page polls /api/tamper once per second.
            time.sleep(TAMPER_POLL_SECONDS)
            post(client, "approve", call_id=approval["call_id"], approved=True)
            result = wait_for(events, "approval_result")
            assert result["approved"] is False and "page changed" in result["reason"], result
            replacement = wait_for(events, "approval")
            assert replacement["call_id"] != approval["call_id"], replacement
            post(client, "cancel")
            wait_for(events, "status", state="cancelled")
            evidence("tamper", passed=True, reason=result["reason"])
        finally:
            post(client, "tamper", on=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000", help="Dedicated demo server URL")
    parser.add_argument("--timeout", type=float, default=360, help="Seconds allowed per scenario")
    args = parser.parse_args()
    if args.timeout <= 0:
        parser.error("--timeout must be positive")

    seen = set()
    with httpx.Client(base_url=args.url, timeout=20) as client:
        for number in range(1, 4):
            clean_run(client, f"clean-{number}", args.timeout, seen)
        cancel_run(client, args.timeout)
        tamper_run(client, args.timeout)


if __name__ == "__main__":
    main()
