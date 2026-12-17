---
name: new-ios-app
description: "The checklist from the first idea to a live iPhone app on the App Store, with a tick box and the exact command or file for each step: name search in the US and Canadian stores, bundle id, template setup, support and privacy pages, free-app mode, Game Center, ads off then on, localization, store kit, age rating, App Privacy, valid game categories, mainland China territory, review notes, ad hoc build, App Store export, release script, submit, release type, checks after approval, and the one-new-app-per-day rule. Use when someone says 'new iOS app', 'ship another game', 'new app checklist' or 'what do I do next for this app'."
---

# new-ios-app

One new app goes through the same steps every time. Do them in order. Tick each box only when its stop condition is true.
The commands come from the iOS app template this skill was written with. Map them to your own scripts.
Related skills: [apple-app-release](../apple-app-release/SKILL.md) for evidence and review, [ios-store-localization](../ios-store-localization/SKILL.md) for store text and screenshots, [ios-review-resubmit](../ios-review-resubmit/SKILL.md) after a rejection.

## Rules that never bend

- **One new app per day.** Similar apps released in a burst can trigger spam review rules. Write the date of each submission in the app log. Do not submit a second new app on the same day.
- **Never submit for review for the owner.** Prepare everything. The owner presses Submit, or says "submit" in the same turn.
- **Never publish to a store without the owner's go.** A build, an upload and a store record are not a release.
- **Keep release manual.** Set the release type so that the owner releases after approval.
- **Never print or commit keys, contact details or phone numbers.**

## 0. Before you start

- [ ] The owner named the idea and its niche. One niche, one app.
- [ ] The Mac is not busy: one build at a time, `nice` on every heavy job. `scripts/ci-local` is the only full build before a push.
- [ ] The accounts work: App Store Connect API key (read the config file only), the model hub, GitHub.

## 1. Name

- [ ] Search the US and Canadian App Store for 5 candidate names. Save the result: `name-check.json` (date, query, exact matches). An exact match is out.
- [ ] Keep names within 30 characters. Keep a ranked list. App Store Connect decides at record creation, so keep two spares.
- [ ] Check that no trademark or known game name sits inside the name.

## 2. Identity

- [ ] Register the bundle id (`com.<owner>.<family>.<app>`) with the capabilities the app needs (Game Center, Push if used). Use the API, not the portal.
- [ ] Create the App Store Connect record in the browser with the first free name (`asc_newapp.py <bundle-id> <sku> <name1> <name2>`). Keep the app id in the kit.
- [ ] Set the primary locale to `en-US`. The record name must equal the `en-US` name in the kit.

## 3. Code

- [ ] `scripts/new-app <niche> --name "<Name>" --bundle-id <id>` and edit `niches/<id>/niche.json`. The app speaks the T0 and T1 languages from the first commit. Add `--no-translate` only when offline.
- [ ] Build the core job in `niches/<id>/Sources/` only. Write the failing scenario first. Prefer UI scenario tests.
- [ ] Free-app mode: a game with no products makes **no** StoreKit call. An inactive Paid Apps agreement must not break the app.
- [ ] Ads off in version 1.0. Set `advertising` to false in the age answers and keep App Privacy at "Data Not Collected". Turn ads on in a later version and redo both.
- [ ] Game Center ids, with the capability on: `asc_growth.py <app-id> <slug> --bundle <bundle-id>` creates leaderboards and achievements. The items go live with the next version.
- [ ] Growth pack and multiplayer blocks from the template packages, when the app needs them. Same-seed races need no server.
- [ ] `scripts/check-l10n` passes. `scripts/ci-local` passes once, at the end of the stack.

## 4. Public pages

- [ ] Support page and privacy page live on your static site or Worker, with no sign-in. Add the game to the page table (`gamePages(slug, name, howToPlay)` in the site source). Check both URLs with `curl -I`.
- [ ] The privacy page says what the app collects. For version 1.0 that is nothing.
- [ ] Put both URLs in `listing.json` (`supportUrl`, `privacyUrl`).

## 5. Store kit

Folder `<kit>/`: `listing.json`, `age-rating.json`, `app-privacy.json`, `review-notes.txt`, `icon-1024.png`, `raw/`, `shots/`.

- [ ] `listing.json`: name, subtitle, promotional text, description, keywords, what's new, URLs, copyright, categories. Every limit passes (`scripts/l10n` checker).
- [ ] Categories: a primary category and, if wanted, a secondary one that differs from it. Game subcategories must exist in Apple's list (`GAMES_PUZZLE`, `GAMES_ACTION` and so on). **There is no `Arcade` subcategory.** The script reports an invalid one and does not set it.
- [ ] Age rating: honest answers in `age-rating.json`. Mild cartoon violence counts as `INFREQUENT_OR_MILD`. Write the expected result (9+ or 4+) in the notes.
- [ ] App Privacy: "Data Not Collected" for 1.0, published (the browser step), and read back from the page.
- [ ] Review notes: what the app is, how to reach gameplay in two steps, no sign-in, free, no ads in 1.0, no network. No contact details in the file. The script copies the contact from an app that has one.
- [ ] Icon: 1024 px, no alpha, no rounded corners.
- [ ] Screenshots: real captures from the build you submit, 1320×2868. Frame them with `scripts/store-frames`. Keep the raw captures.

## 6. Localization

- [ ] Write the glossary (the game name and the mechanic words) and the style note (tone, claims you will not make).
- [ ] `scripts/localize-store <kit> --tier T1,T2`. Read `L10N-REPORT.md`. Tier C locales are skipped.
- [ ] `scripts/store-frames <kit> --tier T1,T2 --sheets`. Look at every contact sheet. Fix clipped text, boxes and wrong scripts.
- [ ] Write `promo-text.json` lines for a live app, so you can set them through the API later.
- [ ] Say in the report which locales use the English capture with a localized caption.

## 7. Builds

- [ ] Ad hoc build for the owner to test on the phone (`archive.sh`, hosted on the private install page). Wait for the owner's feedback before the App Store build. Run a beginner test first: can a stranger say why something happened?
- [ ] App Store export: version and build match `listing.json`. Do not upload yet unless the owner said so.
- [ ] Keep the IPA and the archive outside Git.

## 8. Release script

- [ ] `scripts/asc/asc_release.py <app-id> <kit> <ipa> --dry-run`. Read the plan for each locale.
- [ ] Run it detached: `--detach`. It uploads, sets the version, localizations, categories, screenshots, pricing, China, age, privacy and review details. It never submits.
- [ ] Read the final audit. Every line must say OK.
- [ ] **Mainland China is off.** A new app cannot be submitted while it is on: two China compliance forms block the submission (`NEW_APP_SUBMISSION_BLOCK`). The script does it. Check the audit line.
- [ ] Build match: the script matches build number **and** the version train. Build 1 of 1.0 is not build 1 of 1.1.

## 9. Submit

- [ ] The owner reads the audit and says to submit. Then submit the version in App Store Connect (browser, or the owner presses it).
- [ ] Release type is **manual** (or after approval). Write the submission date in the log.
- [ ] Waiting for Review proves the submission. Ready for Review is a draft.

## 10. After approval

- [ ] Pending Developer Release proves approval. Release only with the owner's word.
- [ ] After release, open the store link in each of three storefronts (US, FR, JP). Check name, subtitle and screenshots.
- [ ] Set promotional text per locale through the API. It needs no new version.
- [ ] Note the app id and the link. Send the link to the owner.
- [ ] Plan version 1.1: Game Center, growth, ads if wanted. Redo age answers and App Privacy when ads turn on. Check that China is still off on every new version.

## Traps from real releases

- A live app has two app infos. The live one is locked (409 on name, categories, age rating). Edit the new one.
- `releaseType` must be set again on a new version of a live app.
- The build list can come back empty for a moment. Look again before you create a version.
- What's new is not editable on a first release.
- The API has no `APP_IPHONE_69` screenshot type. File 6.9-inch images under `APP_IPHONE_67`.
- A secondary category equal to the primary is refused.
- Age rating attributes sometimes have a different API name. The script reports what the API did not accept.
- Long runs die with their shell. Start them in a new session (`start_new_session`; macOS has no `setsid`).
- Another agent can hold the one build lock for 30 minutes. Start the run detached and read the log.
- A bot that throws things can push a boss out of the screenshot. Use a no-throw flag for captures.
- A stale build lock needs a check before you remove it.
- Never rely on the exit code of a delegated job. Judge it on its diff.
