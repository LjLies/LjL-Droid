# Guidelines for LjL's Android apps

Shared by all the apps published in LjL-Droid: a rule that applies to every app is written here
once, not in each app. Rules for one app only go in that app's own repository.

## Store texts (fastlane/metadata/android/)

`title.txt`, `short_description.txt`, `full_description.txt` and `changelogs/` are what F-Droid
shows, in every language present. Change all languages together. Write them for someone
deciding whether to install the app:

- Say what the app does and what it needs. Don't sell it: no "friendly", "simple", "powerful",
  no taglines, no warm closing lines ("a small thank-you to…", "for the whole family").
- Don't list what the app doesn't do or use ("no ads, no tracking, no Google services"), and
  don't explain why it isn't on Google Play. On F-Droid that goes without saying, and F-Droid
  marks apps that do track or depend on non-free services. Mention Google only when it is
  what the app is about, or something the reader must know (a service it relies on).
- Don't state what F-Droid already shows: the app's languages, its licence, that it's open
  source.
- Don't open the description by restating the summary, which F-Droid shows right above it, and
  say each thing once.
- Promise only what works reliably today. Leave out features that are flaky or planned.
- Keep what protects the reader: requirements, limitations, privacy facts (what is sent where),
  safety and legal notes, "not affiliated with…".
- Plain is fine; don't overcorrect into a bare feature list. Concrete details the reader would
  ask about (supported devices, which data sources) belong in it.
- The summary is at most 80 characters and has no full stop.

## README

The README is for people deciding whether to use the app, not a record of how it was built.
They want, in this order:

1. What the app does: a sentence or two, and the screenshots.
2. How to install it (LjL-Droid, or the APK from the releases).
3. How to use it, as far as a user needs to know: the screens, what a tap or swipe does, where
   a setting is.
4. The caveats: permissions and why, what is sent where, what access a sign-in or token grants,
   limitations, "not affiliated with…".

Leave out how it works inside: API endpoints, index and file formats, timings, retry and
refresh logic, thresholds, client IDs. That belongs in code comments. If a technical detail is
worth keeping for contributors, put it in a short section at the end, after everything users
need.

Leave out how the app is released and where the keys and secrets are kept. That is the same for
every app and is in LjL-Droid (`docs/maintaining.md`) and here. A short "Building" section is
fine.

Don't write status that goes stale ("pre-releases for now", "once it's added to LjL-Droid").
The same rules as for store texts apply: no selling, say each thing once.

## Sharing logs

For every app with a log, diagnostics or timings (an app without one needn't add it). The screens
below are to be the same in every app, as if they came from one library: the same parts, in the
same places and order, with the same words. Only what the log holds, and the choices that follow
from it, are the app's own.

![The Diagnostics screen, the question before clearing, and the Share screen](log-sharing/screens.png)

The picture is at
<https://raw.githubusercontent.com/LjLies/LjL-Droid/main/docs/log-sharing/screens.png>, and the
Compose code that draws it is beside it, in
[`LogSharing.kt`](https://raw.githubusercontent.com/LjLies/LjL-Droid/main/docs/log-sharing/LogSharing.kt).
Look at the picture before changing these screens in an app, and compare a screenshot of the app
with it afterwards: apart from the theme's colours and the parts the app doesn't need, they should
look the same. What the picture says (the connection, the location) is only an example. Compose
apps start from that code. Where this section is silent, follow the picture;
don't invent another layout.

Use Material 3 components with their default shapes, sizes and text styles, and the theme's
colours: from `androidx.compose.material3`, or the `Widget.Material3` styles of Material
Components in apps with Views. The status bar has the colour of the screen under it.

### The Diagnostics screen

- It's a screen of its own, opened from a row in Settings. It's called "Diagnostics", or by what it
  holds if that says more (InnerSpeech's "Timings").
- Small top app bar: back arrow, title and, last on the right, the **share icon** (Material's
  `share`, as an icon button, with "Share" as its content description). Never a button with text.
  It opens the Share screen, not a dialog.
- The log is the last section. Its heading row has the heading on the left and, on the right, a
  **Clear text button**: no outline, fill or icon. Entries are newest first; plain lines are in
  body small, monospace.
- Clear asks first, in a basic dialog: title "Clear the log?" (naming the log as its heading does),
  text "It can't be brought back." and what else goes with it, if anything; text buttons "Cancel"
  and "Clear".
- An empty log shows "Nothing yet", and Clear is disabled. The share icon is disabled only when
  there is nothing at all to share.
- If the screen has something else to share, separate from the log (TrasportaMi's ticket scans),
  it has a card or section of its own, with the same share icon button at the right end of its
  heading row, opening a Share screen of its own.

### The Share screen

A full screen, also when there is nothing to choose. The top app bar has the back arrow and the
title "Share" plus the name of what is shared: "Share diagnostics", "Share timings". Then:

1. **What is shared**: a paragraph (body medium, `onSurfaceVariant`) saying what the file holds and
   what it tells about the user.
2. **Private data**, if the app has any it can leave out: a list item with a switch at its end for
   each kind, off until the user turns it on. The headline is "Include …" ("Include location"),
   the supporting text says what that adds, and is the same on or off.

For most apps that is all. An app adds more only if its own log calls for it, below those two:

- If the log is about separate things that the user would know by name and may want to keep to
  themselves (a note, a ticket), it lists them under a heading, newest first, all of them: list
  items with a checkbox at their start, ticked when included.
- Anything else, such as InnerSpeech's categories and its slider for how many steps to share,
  belongs to that app. Don't copy it into others.

Switches are for kinds of data and checkboxes for single things. A tap anywhere on the row changes
them. Choices are saved as they are made, and remembered.

A bottom bar stays in place while the rest scrolls:

- Only if single things can be left out, a line (title small) with how many will be shared, in the
  app's own words: "Share 3 tickets".
- Two buttons of equal width side by side: **As file**, a filled button, then **As text**, a filled
  tonal button. Both are disabled when nothing is chosen. Data that isn't meant to be read as text
  (JSON, a zip) has only As file, at full width.
- Each opens Android's share sheet. There is no Cancel (that's the back arrow) and no Copy (As text
  is enough).

### The words

| English | Italian |
| --- | --- |
| Diagnostics | Diagnostica |
| Share | Condividi |
| Share diagnostics | Condividi la diagnostica |
| Include … | Includi … |
| As file / As text | Come file / Come testo |
| Clear | Cancella |
| Clear the log? | Cancellare il log? |
| It can't be brought back. | Non si può recuperare. |
| Nothing yet | Ancora niente |

### What is shared

- As file attaches a real file and puts no text in the share: some apps, KDE Connect among them,
  can't handle long text.
- The file is `<app>-<what>-<yyyy-MM-dd-HHmmss>.txt`, UTF-8: `earthping-diagnostics-…`. It's made
  in `shared/` in the cache, handed over by a `FileProvider` limited to that folder, and deleted at
  the first share more than a day later, since the app that gets it may read it late.
- The text is in English whatever the app's language. It starts with three lines and an empty one:
  the app's name and version (`EarthPing 0.7.0`), `Android 16`, and the phone's maker and model.
  JSON has the same in fields. Entries follow oldest first, each starting `yyyy-MM-dd HH:mm:ss`.
- Private data is what the user wrote or said, places, account names, and IDs that identify the
  person or the phone. If the log means nothing without some of it, that stays in, and the
  paragraph at the top of the Share screen says what it tells about the user.
- Passwords, tokens, PINs and keys never go in a log, not even as a choice.

## Releases

- Each app's `.github/workflows/build.yml` builds every push and publishes a GitHub Release
  `v<versionName>` with the signed APK, either when that tag is pushed or when the workflow is
  run by hand with "Publish a release" ticked.
- A versionName with a hyphen (`0.6.0-beta1`) is published as a pre-release: LjL-Droid offers it
  on F-Droid's Beta channel only, and never as the suggested version.
- Every version needs `fastlane/metadata/android/en-US/changelogs/<versionCode>.txt` (and the
  same in the app's other languages): it becomes the release notes and F-Droid's "what's new".
- LjL-Droid takes the store texts, icon and screenshots from the newest release's tag, so
  changes to them show on F-Droid only after the next release.
- Release builds are signed with LjL's key, which never enters a repository or a cloud session:
  CI gets it from the RELEASE_KEYSTORE and RELEASE_STORE_PASSWORD secrets. LjL-Droid accepts
  only APKs signed with it.
