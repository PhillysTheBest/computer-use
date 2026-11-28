# Dashboard accessibility review

Issue [#50](https://github.com/PhillysTheBest/computer-use/issues/50). Baseline `87b8479`, Windows Chrome 159, 1280×800 and 320×800 viewports. A local fixture supplied the dashboard events, so the same states can be compared after J4. The browser accessibility tree and colour values were checked with reference to [WCAG 2.2](https://www.w3.org/TR/WCAG22/) and the [Web Interface Guidelines](https://github.com/vercel-labs/web-interface-guidelines). The screenshots are local QA evidence.

| Severity | Finding | Fix or cut before freeze |
| --- | --- | --- |
| High | `web/style.css:97` The layout occupies 374 px at a 320 px viewport. The agent screen and its step indicator extend past the right edge. This breaks narrow-screen and zoom use (WCAG 1.4.10). [Screenshot](../video/exports/ui-review/dashboard-320.png) | A Chrome-only trial with a `minmax(0, 1fr)` track, `min-width: 0` on grid children, and a wrapping screen header reduced the page to 320 px. Recheck with the question, approval and receipt visible. |
| Medium | `web/index.html:50`, `web/app.mjs:366` The persistent guide says Esc cancels. During approval, Esc sends `approved:false` for the current request, leaving the run able to ask again. The panel labels the action correctly, but the two visible instructions disagree. [Screenshot](../video/exports/ui-review/escape-approval-label.png) | Keep the approval-specific Esc label in the panel. Make the persistent guide reflect the active state or remove its Esc hint while approval is open. |
| Medium | `web/app.mjs:80` Enter submits the question and removes the focused input. Chrome returns focus to the document body. A keyboard user must find the controls again after answering (WCAG 2.4.3). [Screenshot](../video/exports/ui-review/answer-dismissed.png) | When a panel closes and still contains focus, move focus to the next meaningful control or status. Preserve focus when the user has already moved elsewhere. |
| Low | `web/index.html:12` The page title is styled as bold text. The accessibility tree starts with level-two headings and has no level-one heading. [Screenshot](../video/exports/ui-review/desktop-heading-and-focus.png) | Mark “Verified Apply” as the page heading and preserve the current visual styling. |

## Checks that passed

- Tab reaches Start with a visible focus outline. Enter starts the demo. Tab and Space can pause and resume. The question moves focus to its labelled input, and the approval moves focus to its named heading.
- One narration update appears in the on-screen caption and the named activity log. Muting voice leaves text available.
- Sampled body and muted text exceed 4.5:1, including muted text on white at 7.11:1 and the header tagline at 8.68:1.
- Empty states explain what to do or what will appear. A fixture failure is exposed as an alert with its message. [Screenshot](../video/exports/ui-review/dashboard-error.png)

## Recheck after J4

Verify at 320 px and desktop. Start with the keyboard, enter a job URL, and follow focus through job loading, keyword results, CV and cover letter, and the next action. Check an invalid URL and a read failure. Confirm that CV evidence and unproven keywords have visible text labels, and that the narration remains available without audio. Check that the test-form approval and receipt stay reachable from the keyboard.

This review inspected the browser accessibility tree. A screen-reader session and the new job step remain to be checked.
