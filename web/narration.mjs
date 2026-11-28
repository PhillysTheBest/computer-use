// Speaks narration lines one at a time, keeping at most the 2 newest waiting (contracts/api.md).
// `voice` (optional) is the ElevenLabs player: voice.play(line) resolves true once the line has
// been spoken, or false when that voice is unavailable, and the line then falls back to the
// browser's own speech. voice.stop() cuts the current line.
export function createNarrator({ speech, makeUtterance, voice = null }) {
  let active = null
  let pending = []
  let muted = false

  function speakWithBrowser(line, token) {
    if (!speech) {
      finish(token)
      return
    }
    const utterance = makeUtterance(line)
    utterance.onend = () => finish(token)
    utterance.onerror = () => finish(token)
    speech.speak(utterance)
  }

  function finish(token) {
    if (active !== token) return
    active = null
    speakNext()
  }

  function speakNext() {
    if (muted || active || pending.length === 0) return
    const line = pending.shift()
    const token = {}
    active = token
    if (!voice) {
      speakWithBrowser(line, token)
      return
    }
    voice.play(line).then(spoken => {
      if (active !== token) return
      if (spoken) finish(token)
      else speakWithBrowser(line, token)
    }, () => {
      if (active === token) speakWithBrowser(line, token)
    })
  }

  function clear() {
    pending = []
    active = null
    voice?.stop()
    speech?.cancel()
  }

  return {
    enqueue(line) {
      if (muted || (!speech && !voice) || !line) return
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

// ElevenLabs through the server's /api/tts proxy. Turns itself off for the session after the
// first failure (no key, quota, network), so every later line goes straight to browser speech.
export function createElevenLabsVoice({ fetchImpl = globalThis.fetch, AudioImpl = globalThis.Audio } = {}) {
  let enabled = true
  let audio = null

  return {
    async play(line) {
      if (!enabled) return false
      let url
      try {
        const response = await fetchImpl("/api/tts", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ text: line })
        })
        if (!response.ok) {
          enabled = false
          return false
        }
        url = URL.createObjectURL(await response.blob())
      } catch {
        enabled = false
        return false
      }
      const current = new AudioImpl(url)
      audio = current
      try {
        await new Promise((resolve, reject) => {
          current.onended = resolve
          current.onerror = reject
          current.onpause = resolve // stop() pauses it
          current.play().catch(reject)
        })
        return true
      } catch {
        return false
      } finally {
        if (audio === current) audio = null
        URL.revokeObjectURL(url)
      }
    },
    stop() {
      audio?.pause()
      audio = null
    }
  }
}
