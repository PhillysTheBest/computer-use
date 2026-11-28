const draftKey = "verified-apply:draft"
const confirmationKey = "verified-apply:confirmation"
const labels = {
  full_name: "Full name",
  email: "Email",
  phone: "Phone",
  job_title: "Job title",
  start_date: "Available start date",
  skills: "Skills",
  right_to_work: "Right to work in the UK",
  cover_note: "Cover note (optional)"
}
const blankFields = Object.fromEntries(Object.keys(labels).map(name => [name, ""]))

function readSaved(key) {
  return JSON.parse(sessionStorage.getItem(key))
}

function renderFields(values) {
  const list = document.querySelector("#fields")
  list.replaceChildren()
  for (const [name, label] of Object.entries(labels)) {
    const term = document.createElement("dt")
    term.textContent = label
    const detail = document.createElement("dd")
    detail.dataset.field = name
    detail.textContent = values[name] || "Left blank"
    list.append(term, detail)
  }
}

let pageStateRequest = Promise.resolve()
function publishFields(fields) {
  const body = JSON.stringify({ url: location.pathname, fields })
  pageStateRequest = pageStateRequest.then(() => fetch("/api/page-state", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body
  })).catch(() => null)
  return pageStateRequest
}

const form = document.querySelector("#application")
if (form) {
  const draft = readSaved(draftKey) || blankFields
  const skills = [...form.querySelectorAll('[name="skills"]')]
  for (const name of Object.keys(labels)) {
    if (name !== "skills") form.elements.namedItem(name).value = draft[name] || ""
  }
  for (const skill of skills) {
    skill.checked = (draft.skills || "").split(", ").includes(skill.value)
  }

  function collectFields() {
    const values = new FormData(form)
    return Object.fromEntries(Object.keys(labels).map(name => [name, values.getAll(name).join(", ")]))
  }

  const dateInput = form.elements.namedItem("start_date")
  const pickedDate = document.querySelector("#picked-date")
  const dates = document.querySelector("#dates")
  const dateButtons = []
  function selectDate(value) {
    dateInput.value = value
    pickedDate.textContent = value || "No date selected"
    for (const button of dateButtons) {
      button.setAttribute("aria-pressed", String(button.value === value))
    }
  }

  for (let day = 1; day <= 31; day++) {
    const button = document.createElement("button")
    button.type = "button"
    button.tabIndex = -1
    button.value = `2027-01-${String(day).padStart(2, "0")}`
    button.textContent = day
    button.setAttribute("aria-label", `${day} January 2027`)
    button.addEventListener("click", event => {
      if (event.detail > 0) {
        selectDate(button.value)
        publishFields(collectFields())
      }
    })
    dates.append(button)
    dateButtons.push(button)
  }
  selectDate(dateInput.value)
  publishFields(collectFields())
  form.addEventListener("change", () => publishFields(collectFields()))

  form.addEventListener("submit", async event => {
    event.preventDefault()
    const fields = collectFields()
    sessionStorage.setItem(draftKey, JSON.stringify(fields))
    sessionStorage.removeItem(confirmationKey)
    await publishFields(fields)
    location.assign("review.html")
  })
}

const review = document.querySelector("#review")
if (review) {
  const draft = readSaved(draftKey)
  if (draft) {
    const tamper = document.querySelector("#tamper")
    const status = document.querySelector("#submission-status")
    const submit = document.querySelector("#submit-demo")
    let remoteTamper = false
    const reviewFields = () => ({
      ...draft,
      job_title: tamper.checked || remoteTamper ? `${draft.job_title} (changed)` : draft.job_title
    })
    const refreshReview = () => {
      const fields = reviewFields()
      renderFields(fields)
      publishFields(fields)
    }
    async function pollTamper() {
      try {
        const response = await fetch("/api/tamper", { cache: "no-store" })
        if (!response.ok) return
        const { on } = await response.json()
        if (typeof on === "boolean" && on !== remoteTamper) {
          remoteTamper = on
          refreshReview()
        }
      } catch {
        // A static fixture has no remote tamper endpoint.
      }
    }

    tamper.checked = false
    refreshReview()
    tamper.addEventListener("change", refreshReview)
    const timer = setInterval(pollTamper, 1000)
    window.addEventListener("pagehide", () => clearInterval(timer), { once: true })
    pollTamper()
    review.hidden = false

    submit.addEventListener("click", async () => {
      submit.disabled = true
      try {
        await pollTamper()
        const fields = reviewFields()
        await pageStateRequest
        const response = await fetch("/api/submit-allowed", { cache: "no-store" }).catch(() => null)
        const standalone = !response || response.status === 404
        const approval = standalone ? { allowed: true } : await response.json().catch(() => ({}))
        if (!approval.allowed || fields.job_title !== reviewFields().job_title) {
          status.textContent = "Blocked: not approved"
          return
        }

        const suffix = crypto.randomUUID().replaceAll("-", "").slice(0, 6).toUpperCase()
        sessionStorage.setItem(confirmationKey, JSON.stringify({ reference: `VA-${suffix}`, fields }))
        location.assign("confirmation.html")
      } finally {
        submit.disabled = false
      }
    })
  } else {
    publishFields(blankFields)
    document.querySelector("#missing").hidden = false
  }
}

const confirmation = document.querySelector("#confirmation")
if (confirmation) {
  const submitted = readSaved(confirmationKey)
  if (submitted) {
    document.querySelector("#confirmation-title").textContent = "Demo application received"
    document.querySelector("#reference").textContent = submitted.reference
    renderFields(submitted.fields)
    publishFields(submitted.fields)
    confirmation.hidden = false
  } else {
    document.querySelector("#missing").hidden = false
  }
}
