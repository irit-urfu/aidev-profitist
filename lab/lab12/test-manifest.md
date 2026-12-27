# Independent acceptance manifest

Tests authored without reading application source, existing tests or implementation. UI discovery used only live browser operations inside the execute-only runner on baseline 92df329d445e3ae0abd3b86f787ac25504592b7a. No implementation changes or commits.

Ten isolated browser-context cases:

1. Baseline empty submission: five «Заполните поле» messages and standard summary.
2. E1: exact accessible reset name, type=button, follows submit in the same form.
3. E1: populated city, both dates, travelers and budget cleared; holiday defaults to «Любой»; visa disabled; city receives focus.
4. E1: required validation messages and aria-invalid disappear; next empty submission restores five required errors.
5. E1: focused reset activated with Enter clears populated controls and focuses city.
6. E1: focused reset activated with Space clears populated controls and focuses city.
7. E1: populated invalid data (zero travelers, zero budget, return before departure) generates validation; reset clears values, summary and aria-invalid.
8. E1: empty/repeated reset is safe and generates zero network requests.
9. E1: successful six-result search and selected weather sorting preserved after edit, reset and browser back; body text snapshot preserved.
10. E1: reset visible, touch target at least 44×44 CSS pixels, no horizontal overflow at 360px viewport.

Each case reports PASS or FAIL independently; suite continues after failures. Runtime startup failures produce exit 2. Assertion failures produce exit 1. Browser Date is frozen on 2027-01-15 before any page scripts; valid travel dates are 2027-01-30 / 2027-02-08. No arbitrary sleep is used for sorting: the test waits for the weather selection and observable destination order (warm Denpasar before cold Sheregesh). The short 250ms observation in the zero-network case deliberately detects delayed reset requests. UI choices were learned from browser labels. The suite uses normal application-generated results, without private APIs or fixture injection.

Execution: only checks/test_runner.py, which creates a detached baseline worktree, copies this directory, runs acceptance_tests/reset-form.cjs and removes the worktree. NODE_PATH points to the provided Playwright installation. Browser uses installed Google Chrome.

Recorded baseline execution in red.json: exit 1, one PASS and nine FAIL. All nine E1 failures explicitly report missing «Очистить форму». Baseline validation passes; the history case successfully reaches six results and observable weather sorting before failing on the missing reset button. The populated-invalid case reaches standard validation and invalid fields before the missing-button failure. This is a feature red, not an environment/dependency error. Execution required sandbox escalation to bind localhost; the recorded red run successfully started the server and Chrome.

These tests are ready to freeze before implementation. No further edits are intended without a concrete test defect or an explicitly agreed contract change.

## Justified followup after original red freeze

Independent review identified a verification gap for the already agreed visible exact caption: accessible name and button visibility can remain correct while white text on white background makes the label unreadable. The original ten cases remain unchanged. One additional black-box case requires exact visible innerText «Очистить форму», visible computed style, nonzero opacity and foreground alpha, an opaque own background, and WCAG contrast of at least 4.5:1. It reads computed styles only, uses the rendered text-fill color, alpha-composites foreground if needed, and calculates standard sRGB relative luminance. No source code was inspected.

The followup is evaluated separately on visual-change commit 8daee14. Its evidence is contrast-red.json; the original baseline red.json remains untouched. This strengthens verification of the existing text-label requirement and does not weaken any frozen case.

Observed followup result on 8daee14: exit 1, original ten cases PASS, new caption contrast case FAIL. Measured foreground rgb(255, 255, 255), own background rgb(255, 255, 255), contrast 1.00:1 against required 4.5:1. Recorded in contrast-red.json.
