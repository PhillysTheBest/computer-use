const assert = require("node:assert/strict")
const { readFile } = require("node:fs/promises")
const http = require("node:http")
const path = require("node:path")
const { test } = require("node:test")
const { chromium } = require("playwright")

const screenshot = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a2ioAAAAASUVORK5CYII=",
  "base64"
)

const assets = {
  "/": ["index.html", "text/html"],
  "/web/style.css": ["style.css", "text/css"],
  "/web/app.mjs": ["app.mjs", "text/javascript"],
  "/web/narration.mjs": ["narration.mjs", "text/javascript"],
  "/web/receipt.mjs": ["receipt.mjs", "text/javascript"],
  "/web/replay.mjs": ["replay.mjs", "text/javascript"],
  "/web/confirm.mjs": ["confirm.mjs", "text/javascript"]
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
      response.write("retry: 100\n\n") // reconnect fast when the test drops the stream
      emit("status", { state: "idle", session_id: null })
      return
    }
    if (request.url === "/api/tts") {
      request.resume()
      response.writeHead(503).end()
      return
    }
    if (request.url === "/api/screen/1") {
      response.writeHead(200, { "Content-Type": "image/png" }).end(screenshot)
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
  page.setDefaultTimeout(5000)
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
  await page.getByRole("button", { name: "Start application" }).click()
  await page.getByText("Filling the application").waitFor()
  await page.locator("#screen-heading").click()
  await page.keyboard.press("Space")
  await page.getByText("Paused", { exact: true }).waitFor()
  await page.keyboard.press("Space")
  await page.getByText("Filling the application").waitFor()

  emit("screen", { step: 1, url: "/api/screen/1", page: "https://example.test/form/index.html" })
  await page.getByRole("img", { name: "Live screenshot of the agent's browser" }).waitFor()
  await page.getByText("example.test/form/index.html", { exact: true }).waitFor()

  const intents = ["Opening the form", "Filling name", "Filling email", "Filling phone"]
  for (const [step, text] of [...intents, intents.at(-1)].entries()) {
    emit("narration", { text, step })
  }
  const phoneCaption = page.getByRole("log").getByText("Filling phone", { exact: true })
  await phoneCaption.waitFor()
  assert.equal(await phoneCaption.count(), 1)
  await page.waitForFunction(() => window.spoken.length === 1)
  assert.deepEqual(await page.evaluate(() => window.spoken), ["Opening the form"])
  await page.evaluate(() => window.finishedSpeaking())
  await page.waitForFunction(() => window.spoken.length === 2)
  await page.evaluate(() => window.finishedSpeaking())
  await page.waitForFunction(() => window.spoken.length === 3)
  assert.deepEqual(await page.evaluate(() => window.spoken), ["Opening the form", "Filling email", "Filling phone"])

  emit("status", { state: "asking", session_id: "demo" })
  emit("question", { call_id: "q1", field: "right_to_work", question: "Can you work in the UK?" })
  await page.getByLabel("Your answer").pressSequentially("yes")
  await page.getByLabel("Your answer").press("Enter")
  await page.getByLabel("Your answer").waitFor({ state: "hidden" })
  emit("status", { state: "approving", session_id: "demo" })
  const approval = { call_id: "a1", summary: "Eight fields are ready", fields: [{ field: "job_title", value: "Backend Intern" }], fingerprint: "sha256:demo" }
  const approvalHeading = page.getByRole("heading", { name: "Approve this exact page?" })
  emit("approval", approval)
  await approvalHeading.waitFor()
  assert.deepEqual(await page.locator("#approval-fields dt").allTextContents(), ["Job title"])
  await page.keyboard.press("Escape")
  await approvalHeading.waitFor({ state: "hidden" })

  emit("approval", { ...approval, call_id: "a2" })
  await approvalHeading.waitFor()
  await page.getByRole("checkbox", { name: "Demo: change the page after it was read" }).check()
  await page.waitForFunction(() => !document.getElementById("approve").disabled)
  await approvalHeading.focus()
  await page.keyboard.press("Enter")
  await approvalHeading.waitFor({ state: "hidden" })
  emit("approval_result", { approved: false, reason: "page changed after approval was asked" })
  await page.getByRole("alert").filter({ hasText: "page changed" }).waitFor()
  emit("approval", { ...approval, call_id: "a3", fingerprint: "sha256:changed" })
  await approvalHeading.waitFor()
  await page.keyboard.press("Enter")
  await approvalHeading.waitFor({ state: "hidden" })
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
  assert.equal(await page.getByRole("link", { name: "Replay the verifier" }).getAttribute("href"), receipt.verifier_replay_url)
  assert.equal(await page.getByRole("link", { name: "Replay the application" }).getAttribute("href"), receipt.replay_url)

  // A dropped stream shows a polite reconnect line, then a short "restored" line; fields stay.
  emit("field", { field: "job_title", value: "Backend Intern", source: "f4" })
  await page.locator('#fields [data-field="job_title"]').waitFor()
  assert.equal(await page.locator("#connection").isHidden(), true)
  events.end()
  await page.getByRole("status").filter({ hasText: "Connection lost. Reconnecting…" }).waitFor()
  await page.getByRole("status").filter({ hasText: "Reconnected. Progress restored." }).waitFor()
  assert.equal(await page.locator('#fields [data-field="job_title"] .fvalue').textContent(), "Backend Intern")
  assert.equal(await page.getByRole("alert").filter({ hasText: "Connecting" }).count(), 0)
  await page.locator("#connection").waitFor({ state: "hidden", timeout: 5000 })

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
