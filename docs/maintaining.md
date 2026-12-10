# Maintaining LjL-Droid

Notes for whoever maintains this repository. Readers who only want to install the apps need just
the [README](../README.md).

## How it works

There is no server: GitHub Actions builds the repository and GitHub Pages serves it.

1. Each app's own build workflow publishes a **GitHub Release** with the APK signed with the
   release key.
2. Every hour, [`publish.yml`](../.github/workflows/publish.yml) downloads the newest signed APKs
   from those releases ([`scripts/fetch_releases.py`](../scripts/fetch_releases.py)), along with
   the app's fastlane metadata (descriptions, changelogs, screenshots) from its newest release.
   It then builds and signs the F-Droid index with `fdroid update` and deploys it to GitHub
   Pages. When nothing changed, it stops before deploying.
3. F-Droid on the phones checks the repository and offers the update.

The apps aren't rebuilt here: the repository ships exactly the APKs from the releases. Their
metadata ([`metadata/`](../metadata)) only accepts APKs signed with LjL's release key
(`AllowedAPKSigningKeys`), so a debug build or anyone else's APK can't get in.

The newest 3 releases of each app are offered (`keep:` in [`apps.yml`](../apps.yml)). Older ones
go to the archive repository.

The repository's description (shown on the repository page and in F-Droid) is `repo_description`
in [`config.yml`](../config.yml), kept by hand: update it when an app is added or leaves beta.

## Adding an app

1. Give the app the same signing and release steps as the others.
   [app-guidelines.md](app-guidelines.md) has the rules shared by all the apps.
2. Add its repository to [`apps.yml`](../apps.yml).
3. Add `metadata/<applicationId>.yml`, copying an existing one. Its `Name`, `Summary` and
   `Description` are only a fallback: when the app's release has its own
   `fastlane/metadata/android/` texts, those are used instead, in all their languages.
4. Add it to the table in the README and to `repo_description` in `config.yml`.

## Secrets

Set in this repository (**Settings → Secrets and variables → Actions**), never committed:

- `FDROID_KEYSTORE`: the repository signing key (`fdroid-repo.p12`, alias `repo`), base64:

  ```bash
  base64 -w0 ~/android-keys/fdroid-repo.p12 | gh secret set FDROID_KEYSTORE --repo LjLies/LjL-Droid
  ```

- `FDROID_KEYSTORE_PASS`: its password (`gh secret set` asks for it):

  ```bash
  gh secret set FDROID_KEYSTORE_PASS --repo LjLies/LjL-Droid
  ```

- `APPS_TOKEN`, only needed if an app in `apps.yml` is a private repository: a fine-grained
  personal access token (resource owner LjLies, only the app repositories, **Contents:
  Read-only**), set with `gh secret set APPS_TOKEN --repo LjLies/LjL-Droid`.

The repository key is what the phones trust, separate from the apps' release key. Keep it backed
up with the release key: if it's lost, a new key means everyone has to remove the repository from
F-Droid and add it again (the apps stay installed and keep updating).

## When an update is refused

An app installed earlier from a **debug** build has a different signature, and Android refuses the
update. Uninstall it once (that deletes its data, so note its settings), then install it from
F-Droid.
