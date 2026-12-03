import { createElevenLabsVoice, createNarrator } from "./narration.mjs"
import { showReceipt } from "./receipt.mjs"
import { createReplayFilter } from "./replay.mjs"
import { createConfirmList } from "./confirm.mjs"

const byId = id => document.getElementById(id)
const start = byId("start")
const pause = byId("pause")
const cancel = byId("cancel")
const questionPanel = byId("question-panel")
const approvalPanel = byId("approval-panel")
const answer = byId("answer")
const log = byId("log")
const statusNode = byId("status")
const notice = byId("notice")
const liveView = byId("live-view")
const tamper = byId("tamper")
const mute = byId("mute")
const jobUrl = byId("job-url")
const jobProgress = byId("job-progress")
const jobResult = byId("job-result")

const narrator = createNarrator({
  speech: window.speechSynthesis,
  voice: createElevenLabsVoice(),
  makeUtterance: line => {
    const utterance = new SpeechSynthesisUtterance(line)
    utterance.lang = "en-GB"
    return utterance
  }
})
const repeat = byId("repeat")
let lastLine // the newest line that was spoken live, for Repeat
let currentReceipt // exactly what the server sent, for Download
mute.addEventListener("change", () => {
  narrator.setMuted(mute.checked)
  repeat.disabled = mute.checked || !lastLine
})
repeat.addEventListener("click", () => {
  if (lastLine && !mute.checked) narrator.enqueue(lastLine)
})

const states = {
  idle: "Ready to start",
  starting: "Starting the agent",
  running: "Filling the application",
  paused: "Paused",
  asking: "Waiting for your answer",
  approving: "Waiting for your approval",
  submitting: "Submitting the demo application",
  verifying: "Checking the confirmation",
  done: "Run complete",
  cancelled: "Run cancelled",
  failed: "Run failed"
}
const terminal = new Set(["idle", "done", "cancelled", "failed"])
const pausable = new Set(["running", "paused"])
let state = "idle"
let questionId
let approvalId
let requestPending = false
let cancelRequested = false // set on Cancel, until the server confirms or refuses it
let connected = false
let lastIntent
let receiptVersion = 0

async function loadReceipt() {
  const version = receiptVersion
  try {
    const response = await fetch("/api/receipt", { cache: "no-store" })
    if (!response.ok) return
    const receipt = await response.json()
    if (version === receiptVersion) {
      currentReceipt = receipt
      showReceipt(receipt)
    }
  } catch {
    // A completed run can also deliver its receipt through the stream.
  }
}

function setNotice(message) {
  notice.textContent = message
  notice.hidden = !message
}

function updateControls() {
  const busy = !connected || requestPending
  start.disabled = busy || !terminal.has(state)
  byId("read-job").disabled = start.disabled
  jobUrl.readOnly = requestPending
  byId("use-demo-job").disabled = requestPending
  pause.disabled = busy || cancelRequested || !pausable.has(state)
  pause.textContent = state === "paused" ? "Resume" : "Pause"
  cancel.disabled = busy || cancelRequested || terminal.has(state)
  tamper.disabled = busy || cancelRequested || state !== "approving"
  // A pending cancel freezes the approval and answer controls, so nothing is approved on the way out.
  for (const button of [byId("approve"), byId("reject"), byId("answer-form").querySelector("button")]) {
    button.disabled = busy || cancelRequested
  }
}

// Late events after a cancel are still logged, but not spoken and not shown as live progress.
const silenced = () => cancelRequested || state === "cancelled" || state === "failed"

function closeQuestion() {
  questionId = undefined
  questionPanel.hidden = true
}

function closeApproval() {
  approvalId = undefined
  approvalPanel.hidden = true
}

const screenImg = byId("screen")
const screenCaption = byId("screen-caption")
const fieldsList = byId("fields")
const confirmList = createConfirmList(byId("confirm-list"), byId("confirm-count"))
let screenSeq = 0

function showScreen(event) {
  const seq = ++screenSeq
  const next = new Image()
  next.onload = () => {
    if (seq !== screenSeq) return // a newer screenshot already won
    screenImg.src = next.src
    screenImg.hidden = false
    byId("screen-placeholder").hidden = true
  }
  next.src = event.url
  if (event.page) {
    try {
      const page = new URL(event.page)
      byId("screen-url").textContent = page.host + page.pathname
    } catch {
      byId("screen-url").textContent = event.page
    }
  }
}

function setStep(step) {
  if (Number.isInteger(step)) byId("step-count").textContent = `Step ${step}`
}

const label = name => name.replace(/_/g, " ").replace(/^./, c => c.toUpperCase())

function sourceChip(source) {
  const chip = document.createElement("span")
  chip.className = "chip"
  if (source === "user") {
    chip.dataset.kind = "user"
    chip.textContent = "From you"
  } else if (!source || source === "blank") {
    chip.dataset.kind = "blank"
    chip.textContent = "Not claimed"
  } else {
    chip.dataset.kind = "cv"
    chip.textContent = `CV ${source}`
  }
  return chip
}

function showField(event) {
  if (!event.field) return
  let row = fieldsList.querySelector(`[data-field="${CSS.escape(event.field)}"]`)
  if (!row) {
    row = document.createElement("li")
    row.dataset.field = event.field
    fieldsList.append(row)
  }
  const name = document.createElement("span")
  name.className = "fname"
  name.textContent = label(event.field)
  const value = document.createElement("span")
  value.className = "fvalue"
  value.textContent = event.value || "Left blank"
  row.replaceChildren(name, value, sourceChip(event.source))
  row.classList.remove("flash")
  void row.offsetWidth
  row.classList.add("flash")
  byId("fields-empty").hidden = true
  confirmList.update(event)
}

function resetRun() {
  screenSeq++
  screenImg.hidden = true
  screenImg.removeAttribute("src")
  byId("screen-placeholder").hidden = false
  byId("screen-url").textContent = "Waiting for the agent to open the form"
  screenCaption.hidden = true
  byId("step-count").textContent = "Step 0"
  fieldsList.replaceChildren()
  confirmList.reset()
  byId("fields-empty").hidden = false
  byId("receipt").hidden = true
}

function setState(next) {
  if (!Object.hasOwn(states, next)) return
  state = next
  statusNode.textContent = states[state] // replaces any "Pausing…" / "Cancelling…"
  byId("status-pill").dataset.state = state
  if (state === "starting" || terminal.has(state)) cancelRequested = false
  if (state === "paused") narrator.clear()
  if (terminal.has(state)) {
    closeQuestion()
    closeApproval()
    if (state !== "done") narrator.clear()
    // the last step's caption ("Submitting…") would otherwise stay over the finished screen
    if (state !== "idle") {
      screenCaption.textContent = states[state]
      screenCaption.hidden = false
    }
  }
  updateControls()
}

function caption(text, ts, live = true) {
  if (!text) return
  const timestamp = new Date(ts)
  const time = document.createElement("time")
  time.dateTime = timestamp.toISOString()
  time.textContent = timestamp.toLocaleTimeString("en-GB")
  const line = document.createElement("span")
  line.textContent = text
  const row = document.createElement("li")
  row.append(time, line)
  const wasAtBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 20
  log.append(row)
  byId("idle-log").hidden = true
  if (wasAtBottom) log.scrollTop = log.scrollHeight
  if (!live) return
  screenCaption.textContent = text
  screenCaption.hidden = false
  narrator.enqueue(text)
  lastLine = text
  repeat.disabled = mute.checked
}

function displayFields(fields) {
  const list = byId("approval-fields")
  list.replaceChildren()
  for (const field of fields) {
    const name = document.createElement("dt")
    name.textContent = label(String(field.field ?? ""))
    const value = document.createElement("dd")
    value.textContent = field.value || "Left blank"
    list.append(name, value)
  }
}

function showLiveView(url) {
  try {
    const view = new URL(url)
    if (view.protocol !== "https:" && view.protocol !== "http:") return
    liveView.querySelector("a").href = view.href
    liveView.hidden = false
  } catch {
    liveView.hidden = true
  }
}

function handleEvent(event) {
  switch (event.type) {
    case "status":
      setState(event.state)
      if (event.state === "done" && byId("receipt").hidden) loadReceipt()
      break
    case "narration": {
      const line = event.text.trim()
      if (line !== lastIntent) caption(line, event.ts, !silenced())
      lastIntent = line
      if (!silenced()) setStep(event.step)
      break
    }
    case "screen":
      showScreen(event)
      break
    case "field":
      showField(event)
      break
    case "question":
      if (questionId === event.call_id) break
      if (state === "cancelled" || state === "failed") {
        caption(event.question, event.ts, false)
        break
      }
      questionId = event.call_id
      byId("question").textContent = event.question
      answer.value = ""
      questionPanel.hidden = false
      answer.focus()
      lastIntent = undefined
      narrator.clear()
      caption(event.question, event.ts, !silenced())
      break
    case "approval":
      if (approvalId === event.call_id) break
      if (state === "cancelled" || state === "failed") {
        caption(event.summary, event.ts, false)
        break
      }
      approvalId = event.call_id
      byId("approval-summary").textContent = event.summary
      displayFields(event.fields)
      approvalPanel.hidden = false
      byId("approval-heading").focus()
      lastIntent = undefined
      narrator.clear()
      caption(event.summary, event.ts, !silenced())
      updateControls()
      break
    case "approval_result":
      if (!event.approved) setNotice(event.reason || "Approval declined")
      break
    case "live_view":
      showLiveView(event.url)
      break
    case "receipt":
      receiptVersion++
      currentReceipt = event.receipt
      showReceipt(event.receipt)
      break
    case "error":
      setNotice(event.message)
      break
  }
}

const acceptEvent = createReplayFilter()
// Connection state lives in its own polite status line, so a dropped stream never reads as an
// agent failure. The run itself continues on the server; the replay filter restores what was missed.
const connectionNode = byId("connection")
let everConnected = false
let lostConnection = false
let connectionTimer
function setConnection(text, kind) {
  clearTimeout(connectionTimer)
  connectionNode.textContent = text
  connectionNode.dataset.kind = kind || ""
  connectionNode.hidden = !text
}

const stream = new EventSource("/api/stream")
stream.onopen = () => {
  connected = true
  updateControls()
  if (lostConnection) {
    setConnection("Reconnected. Progress restored.", "ok")
    connectionTimer = setTimeout(() => setConnection(""), 3000)
  } else {
    setConnection("")
  }
  everConnected = true
  lostConnection = false
}
stream.onmessage = message => {
  try {
    const event = JSON.parse(message.data)
    if (acceptEvent(message.data, event.ts)) handleEvent(event)
  } catch {
    setNotice("An agent update could not be read.")
  }
}
stream.onerror = () => {
  connected = false
  if (everConnected) {
    lostConnection = true
    setConnection("Connection lost. Reconnecting… The run keeps going on the server.", "lost")
  } else {
    setConnection("Connecting to the agent server…", "lost")
  }
  updateControls()
}

async function post(path, body = {}, readResponse = () => true) {
  if (requestPending || !connected) return false
  requestPending = true
  updateControls()
  setNotice("")
  try {
    const response = await fetch(`/api/${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body)
    })
    if (!response.ok) {
      const payload = await response.json().catch(() => ({}))
      const detail = Array.isArray(payload.detail) ? payload.detail.map(d => d.msg || JSON.stringify(d)).join("; ")
        : typeof payload.detail === "object" && payload.detail ? JSON.stringify(payload.detail) : payload.detail
      throw new Error(detail || payload.message || `Request failed (${response.status})`)
    }
    return await readResponse(response)
  } catch (error) {
    setNotice(error.message)
    return false
  } finally {
    requestPending = false
    updateControls()
  }
}

let currentJob = null
const LABEL = { proven: "Proven", partial: "Partly", missing: "Missing", not_claimed: "Not claimed" }
const el = (tag, text, cls) => {
  const node = document.createElement(tag)
  if (text != null) node.textContent = text
  if (cls) node.className = cls
  return node
}

function renderScore(score, job) {
  const reqs = byId("job-requirements")
  const fit = byId("fit")
  if (!score) {
    byId("fit-num").textContent = "–"
    fit.dataset.band = ""
    byId("job-keywords").replaceChildren(...(job.keywords || []).map(k => el("li", k, "chip")))
    reqs.replaceChildren(...(job.requirements || []).map(r => el("li", r)))
    byId("fix-list").replaceChildren(el("li", "Scoring is unavailable. Check the server, then read the job again."))
    byId("fit-cats").replaceChildren()
    return
  }
  byId("fit-num").textContent = score.overall
  fit.dataset.band = score.overall >= 70 ? "good" : score.overall >= 40 ? "mid" : "low"
  byId("job-keywords").replaceChildren(...score.heatmap.map(row => {
    const item = el("li", null, `chip ${row.state}`)
    item.append(el("span", row.keyword), el("small", row.fact_ids.length ? `from ${row.fact_ids.join(", ")}` : LABEL[row.state]))
    return item
  }))
  byId("fit-cats").replaceChildren(...score.categories.map(cat => {
    const row = el("div", null, "cat")
    const bar = el("div", null, "bar")
    const fill = document.createElement("i")
    fill.style.width = `${cat.score}%`
    bar.append(fill)
    row.append(el("span", cat.name), bar, el("b", cat.score))
    return row
  }))
  reqs.replaceChildren(...score.requirements.map(r => {
    const item = el("li", r.requirement)
    item.dataset.s = r.strength == null ? "" : r.strength >= 0.5 ? "ok" : "gap"
    return item
  }))
  byId("fix-list").replaceChildren(...(score.weaknesses.length ? score.weaknesses.map(w => {
    const item = el("li")
    item.append(el("span", w.severity, "sev"), el("b", `${w.subject}. `), document.createTextNode(w.advice))
    return item
  }) : [el("li", "Nothing to fix. Your CV covers this job.")]))
}

byId("rewrite").addEventListener("click", async () => {
  if (!currentJob) return
  const result = await post("rewrite", { job: currentJob }, response => response.json())
  if (!result) return
  byId("rw-cv").textContent = result.cv_markdown
  byId("rw-letter").textContent = result.cover_letter
  byId("rewrite-out").hidden = false
})

byId("use-demo-job").addEventListener("click", () => {
  jobUrl.value = "/form/job.html"
  jobUrl.focus()
})

byId("job-form").addEventListener("submit", async event => {
  event.preventDefault()
  if (byId("read-job").disabled) return
  const url = jobUrl.value.trim()
  if (!url) {
    setNotice("Enter a job posting URL.")
    jobUrl.focus()
    return
  }

  jobResult.hidden = true
  jobProgress.hidden = false
  jobProgress.textContent = "Reading the job posting…"
  const job = await post("job", { job_url: new URL(url, location.href).href }, response => response.json())
  jobProgress.textContent = job ? "Job posting read." : ""
  jobProgress.hidden = !job
  if (!job) return

  byId("job-title").textContent = [job.title, job.company].filter(Boolean).join(" at ")
  byId("job-description").textContent = job.description
  jobResult.hidden = false
  jobProgress.hidden = false
  jobProgress.textContent = "Checking the job against your CV…"
  const scored = await post("score", { job }, response => response.json())
  jobProgress.hidden = true
  currentJob = job
  renderScore(scored || null, job)
})

start.addEventListener("click", () => {
  if (start.disabled) return
  lastIntent = undefined
  narrator.clear()
  log.replaceChildren()
  byId("idle-log").hidden = false
  liveView.hidden = true
  tamper.checked = false
  resetRun()
  lastLine = undefined
  repeat.disabled = true
  currentReceipt = undefined
  post("run")
})
// Pause and Cancel show their pending state at once; the status event from the server replaces it.
pause.addEventListener("click", async () => {
  if (pause.disabled) return
  const resuming = state === "paused"
  if (!resuming) narrator.clear()
  statusNode.textContent = resuming ? "Resuming…" : "Pausing…"
  if (!await post(resuming ? "resume" : "pause")) statusNode.textContent = states[state]
})
cancel.addEventListener("click", async () => {
  if (cancel.disabled) return
  cancelRequested = true
  narrator.clear()
  statusNode.textContent = "Cancelling…"
  if (!await post("cancel")) {
    cancelRequested = false
    statusNode.textContent = states[state]
    updateControls()
  }
})
tamper.addEventListener("change", async () => {
  const next = tamper.checked
  if (!await post("tamper", { on: next })) tamper.checked = !next
})
byId("answer-form").addEventListener("submit", async event => {
  event.preventDefault()
  const callId = questionId
  if (callId && await post("answer", { call_id: callId, answer: answer.value.trim() }) && questionId === callId) {
    closeQuestion()
    returnFocus()
  }
})

// After a question or review closes, focus the narration heading, not the body. Not a button:
// Space on a focused button would press it, and Space here should still pause.
function returnFocus() {
  if (document.activeElement === document.body || document.activeElement?.closest("[hidden]")) {
    byId("activity-heading").focus()
  }
}

byId("download-receipt").addEventListener("click", () => {
  if (!currentReceipt) return
  const url = URL.createObjectURL(new Blob([JSON.stringify(currentReceipt, null, 2)], { type: "application/json" }))
  const link = document.createElement("a")
  link.href = url
  link.download = "verified-apply-receipt.json"
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
})

async function resolveApproval(approved) {
  const callId = approvalId
  if (callId && await post("approve", { call_id: callId, approved }) && approvalId === callId) {
    closeApproval()
    returnFocus()
  }
}

byId("approve").addEventListener("click", () => resolveApproval(true))
byId("reject").addEventListener("click", () => resolveApproval(false))

const chatLog = byId("demo-chat-log")
const mic = byId("mic")
const micStatus = byId("mic-status")

function chatLine(speaker, content) {
  const item = document.createElement("li")
  const name = document.createElement("strong")
  name.textContent = speaker
  item.append(name, document.createTextNode(content))
  chatLog.append(item)
  chatLog.scrollTop = chatLog.scrollHeight
}

// Voice never approves: only these four actions can come back from /api/chat, and approval stays Enter.
const voiceActions = {
  run: () => start.click(),
  pause: () => { if (state === "running") pause.click() },
  resume: () => { if (state === "paused") pause.click() },
  cancel: () => cancel.click()
}

async function sendChat(text) {
  chatLine("You", text)
  let result
  try {
    const response = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text })
    })
    if (!response.ok) throw new Error(`Request failed (${response.status})`)
    result = await response.json()
  } catch (error) {
    chatLine("Assistant", "I could not reach the server.")
    return
  }
  chatLine("Assistant", result.reply)
  narrator.clear()
  narrator.enqueue(result.reply)
  voiceActions[result.action]?.()
}

byId("demo-chat-form").addEventListener("submit", event => {
  event.preventDefault()
  const input = byId("demo-chat-input")
  const message = input.value.trim()
  if (!message) return
  input.value = ""
  input.focus()
  sendChat(message)
})

const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition
let recognition = null
let listening = false
if (!Recognition) {
  mic.hidden = true
  micStatus.textContent = "Voice input needs Chrome or Edge. You can still type a message below."
} else {
  recognition = new Recognition()
  recognition.lang = "en-GB"
  recognition.interimResults = false
  recognition.maxAlternatives = 1
  recognition.onstart = () => {
    listening = true
    mic.setAttribute("aria-pressed", "true")
    mic.textContent = "Listening… (M to stop)"
    micStatus.textContent = "Listening"
    narrator.clear()
  }
  recognition.onresult = event => {
    const text = event.results[0]?.[0]?.transcript?.trim()
    if (text) sendChat(text)
  }
  recognition.onerror = event => {
    micStatus.textContent = event.error === "not-allowed" ? "Microphone blocked. Allow it in the address bar." : `Voice input stopped (${event.error}).`
  }
  recognition.onend = () => {
    listening = false
    mic.setAttribute("aria-pressed", "false")
    mic.textContent = "Talk (M)"
    if (micStatus.textContent === "Listening") micStatus.textContent = ""
  }
  mic.addEventListener("click", () => {
    if (listening) recognition.stop()
    else {
      try { recognition.start() } catch { /* already starting */ }
    }
  })
}

const cvStatus = byId("cv-status")
const cvForget = byId("cv-forget")
function showCv(info) {
  cvStatus.textContent = info.saved
    ? `Saved: ${info.name}. Every run uploads it to the form automatically.`
    : "Upload it once. Every run then uploads it to the form for you."
  cvForget.hidden = !info.saved
}
fetch("/api/cv").then(r => r.json()).then(showCv).catch(() => {})
byId("cv-file").addEventListener("change", async event => {
  const file = event.target.files[0]
  if (!file) return
  if (file.size > 5 * 1024 * 1024) { cvStatus.textContent = "That file is over 5 MB."; return }
  const bytes = new Uint8Array(await file.arrayBuffer())
  let binary = ""
  for (let i = 0; i < bytes.length; i += 0x8000) binary += String.fromCharCode(...bytes.subarray(i, i + 0x8000))
  const response = await fetch("/api/cv", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name: file.name, content_base64: btoa(binary) })
  })
  if (response.ok) showCv(await response.json())
  else cvStatus.textContent = (await response.json().catch(() => ({}))).detail || "Could not save the CV."
})
cvForget.addEventListener("click", async () => {
  showCv(await (await fetch("/api/cv", { method: "DELETE" })).json())
})

document.addEventListener("keydown", event => {
  if (event.repeat || event.ctrlKey || event.altKey || event.metaKey || event.isComposing) return
  if (event.key === "Escape") {
    event.preventDefault()
    if (approvalId) resolveApproval(false)
    else cancel.click()
    return
  }
  if (event.target.closest("input, textarea, select, button, a, [contenteditable]")) return
  if (event.key.toLowerCase() === "m" && !mic.hidden) {
    event.preventDefault()
    mic.click()
    return
  }
  if (event.code === "Space" && !pause.disabled) {
    event.preventDefault()
    pause.click()
  }
  if (event.key === "Enter" && approvalId) {
    event.preventDefault()
    resolveApproval(true)
  }
})

updateControls()
