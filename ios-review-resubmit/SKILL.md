---
name: ios-review-resubmit
description: "Use when Apple rejects an iOS app under Guideline 2.1 Information Needed, when you must record a physical iPhone and resubmit through App Store Connect, or when you ship an Apple app and must confirm it is live. Covers the six-item notes checklist, a USB screen recording that does not break WebDriverAgent, public hosting of the video, the build swap, export compliance, region blockers, per-storefront live checks, screenshots, and traps after approval."
---

# Answer a 2.1 Information Needed rejection

A 2.1 rejection is usually not a code bug. Apple wants facts in the App Review
Notes and a screen recording from a physical device. Fix the notes, attach a new
build only if the code changed, and resubmit.

## 1. Write the notes

Put these six items in the Notes field, in this order:

1. A link to a screen recording made on a physical device.
2. The purpose and audience of the app.
3. How to use it, with a demo account if sign-in exists.
4. External services, such as maps, payments or analytics.
5. Regional differences.
6. Regulated-industry or protected-material statements. Write "None" if true.

Use short plain sentences. Name the exact build.

## 2. Record the device

`xcrun devicectl device capture screen-record` can fail with "capability not
supported by this device". If so, use a CoreMediaIO
capture of the USB screen instead: an `AVCaptureSession` on the muxed device,
after you set `kCMIOHardwarePropertyAllowScreenCaptureDevices`.

- The capture kills the USB port forward to WebDriverAgent. Drive WebDriverAgent
  over the phone's Wi-Fi address (`http://<phone-ip>:8100`) while you record.
- Do not press Home through WebDriverAgent before you open the app. The server
  can hang. Start with the app already open.
- Do not show the Home Screen. Widgets can show private calendar items.
- Tap by label, but check for clashes. A tab and a button can share a label.
  Use a coordinate tap for the second one.
- Dismiss the keyboard before you tap a tab. The keyboard hides the tab bar.
- Make the state repeatable: reset saved items before each take.
- Check a contact sheet of frames (`ffmpeg -vf fps=1/5,tile`) before you upload.
  A capture can stop early with "maximum allowable length". Record again.

Encode with `ffmpeg -vf scale=720:-2 -c:v libx264 -crf 28 -pix_fmt yuv420p
-an -movflags +faststart`. A one-minute flow is about 3 MB.

## 3. Host the video

A public link in the Notes is one option. You can also attach the file in App
Review Information or in a Resolution Center reply. For a link, use a public
object bucket and test it with `curl -I` (expect 200). Never put private
screens in the video.

## 4. Swap the build in App Store Connect

Use the browser. The API cannot do these steps.

1. Paste the notes. Save.
2. In Build, click the red minus to remove the old build. Apple says to do this
   when a newer build exists.
3. Add Build, choose the new build, Done.
4. Open Manage on the compliance warning. If the app does no encryption of its
   own, choose "None of the algorithms". Set
   `ITSAppUsesNonExemptEncryption` to `NO` in Info.plist next time.
5. Save, then Update Review. It opens the submission page. Click
   "Resubmit to App Review".

## 5. Clear blockers

"Unable to Add for Review" can list region items, such as a China mainland
Security Assessment or an AIGC declaration. If you do not serve that region,
remove it in Pricing and Availability, Manage Availability. The change is
reversible.

## 6. Watch the result

Poll `appStoreState` with the read-only API. Do not change screenshots, the build or the
notes while the state is `WAITING_FOR_REVIEW`: it can send the app back to the
queue. A background poller dies at its time limit. Use a recurring job, or check
by hand.

## 7. Confirm it is live

`PENDING_DEVELOPER_RELEASE` means Apple approved it and waits for you (manual
release). `READY_FOR_SALE` means it is released. Neither means a customer can
install it yet.

Check each storefront with the public lookup:

```sh
curl -s "https://itunes.apple.com/lookup?id=<appId>&country=ca"
```

`resultCount` of 1 means it is live there. Expect a delay of minutes to hours
after `READY_FOR_SALE`. `apps.apple.com/<cc>/app/id<appId>` can return 404 until
then. One storefront can show it while another still shows nothing. Report each
one you checked. Do not say "live everywhere".

## 8. Plan the screenshots before the first submission

You cannot change the screenshots of a released version without a new version.
Make them before you submit.

- Cut frames from the device recording (`ffmpeg -vf fps=1/2`). A recording
  already has the right pixel size, so you need no simulator.
- Pick one frame per feature. Check each against the tab it should show.
- Patch any AssistiveTouch dot out of the frame.
- Compose with Pillow: a bezel, a gradient and a short headline.
- Keep the files in a scratch folder, never in the repo.

## 9. Traps that appear after approval

- **A data change can break the build.** A bundled catalog script that accepts
  only one data licence fails as soon as the data repo adds rows from another
  source. The app then cannot build from `main`. Run the catalog build check in
  CI, and decide the licence rule before you merge new data.
- **`UNUserNotificationCenter` holds its delegate weakly.** Keep the delegate in
  a `static let`, or the foreground banner never shows.
- **A local reminder outlives the item.** Remove the pending request when the
  user removes the item.
- **Each extra target needs its own bundle ID.** App Clip, Watch, iMessage, Mac
  and TV targets do not share the main one. Plan them as separate pull requests,
  one per target, so the review stays small.
- **`browser-personal` can fail** with "Unknown option --session". The `browse`
  CLI needs a connected tab. Check `browse tabs` first. If it lists none, say so
  and use the read-only API.
