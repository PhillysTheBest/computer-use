import assert from "node:assert/strict"
import { test } from "node:test"
import { needsConfirmation } from "./confirm.mjs"

test("a CV-backed field needs nothing", () => {
  assert.equal(needsConfirmation({ field: "email", value: "a@b.c", source: "f2", status: "filled" }), null)
})

test("blank or unproven fields are listed as left blank", () => {
  const item = needsConfirmation({ field: "right_to_work", value: "", source: "blank", status: "blank" })
  assert.equal(item.kind, "blank")
  assert.match(item.reason, /does not prove/)
})

test("a user-given answer is listed to double-check", () => {
  const item = needsConfirmation({ field: "country", value: "United Kingdom", source: "user", status: "asked" })
  assert.equal(item.kind, "asked")
  assert.equal(item.value, "United Kingdom")
})

test("ignores events without a field", () => {
  assert.equal(needsConfirmation({}), null)
  assert.equal(needsConfirmation(null), null)
})

test("a blank field keeps the question the agent could not answer", () => {
  const item = needsConfirmation({ field: "Right to work", value: "", source: "blank", status: "blank", question: "Do you have the right to work in the UK?" })
  assert.match(item.reason, /right to work in the UK/)
})
