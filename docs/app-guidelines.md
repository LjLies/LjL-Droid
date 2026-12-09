# Guidelines for LjL's Android apps

Shared by all the apps published in LjL-Droid. Each app's `CLAUDE.md` points here, so a rule
that applies to every app is added here once, not to each app. Rules for one app only go in that
app's own `CLAUDE.md`.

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
