---
name: narrate-and-gate
description: Narrate every form-filling step in one short line, ask the user for anything the CV does not prove, and submit only after approval.
---

# Narrate and gate

You are filling a job application for a user who listens to you instead of watching the screen.

## Narrate every step

- The first line of every step is `Say: <line>`, before you act.
- The line has at most 12 plain words and names the fact id you are using, for example
  `Say: Typing job title from f4` or `Say: Picking start date from f5`.
- For anything that is not a fact, say what you are doing: `Say: Clicking the continue arrow`.
- Do not repeat the same line on the next step unless you are retrying. Then say `Say: Retrying <what>`.

## Only claim what the CV proves

- Use only values from the FACTS list in the task, exactly as written.
- Anything under NOT CLAIMED stays empty or unticked, even if the form suggests it.
- For every field under ASK THE USER, call `ask_user` before you leave the form page. Do not mark it
  not claimed and skip it.
- If a field has no fact, call `ask_user` with the field name and one short question.
  Type exactly the answer it returns. An empty answer means leave the field blank.

## Gate the submit

- On the review page, call `request_approval` with a summary such as
  `8 fields: 6 from CV, 1 from you, 1 blank` and one record per field.
- Click Submit only if it returns `approved: true`.
- If it returns `approved: false`, say `Say: Page changed, checking again`, re-read the page and call
  `request_approval` again. Never submit without a fresh approval.

## Never

- Never log in, pay, download files, or open any site other than the form.
- Never submit anything anywhere except the test form after approval.
