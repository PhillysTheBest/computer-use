const assert = require("node:assert/strict")
const { readFile } = require("node:fs/promises")
const http = require("node:http")
const path = require("node:path")
const { test } = require("node:test")
const { chromium } = require("playwright")

const assets = {
  "/": ["index.html", "text/html"],
  "/web/style.css": ["style.css", "text/css"],
  "/web/app.mjs": ["app.mjs", "text/javascript"],
  "/web/narration.mjs": ["narration.mjs", "text/javascript"],
  "/web/receipt.mjs": ["receipt.mjs", "text/javascript"]
}

test("dashboard captions and speaks intents and sends controls to the contracted endpoints", async t => {
  let events
  const posts = []
  function emit(type, data) {
    events.write(`data: ${JSON.stringify({ type, ts: new Date().toISOString(), ...data })}\n\n`)
  }
  const server = http.createServer(async (request, response) => {
    if (request.url === "/api/stream") {
      events = response
      response.writeHead(200, { "Content-Type": "text/event-stream", Connection: "keep-alive" })
      emit("status", { state: "idle", session_id: null })
      return
    }
    if (request.method === "POST") {
      const chunks = []
      for await (const chunk of request) chunks.push(chunk)
      posts.push([request.url, JSON.parse(Buffer.concat(chunks))])
      const statusFor = { "/api/run": "running", "/api/pause": "paused", "/api/resume": "running", "/api/cancel": "cancelled" }
      if (Object.hasOwn(statusFor, request.url)) emit("status", { state: statusFor[request.url], session_id: "demo" })
      response.writeHead(200).end()
      return
    }
    const asset = assets[request.url]
    if (!asset) {
      response.writeHead(404).end()
      return
    }
    const [name, type] = asset
    response.writeHead(200, { "Content-Type": type })
    response.end(await readFile(path.join(__dirname, name)))
  })
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve))
  t.after(() => {
    events?.end()
    server.close()
  })

  const browser = await chromium.launch({ channel: "chrome" })
  t.after(() => browser.close())
  const page = await browser.newPage()
  await page.addInitScript(() => {
    window.spoken = []
    Object.defineProperty(window, "speechSynthesis", {
      value: {
        speak(utterance) {
          window.spoken.push(utterance.text)
          window.finishedSpeaking = () => utterance.onend()
        },
        cancel() {}
      }
    })
  })

  await page.goto(`http://127.0.0.1:${server.address().port}`)
  await page.getByRole("button", { name: "Start demo application" }).click()
  await page.getByText("Filling the application").waitFor()
  await page.locator("h1").click()
  await page.keyboard.press("Space")
  await page.getByText("Paused", { exact: true }).waitFor()
  await page.keyboard.press("Space")
  await page.getByText("Filling the application").waitFor()

  const intents = ["Opening the form", "Filling name", "Filling email", "Filling phone"]
  for (const [step, text] of [...intents, intents.at(-1)].entries()) {
    emit("narration", { text, step })
  }
  await page.getByText("Filling phone", { exact: true }).waitFor()
  assert.equal(await page.getByText("Filling phone", { exact: true }).count(), 1)
  assert.deepEqual(await page.evaluate(() => window.spoken), ["Opening the form"])
  await page.evaluate(() => {
    window.finishedSpeaking()
    window.finishedSpeaking()
  })
  assert.deepEqual(await page.evaluate(() => window.spoken), ["Opening the form", "Filling email", "Filling phone"])

  emit("status", { state: "asking", session_id: "demo" })
  emit("question", { call_id: "q1", field: "right_to_work", question: "Can you work in the UK?" })
  await page.getByLabel("Your answer").pressSequentially("yes")
  await page.getByLabel("Your answer").press("Enter")
  await page.getByLabel("Your answer").waitFor({ state: "hidden" })
  emit("status", { state: "approving", session_id: "demo" })
  const approval = { call_id: "a1", summary: "Eight fields are ready", fields: [], fingerprint: "sha256:demo" }
  emit("approval", approval)
  await page.getByRole("heading", { name: "Review before submitting" }).waitFor()
  await page.keyboard.press("Escape")
  await page.getByRole("heading", { name: "Review before submitting" }).waitFor({ state: "hidden" })

  emit("approval", { ...approval, call_id: "a2" })
  await page.getByRole("heading", { name: "Review before submitting" }).waitFor()
  await page.getByLabel("Change the review page").check()
  await page.getByRole("button", { name: "Approve submission" }).waitFor()
  await page.getByRole("heading", { name: "Review before submitting" }).focus()
  await page.keyboard.press("Enter")
  await page.getByRole("heading", { name: "Review before submitting" }).waitFor({ state: "hidden" })
  emit("approval_result", { approved: false, reason: "page changed after approval was asked" })
  await page.getByRole("alert").filter({ hasText: "page changed" }).waitFor()
  emit("approval", { ...approval, call_id: "a3", fingerprint: "sha256:changed" })
  await page.getByRole("heading", { name: "Review before submitting" }).waitFor()
  await page.keyboard.press("Enter")
  await page.getByRole("heading", { name: "Review before submitting" }).waitFor({ state: "hidden" })
  emit("status", { state: "running", session_id: "demo" })
  await page.getByText("Filling the application").waitFor()
  await page.keyboard.press("Escape")
  await page.getByText("Run cancelled").waitFor()

  const receipt = {
    job_url: "https://example.test/form/index.html",
    submitted: true,
    confirmation_id: "VA-EC123A",
    counts: { from_cv: 1, from_user: 1, blank: 1 },
    fields: [
      { field: "Job title", value: "Backend Intern", source: "f4", source_text: "cv:line 6", checked: true },
      { field: "Right to work in the UK", value: "yes", source: "user", checked: false, seen_value: "" },
      { field: "Cover note", value: "", source: "blank", checked: true }
    ],
    verifier_session: "verifier-demo",
    replay_url: "https://example.test/application-replay",
    verifier_replay_url: "https://example.test/verifier-replay",
    checked_at: "2026-11-28T13:00:00Z"
  }
  emit("receipt", { receipt })
  await page.getByRole("heading", { name: "Application receipt" }).waitFor()
  assert.equal(await page.getByText("Demo application submitted · VA-EC123A").count(), 1)
  assert.equal(await page.getByText("1 from CV, 1 from you, 1 blank").count(), 1)
  assert.equal(await page.getByText("f4 · cv:line 6").count(), 1)
  assert.equal(await page.getByText("Verifier saw a blank field").count(), 1)
  assert.equal(await page.getByRole("link", { name: "Open verifier replay" }).getAttribute("href"), receipt.verifier_replay_url)
  assert.equal(await page.getByRole("link", { name: "Open application replay" }).getAttribute("href"), receipt.replay_url)

  assert.deepEqual(posts, [
    ["/api/run", {}],
    ["/api/pause", {}],
    ["/api/resume", {}],
    ["/api/answer", { call_id: "q1", answer: "yes" }],
    ["/api/approve", { call_id: "a1", approved: false }],
    ["/api/tamper", { on: true }],
    ["/api/approve", { call_id: "a2", approved: true }],
    ["/api/approve", { call_id: "a3", approved: true }],
    ["/api/cancel", {}]
  ])
})
