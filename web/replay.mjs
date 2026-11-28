// The server replays the current run's history to every new stream subscriber (server/events.py),
// and EventSource reconnects by itself after a drop, so the same events can arrive twice.
// accept(raw, ts) is true the first time a given event's exact JSON is seen. The server replays
// the same event objects, so a replayed copy has identical text. Order is not used: emit() stamps
// ts before its lock and delivers after it, so two threads can deliver a later ts first.
// Events without a ts are always accepted.
const REMEMBER = 2000 // the server keeps at most 500 events of history (events._HISTORY_MAX)

export function createReplayFilter() {
  const seen = new Set()
  const order = []
  return function accept(raw, ts) {
    if (typeof ts !== "string" || !ts) return true
    if (seen.has(raw)) return false
    seen.add(raw)
    order.push(raw)
    if (order.length > REMEMBER) seen.delete(order.shift())
    return true
  }
}
