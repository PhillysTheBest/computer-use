const assert = require("node:assert/strict")
const { readFile } = require("node:fs/promises")
const http = require("node:http")
const path = require("node:path")
const { test } = require("node:test")
const { chromium } = require("playwright")

const fileTypes = {
  "/form/job.html": ["job.html", "text/html"],
  "/form/index.html": ["index.html", "text/html"],
  "/form/review.html": ["review.html", "text/html"],
  "/form/confirmation.html": ["confirmation.html", "text/html"],
  "/form/form.js": ["form.js", "text/javascript"],
  "/form/style.css": ["style.css", "text/css"]
}

test("demo form changes review values and confirms the values submitted", async t => {
  let allowed = false
  let tamperOn = false
  let submitted
  const pageStates = []
  const server = http.createServer(async (request, response) => {
    if (request.url === "/api/submission") {
      if (request.method === "POST") {
        assert.equal(allowed, true)
        const chunks = []
        for await (const chunk of request) chunks.push(chunk)
        submitted = {
          ...JSON.parse(Buffer.concat(chunks)),
          reference: "VA-ABCDEF",
          submitted_at: new Date().toISOString()
        }
        const { reference, submitted_at } = submitted
        response.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify({ reference, submitted_at }))
      } else if (submitted) {
        response.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify(submitted))
      } else {
        response.writeHead(404).end()
      }
      return
    }
    if (request.url === "/api/page-state") {
      const chunks = []
      for await (const chunk of request) chunks.push(chunk)
      pageStates.push(JSON.parse(Buffer.concat(chunks)))
      response.writeHead(200).end()
      return
    }
    if (request.url === "/api/tamper" || request.url === "/api/submit-allowed") {
      const payload = request.url === "/api/tamper" ? { on: tamperOn } : { allowed }
      response.writeHead(200, { "Content-Type": "application/json" }).end(JSON.stringify(payload))
      return
    }
    const file = fileTypes[request.url]
    if (!file) {
      response.writeHead(404).end()
      return
    }
    const [name, type] = file
    response.writeHead(200, { "Content-Type": type })
    response.end(await readFile(path.join(__dirname, name)))
  })
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve))
  t.after(() => server.close())

  const base = `http://127.0.0.1:${server.address().port}`
  const browser = await chromium.launch({ channel: "chrome" })
  t.after(() => browser.close())
  const page = await browser.newPage({ viewport: { width: 390, height: 844 } })
  const verifier = await browser.newPage()
  await verifier.goto(base + "/form/confirmation.html")
  await verifier.getByText("No submission yet").waitFor()

  await page.goto(base + "/form/job.html")
  await page.getByRole("heading", { name: "Backend Intern" }).waitFor()
  for (const keyword of ["Python", "SQL", "Right to work in the UK", "Kubernetes"]) {
    await page.getByText(keyword).waitFor()
  }
  await page.getByRole("link", { name: "Open the demo application form" }).click()
  await page.waitForURL("**/form/index.html")
  await page.getByLabel("Full name").fill("Morgan Example")
  await page.getByLabel("Email").fill("morgan@example.test")
  await page.getByLabel("Job title").fill("Backend Intern")
  await page.getByLabel("Phone").fill("07700 900123")
  await page.getByLabel("Python").check()
  await page.getByLabel("SQL").check()

  const date = page.getByRole("button", { name: "12 January 2027" })
  await date.press("Enter")
  assert.equal(await page.locator("#picked-date").textContent(), "No date selected")
  await date.click()
  assert.equal(await page.locator("#picked-date").textContent(), "2027-01-12")

  await page.getByRole("button", { name: "", exact: true }).click()
  await page.waitForURL("**/review.html")
  const title = page.locator('[data-field="job_title"]')
  const tamper = page.getByRole("checkbox")
  assert.equal(await title.textContent(), "Backend Intern")
  assert.equal(await page.locator('[data-field="right_to_work"]').textContent(), "Left blank")
  await tamper.check()
  assert.equal(await title.textContent(), "Backend Intern (changed)")
  await tamper.uncheck()
  assert.equal(await title.textContent(), "Backend Intern")
  tamperOn = true
  await page.waitForFunction(() => document.querySelector('[data-field="job_title"]').textContent.endsWith("(changed)"))
  tamperOn = false
  await page.waitForFunction(() => document.querySelector('[data-field="job_title"]').textContent === "Backend Intern")
  await page.getByRole("button", { name: "Submit demo application" }).click()
  await page.getByText("Blocked: not approved").waitFor()
  await page.getByRole("link", { name: "Edit application" }).click()
  assert.equal(await page.getByLabel("Full name").inputValue(), "Morgan Example")
  assert.equal(await page.locator("#picked-date").textContent(), "2027-01-12")

  await page.getByLabel("Right to work in the UK").selectOption("yes")
  await page.getByRole("button", { name: "", exact: true }).click()
  await page.waitForURL("**/review.html")
  await tamper.check()
  allowed = true
  await page.getByRole("button", { name: "Submit demo application" }).click()
  await page.waitForURL("**/confirmation.html")
  await page.getByText("VA-ABCDEF").waitFor()
  assert.equal(await page.getByRole("heading").textContent(), "Demo application received")
  assert.match(await page.locator("#reference").textContent(), /^VA-[A-F0-9]{6}$/)
  assert.equal(await page.locator('[data-field="skills"]').textContent(), "Python, SQL")
  assert.ok(pageStates.some(state => state.url === "/form/review.html" && state.fields.job_title === "Backend Intern (changed)"))
  assert.equal(await title.textContent(), "Backend Intern (changed)")
  assert.equal(await page.locator('[data-field="right_to_work"]').textContent(), "yes")
  assert.equal(submitted.url, "/form/review.html")
  await verifier.reload()
  await verifier.getByText("VA-ABCDEF").waitFor()
  assert.equal(await verifier.locator('[data-field="job_title"]').textContent(), "Backend Intern (changed)")
})
