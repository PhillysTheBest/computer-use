// "Needs your confirmation": every field the agent could not prove from the CV, so nothing unsure is filled silently.
// Pure helpers (tested in web/confirm.test.mjs) plus a small renderer.

const LABELS = { blank: "Left blank: your CV does not prove it", asked: "You answered: check it is right" }

export function needsConfirmation(event) {
  if (!event || !event.field) return null
  const source = event.source
  if (source === "user" || event.status === "asked") {
    return { field: event.field, value: event.value || "", reason: LABELS.asked, kind: "asked" }
  }
  if (!source || source === "blank" || event.status === "blank" || !event.value) {
    return { field: event.field, value: "", reason: event.question ? `Left blank. Asked: ${event.question}` : LABELS.blank, kind: "blank" }
  }
  return null // a CV fact filled it: nothing to confirm
}

export function createConfirmList(root, countNode, { onChange } = {}) {
  const items = new Map()
  const confirmed = new Set()
  const pretty = name => String(name).replace(/_/g, " ").replace(/^./, c => c.toUpperCase())

  function render() {
    root.replaceChildren()
    for (const [field, item] of items) {
      const li = document.createElement("li")
      const box = document.createElement("input")
      box.type = "checkbox"
      box.id = `confirm-${field.replace(/\W+/g, "-")}`
      box.checked = confirmed.has(field)
      box.addEventListener("change", () => {
        if (box.checked) confirmed.add(field)
        else confirmed.delete(field)
        render()
      })
      const label = document.createElement("label")
      label.htmlFor = box.id
      const name = document.createElement("strong")
      name.textContent = pretty(field)
      const why = document.createElement("span")
      why.textContent = item.kind === "asked" && item.value ? ` ${item.reason}: ${item.value}` : ` ${item.reason}`
      label.append(name, why)
      li.dataset.kind = item.kind
      li.append(box, label)
      root.append(li)
    }
    const open = [...items.keys()].filter(f => !confirmed.has(f)).length
    countNode.textContent = items.size
      ? `${open} of ${items.size} still need your OK. Confirming is only a checklist; Enter on the approval panel is what approves.`
      : "Nothing needs confirming yet."
    if (onChange) onChange({ total: items.size, open })
  }

  return {
    update(event) {
      const item = needsConfirmation(event)
      if (item) items.set(item.field, item)
      else if (event && event.field) items.delete(event.field)
      confirmed.delete(event && event.field) // a changed value needs a fresh OK
      render()
    },
    reset() {
      items.clear()
      confirmed.clear()
      render()
    },
    snapshot: () => [...items.values()]
  }
}
