// The server replays the current run's history to every new stream subscriber (server/events.py),
// and EventSource reconnects by itself after a drop, so the same events can arrive twice.
// accept(raw, ts) is true once per event. ts is UTC ISO with milliseconds, so it sorts as text;
// events that share the newest ts are told apart by their raw JSON.
export function createReplayFilter() {
  let lastTs = ""
  let seenAtLastTs = new Set()
  return function accept(raw, ts) {
    if (typeof ts !== "string" || !ts) return true
    if (ts < lastTs) return false
    if (ts === lastTs) {
      if (seenAtLastTs.has(raw)) return false
      seenAtLastTs.add(raw)
      return true
    }
    lastTs = ts
    seenAtLastTs = new Set([raw])
    return true
  }
}
