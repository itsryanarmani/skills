---
name: ios-store-localization
description: "Localize an iPhone app's App Store listing and screenshots for every storefront: a locale model with tiers, Apple's field limits (keywords in UTF-8 bytes), translation by two different models, native keyword research, automatic checks, a back-translation sample, confidence tiers A/B/C, captions in the right font and direction, and a per-locale release sync that never submits. Use when someone asks to translate store text, make screenshots for other countries, add languages to an app listing, or set up a repeatable localization pipeline for new apps."
---

# ios-store-localization

A customer in France should read a French listing and see French screenshots. The same holds for every storefront you serve.
This skill turns that into a repeatable pipeline: one source listing in, one reviewed listing per locale out.
The commands below come from the iOS app template this skill was written with. Map them to your own scripts.

## When not to use it

- The app's own text is not localized and you only want store text. This skill still works, but say so in the report. The store shows the translated listing and the app opens in English.
- You need a legal or medical claim in another country. A model cannot clear that. Ask a person.

## Safety gates

- **Never upload from the pipeline.** The localization step writes files. A separate release script uploads. The release script never submits for review.
- **Never change a live app's store text with this skill.** Store text and screenshots change with the next version. Promotional text is the one field that changes at any time.
- **Never send proprietary or work source to a third-party model.** Use the models your account allows for that repository.
- **Never claim a translation is reviewed when only a model read it.** The tier says what happened.

## 1. Pick the locales

Keep a data file with every App Store Connect locale you ship: Apple code, storefronts, text direction, caption font and its licence, and a tier.

| Tier | Meaning | Examples |
|---|---|---|
| T0 | The source text | `en-US` |
| T1 | The biggest game markets | `ja` `ko` `zh-Hans` `zh-Hant` `de-DE` `fr-FR` `fr-CA` `es-ES` `es-MX` `pt-BR` `it` `ru` `tr` `nl-NL` `pl` `id` `th` `vi` `en-GB` `en-AU` `en-CA` |
| T2 | The other Apple store languages | `ar-SA` `he` `hi` `uk` `cs` `hu` `ro` `el` `sv` `da` `no` `fi` `ms` `sk` `hr` `ca` `pt-PT` |

Apple's [localization table](https://developer.apple.com/help/app-store-connect/reference/app-store-localizations) gives each storefront one default language.
Most storefronts default to English (U.K.). The local language is an extra there. A customer sees the localization that matches the device language.
Else they see the storefront default when the app has it. Else they see the primary locale.
So a Thai or Turkish device sees `th` or `tr`, and a Thai storefront with an English device sees `en-GB`.
Add a regional variant only where the wording differs: `fr-CA`, `es-MX`, `pt-PT`, `zh-Hant`. English variants change spelling only.

Apple uses `no` for Norwegian in the API. Xcode uses `nb.lproj`. Keep both codes in the data file.

## 2. Know the limits

Source: [Apple, platform version information](https://developer.apple.com/help/app-store-connect/reference/app-information/platform-version-information).

| Field | Limit | Counted in |
|---|---|---|
| Name | 30 | characters |
| Subtitle | 30 | characters |
| Keywords | 100 | **UTF-8 bytes** |
| Promotional text | 170 | characters |
| Description | 4000 | characters |
| What's new | 4000 | characters |

A CJK character is 3 bytes, so a Japanese keyword field holds about 33 characters. The comma counts. A space after a comma wastes a byte.
Apple already searches the app name and the company name. Do not repeat them in keywords. Names of other apps are not allowed.
Normalize text to NFC before you count it.

## 3. Run the pipeline

A good run has five steps. Each step writes JSON, so a stopped run resumes.

```sh
scripts/localize-store <kit-dir> --tier T1,T2
```

The kit holds the source listing, a glossary (`keep` terms stay as written, `fixed` terms have a translation per locale) and a style note.
Put the game name and mechanic words in the glossary. Put tone and claims you will not make in the style note.

1. **Translate.** One call for each locale. Write natural marketing copy, not a literal translation. Repair a failed check up to twice.
2. **Polish.** A second, **different** model rewrites each locale to sound native. Keep pass 1 when pass 2 adds problems. The same model repeats its own mistakes.
3. **Keyword research.** Not a translation. Ask for the terms people in that country type. No word already in the name or subtitle, no trademark, no other app, within the byte limit.
4. **Checks.** Limits, placeholders and emoji, numbers, bullets and paragraphs, script and direction (no Latin text in a Thai listing), glossary terms, leftover English, banned claims.
5. **Back-translation.** A third model translates a sample of locales back into English. A similarity score shows a wrong or empty translation. It does not prove a good one.

English variants (`en-GB`, `en-AU`, `en-CA`) take a spelling table, not a model.

## 4. Read the tiers

| Tier | Meaning | Release |
|---|---|---|
| A | Two passes, every check passes, the back-translation agrees | ships |
| B | One pass, or not sampled, or weak agreement | ships |
| C | A check fails, the back-translation disagrees, or you marked the locale untrusted | skipped |

Write a report with one row for each locale: tier, passes, score and open problems.
Put the name and subtitle of every locale next to the source, so a native speaker can scan them in a minute.

## 5. Make the screenshots

Reuse the real captures. Add a localized caption to each. Never draw UI that the app does not show.

- Use the capture of the locale itself when the app has that translation. Else a capture of the same language. Else the English capture with a localized caption. Say which in the report.
- Set each caption in a free font that covers its script: Noto Sans for Latin, Cyrillic, Greek and Vietnamese, and Noto Sans JP, KR, SC, TC, Arabic, Hebrew, Thai and Devanagari. Record the licence (SIL OFL 1.1) and a checksum.
- Shrink the caption until it fits in two lines. Keep every word whole. Fail the run when it cannot fit. Never clip.
- Set right to left locales (Arabic, Hebrew) with a right to left paragraph direction.
- Build a contact sheet for each locale and **look at it**. A script cannot see a box where a glyph is missing, a wrong script, or an ugly wrap.
- For an app that has a String Catalog, capture each locale with the app set to it: `-AppleLanguages "(de)" -AppleLocale de_DE`.

## 6. Sync to App Store Connect

One script reads `listing.<locale>.json` and `shots/<locale>/`, creates the missing localizations, and sets text, keywords, promotional text and screenshots for each locale.
It skips tier C, reports each locale, and has a read-only dry run. A failing locale does not stop the others. Start long runs detached.
Run the dry run first. Read the plan. Then run it.

## Traps

- Keywords are counted in bytes. A checker that counts characters passes a 102-byte Japanese field.
- A storefront without its own localization falls back to the primary locale. Do not ship a regional variant for no reason.
- App Store Connect refuses What's New on a first release. Leave it out for that version.
- A live app has two app infos. The live one is locked and answers 409. Pick the editable one.
- A new app cannot be submitted while mainland China is available. Turn it off first. See the `new-ios-app` skill.
- A screenshot set with a changed order needs a full replace. Compare file names and checksums.
- A game name stays in every locale unless the glossary says otherwise. Check that the model did not translate it.
- A model sometimes adds a claim ("the best", "no. 1"). Keep a banned list and run it on every locale.
- The same model for both passes is one opinion twice.
- Back-translation hides a smooth but wrong sentence. Tier A does not mean a person read it.

## What only a native speaker can judge

- Tone and register: a store listing, not a translation.
- Humor, idiom and word play.
- Keyword demand. The store shows no volume for a new app. Check after a month with real search data.
- Cultural fit: colors, symbols, mechanic names.
- Legal limits on claims in that country.

Pay for a native review of the top three locales by revenue first.
