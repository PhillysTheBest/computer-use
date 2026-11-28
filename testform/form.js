const draftKey = "verified-apply:draft"
const confirmationKey = "verified-apply:confirmation"
const labels = {
  full_name: "Full name",
  email: "Email",
  job_title: "Job title",
  start_date: "Available start date",
  right_to_work: "Right to work in the UK"
}

function readFields(key) {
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

const form = document.querySelector("#application")
if (form) {
  const draft = readFields(draftKey) || {}
  for (const name of Object.keys(labels)) {
    form.elements.namedItem(name).value = draft[name] || ""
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
      if (event.detail > 0) selectDate(button.value)
    })
    dates.append(button)
    dateButtons.push(button)
  }
  selectDate(dateInput.value)

  form.addEventListener("submit", event => {
    event.preventDefault()
    sessionStorage.setItem(draftKey, JSON.stringify(Object.fromEntries(new FormData(form))))
    sessionStorage.removeItem(confirmationKey)
    location.assign("review.html")
  })
}

const review = document.querySelector("#review")
if (review) {
  const draft = readFields(draftKey)
  if (draft) {
    const tamper = document.querySelector("#tamper")
    const reviewFields = () => ({
      ...draft,
      job_title: tamper.checked ? `${draft.job_title} (changed)` : draft.job_title
    })
    tamper.checked = false
    renderFields(reviewFields())
    tamper.addEventListener("change", () => renderFields(reviewFields()))
    review.hidden = false

    document.querySelector("#submit-demo").addEventListener("click", () => {
      sessionStorage.setItem(confirmationKey, JSON.stringify(reviewFields()))
      location.assign("confirmation.html")
    })
  } else {
    document.querySelector("#missing").hidden = false
  }
}

const confirmation = document.querySelector("#confirmation")
if (confirmation) {
  const submitted = readFields(confirmationKey)
  if (submitted) {
    document.querySelector("#confirmation-title").textContent = "Demo application received"
    renderFields(submitted)
    confirmation.hidden = false
  } else {
    document.querySelector("#missing").hidden = false
  }
}
