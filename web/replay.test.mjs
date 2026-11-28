import assert from "node:assert/strict"
import { test } from "node:test"
import { createReplayFilter } from "./replay.mjs"

const ev = (ts, text) => {
  const event = { type: "narration", ts, text }
  return [JSON.stringify(event), ts]
}

test("a reconnect that replays the whole history adds only the events missed during the drop", () => {
  const accept = createReplayFilter()
  const history = [
    ev("2026-11-28T15:00:00.000Z", "Opening the form"),
    ev("2026-11-28T15:00:01.000Z", "Filling name"),
    ev("2026-11-28T15:00:01.000Z", "Filling email"), // same millisecond, different event
  ]
  assert.deepEqual(history.map(e => accept(...e)), [true, true, true])
  const missed = ev("2026-11-28T15:00:05.000Z", "Filling phone")
  // The server replays everything from the start, plus the event emitted while disconnected.
  assert.deepEqual([...history, missed].map(e => accept(...e)), [false, false, false, true])
})

test("events without a timestamp are never dropped", () => {
  const accept = createReplayFilter()
  assert.equal(accept('{"type":"status"}', undefined), true)
  assert.equal(accept('{"type":"status"}', undefined), true)
})

test("an event that arrives with an older timestamp than the last one is still shown", () => {
  // server/events.py stamps ts before its lock and delivers after it, so two threads can
  // hand the browser a later-stamped event first. Both must be kept.
  const accept = createReplayFilter()
  const later = ev("2026-11-28T15:00:00.105Z", "Filling email")
  const earlier = [JSON.stringify({ type: "question", ts: "2026-11-28T15:00:00.104Z", call_id: "q1" }), "2026-11-28T15:00:00.104Z"]
  assert.equal(accept(...later), true)
  assert.equal(accept(...earlier), true, "the out-of-order question was dropped")
  assert.equal(accept(...earlier), false, "a replayed copy is still dropped")
})
