# Form traps

Each trap below failed a real send at least once. The fix is the one that worked.

| Symptom | Cause | Fix |
|---|---|---|
| Click on submit does nothing, or hits the wrong element | A cookie or consent overlay covers the button: OneTrust, TrustArc, Ketch, Osano, Usercentrics, a HubSpot banner, a Qualified chat widget | Run `scripts/declutter.js`, take a new snapshot, then click |
| A ref fails right after you pick a dropdown value | The form re-rendered and the refs went stale | Take a new snapshot. Click by role and name, not by an old ref |
| A Google Form listbox ignores clicks on an option | The listbox wants the keyboard | Focus it, press the arrow keys, then Enter |
| A custom combobox shows no change after you type | It is not a native select | Click the box, then click the option in the list that opens |
| A React select shows the value, but the form says it is empty | The framework did not see a change event | Set the value with the native value setter, then dispatch `input` and `change` |
| A required Salesforce Experience Cloud checkbox will not tick on click | The control listens for keyboard input | Only for a required box the owner approved, such as a privacy-notice acknowledgement: focus it, then press Space. Never tick a marketing opt-in or a captcha |
| A Marketo form in an iframe loses values after a dependent select | The form re-rendered when the select changed | Fill the select first. Then re-fill and re-check every field |
| Only an email field shows | A multi-step form | Submit the email, wait, then fill the next step |
| The country or state field is missing | It appears only after another select | Pick the country first, wait, then take a new snapshot |
| The iframe vanishes after submit, with no thank-you | The form may or may not have sent | Log `Submitted (unconfirmed)` |
| Submit leads to a Calendly, SavvyCal or HubSpot booking page | The lead may have gone through before the booking step. Not measured | Do not book. Log `Partial` with "booking offered, not booked" |
| A checkbox, image grid or sum appears before submit | A captcha | Stop. Log `Not sent (captcha)` and hand the URL to the owner |
| A required field asks for company size or seat count | The form is built for sales leads | Give the true value. If you do not know it, hand the form to the owner. Log what you chose |
| A marketing opt-in box is ticked by default | A form default | Untick it. If the form will not submit without it, log the forced opt-in |

## Check before you call it sent

1. Read the page text after submit. Look for "thank you", "received", or "we'll be in touch".
2. If the text is not clear, take a screenshot and look at it.
3. A click that returned no error is not proof. Many forms fail without a message.
