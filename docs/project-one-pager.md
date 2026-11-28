# Verified Apply

## One-sentence description
A job application agent you can hear, stop and trust: it fills a real application form on screen, speaks every step, claims only what your CV proves, and submits only after you approve the exact screen.

## Problem
Long job application forms lock people out. Dyslexia, low vision, keyboard-only use and English as a second language all make them harder. Computer-use agents do not fix this: a 2026 CHI study (A11y-CUA, arxiv.org/abs/2602.09310) found the best agent completed 78.3% of tasks by default but only 41.67% keyboard-only and 28.3% with a magnifier, because blind and low-vision users cannot see what the agent is doing.

## Target user
Anyone who finds long forms hard, and anyone who cannot or does not want to watch the screen: people with dyslexia, low vision or keyboard-only needs, people using English as a second language, and anyone multitasking.

## Proposed solution
1. The user gives a CV, held as a list of facts that each carry an id, and a job link.
2. An H agent opens the real form in the cloud browser and fills it field by field.
3. Before each step it says one plain line aloud; the same line appears in an on-screen log.
4. If a field is not in the CV, it stops and asks the user. Anything the CV cannot prove is marked "not claimed" and is never typed.
5. Space pauses, Esc cancels, and the user can type into any field and hand control back.
6. On the last screen it reads a summary (fields from the CV, from the user, left blank). Approval is tied to the page address and field values, so if the page changes the approval is void and it asks again.
7. A separate read-only session re-opens the result and produces a receipt: every field, its value, its source and whether it was checked, with a replay link.

## Track alignment
Theme: agents that improve the customer experience, built on the H Agents API.
- Use of computer use (25%): the agent clicks and types through a real form that has no API.
- Technical execution and reliability (25%): one end-to-end flow, a separate verifier, and a recorded backup run.
- Usefulness and impact (20%): a specific frustration, with the A11y-CUA gap as evidence.
- Originality (15%): see Differentiation.
- UX and user control (10%): keyboard pause, cancel and takeover, and approval before submit.
- Demo clarity (5%): a rehearsed 60-second script.

## Differentiation
Other job agents have won hackathons (Nori, JobAgent). Verified Apply keeps their best idea, a provenance trail where nothing is claimed that the CV does not prove, and adds what they did not offer:
- the agent's actions are spoken and controllable from the keyboard, so the user does not need to watch the screen;
- approval is tied to the exact screen the user heard;
- a separate verifier checks the result and issues a receipt.

## MVP demonstration
A 60-second run on a test form we host. A judge presses Space mid-run and the agent pauses; the agent asks one question the CV cannot answer; the page is changed on the review screen and the approval cancels; the verifier reads back the confirmation and the receipt appears with sources.

## Technical approach
- Agent: `h/web-surfer-pro` in the `h/browser` cloud environment, with one skill that tells it to say its intent first and to stop before submit or pay.
- Tools: ask-user and request-approval, both handled by our app.
- Control: pause, resume, `send_message` and cancel on the keys; live step events drive the narration.
- Verification: a second, read-only session with structured output for the receipt.
- Proof: the Agent View replay link goes into the receipt.

## Risks and fallbacks
Top three assumptions and how each will be tested.
1. Custom tools can hold a run until the user approves. Test: hello run by 13:00. Fallback: stop the run at the review screen and start a new one after approval.
2. Step events are fine-grained enough for narration. Test: log events from the first run. Fallback: narrate from the agent's own intent lines.
3. Approval tied to page address and field values works on our form. Test: the tamper switch on the test form. Fallback: ask again after any page change.

Also: the demo runs on a test form with traps (mouse-only date picker, unlabelled button, a field the CV cannot answer). A real public form is a stretch, stopped before submit. Accessibility figures come from the A11y-CUA paper, not from our own testing.

## Out of scope
- Submitting real applications; we use a fake CV.
- Cover-letter writing, job search and interview practice.
- Account creation and CAPTCHAs on real job sites.
