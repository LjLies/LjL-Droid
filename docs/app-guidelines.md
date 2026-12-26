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

For every app with a log, diagnostics or timings, so that anyone can send them to LjL the same
way from any app. An app without one needn't add it. InnerSpeech's Share timings screen is the
model.

- The log is on a Diagnostics screen, opened from Settings, with a Share button there. Another
  name is fine where it says more (InnerSpeech's Timings).
- Share offers **As file** first, then **As text** (in Italian "Come file" and "Come testo").
  As file attaches a real file and puts no text in the share: some apps, KDE Connect among them,
  can't handle long text. Data that isn't meant to be read as text (JSON, a zip) is shared only
  as a file.
- The file is `<app>-<what>-<yyyy-MM-dd-HHmmss>.txt`, UTF-8: `earthping-diagnostics-…`. It's made
  in the cache and stays there for a day, since the app that gets it may read it late.
- The text starts with the app's version, the Android version and the phone's model, and is in
  English whatever the app's language.
- Private data is left out unless the user chooses to include it, on the screen they share from,
  which says what each choice adds: words the user wrote or said, places, account names, IDs that
  identify the person or the phone. Where entries are about separate things (notes, tickets,
  accounts), the user can also leave out single ones. The choices are remembered.
- If the log means nothing without its private data, keep the data in and say on that screen what
  the log tells about the user.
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
