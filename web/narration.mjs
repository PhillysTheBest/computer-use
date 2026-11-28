export function createNarrator({ speech, makeUtterance }) {
  let active = null
  let pending = []
  let muted = false

  function speakNext() {
    if (muted || active || pending.length === 0) return

    const utterance = makeUtterance(pending.shift())
    active = utterance
    const finish = () => {
      if (active !== utterance) return
      active = null
      speakNext()
    }
    utterance.onend = finish
    utterance.onerror = finish
    speech.speak(utterance)
  }

  function clear() {
    pending = []
    active = null
    speech?.cancel()
  }

  return {
    enqueue(line) {
      if (muted || !speech || !line) return
      pending = [...pending, line].slice(-2)
      speakNext()
    },
    setMuted(value) {
      muted = value
      if (muted) clear()
    },
    clear
  }
}
