function safeLink(link, value) {
  link.hidden = true
  link.removeAttribute("href")
  try {
    const url = new URL(value)
    if (url.protocol !== "https:" && url.protocol !== "http:") return
    link.href = url.href
    link.hidden = false
  } catch {
    // Missing links can occur when a verifier or replay is unavailable.
  }
}

function describeSource(field) {
  const note = field.source_text ? ` · ${field.source_text.replace(/^told by you · ?/, "")}` : ""
  if (field.source === "user") return `Told by you${note}`.replace(/ · $/, "")
  if (field.source === "blank") return `Left blank${note}`
  return field.source_text ? `${field.source} · ${field.source_text}` : field.source
}

export function showReceipt(receipt) {
  const panel = document.getElementById("receipt")
  const rows = panel.querySelector("tbody")
  rows.replaceChildren()
  for (const field of receipt.fields) {
    const row = document.createElement("tr")
    row.dataset.checked = String(Boolean(field.checked))
    const heading = document.createElement("th")
    heading.scope = "row"
    heading.textContent = field.field
    row.append(heading)
    const checked = field.checked ? "Verified" : "Unverified"
    for (const value of [field.value || "Left blank", describeSource(field), checked]) {
      const cell = document.createElement("td")
      cell.textContent = value
      row.append(cell)
    }
    if (!field.checked && field.seen_value != null) {
      row.lastElementChild.append(document.createElement("br"), `Verifier saw ${field.seen_value || "a blank field"}`)
    }
    rows.append(row)
  }

  const { from_cv, from_user, blank } = receipt.counts
  panel.querySelector("#receipt-counts").textContent = `${from_cv} from CV, ${from_user} from you, ${blank} blank`
  panel.querySelector("#receipt-status").textContent = receipt.submitted
    ? `Demo application submitted${receipt.confirmation_id ? ` · ${receipt.confirmation_id}` : ""}`
    : "Demo application unsubmitted"

  const checkedAt = panel.querySelector("#receipt-time")
  checkedAt.dateTime = receipt.checked_at
  checkedAt.textContent = new Date(receipt.checked_at).toLocaleString("en-GB")
  safeLink(panel.querySelector("#replay"), receipt.replay_url)
  safeLink(panel.querySelector("#verifier-replay"), receipt.verifier_replay_url)
  panel.hidden = false
}
