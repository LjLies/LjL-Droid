# Maintaining LjL-Droid

Notes for whoever maintains this repository. Readers who only want to install the apps need just
the [README](../README.md).

## How it works

There is no server: GitHub Actions builds the repository and GitHub Pages serves it.

1. Each app's own build workflow publishes a **GitHub Release** with the APK signed with the
   release key.
2. Every hour, [`publish.yml`](../.github/workflows/publish.yml) downloads the newest signed APKs
   from those releases ([`scripts/fetch_releases.py`](../scripts/fetch_releases.py)), along with
   the app's fastlane metadata (descriptions, changelogs, screenshots) from its newest release
   (a beta offered next to a normal release adds only its own changelog).
   It then builds and signs the F-Droid index with `fdroid update` and deploys it to GitHub
   Pages. When nothing changed, it stops before deploying.
3. F-Droid on the phones checks the repository and offers the update.

The apps aren't rebuilt here: the repository ships exactly the APKs from the releases. Their
metadata ([`metadata/`](../metadata)) only accepts APKs signed with LjL's release key
(`AllowedAPKSigningKeys`), so a debug build or anyone else's APK can't get in.

The newest 3 normal releases of each app are offered, plus the newest 2 betas that are ahead of
them (`keep:` and `keep_prereleases:` in [`apps.yml`](../apps.yml)). Older ones stay on GitHub.
GitHub Pages sites can be at most 1 GB, so mind the size of the APKs before raising these.

The repository's description (shown on the repository page and in F-Droid) is `repo_description`
in [`config.yml`](../config.yml). Neither it nor the README names the apps: both point to the page
below, which lists them by itself.

The page at <https://ljlies.github.io/LjL-Droid/> is made from [`page/`](../page) by
[`scripts/build_page.py`](../scripts/build_page.py) at each deployment. The apps' names, summaries,
descriptions (their beginning), icons and screenshots come from their fastlane metadata, and the
Beta marks from their releases. The apps with a normal release come first, then those in beta, each
group with the latest update first. Only the choice of screenshot is made here (`screenshot:` in
`apps.yml`).

## Adding an app

1. Give the app the same signing and release steps as the others.
   [app-guidelines.md](app-guidelines.md) has the rules shared by all the apps.
2. Add its repository to [`apps.yml`](../apps.yml), with the screenshots for the landing page if
   the first one isn't the best.
3. Add `metadata/<applicationId>.yml`, copying an existing one. Its `Name`, `Summary` and
   `Description` are only a fallback: when the app's release has its own
   `fastlane/metadata/android/` texts, those are used instead, in all their languages.

The landing page then lists the app by itself.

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

### Each app's release key

Every app is signed with the same release key (`~/android-keys/release.jks`, alias `release`),
and its build workflow reads it from two secrets in **the app's own repository**. Without them the
release APK comes out unsigned and no release is published. For a new app, replace `APP` with its
repository name:

```bash
base64 -w0 ~/android-keys/release.jks | gh secret set RELEASE_KEYSTORE --repo LjLies/APP
```

```bash
gh secret set RELEASE_STORE_PASSWORD --repo LjLies/APP
```

The second command asks for the keystore's password, so it never ends up in the shell history.
Then add the key's fingerprint to `AllowedAPKSigningKeys` in the app's `metadata/<id>.yml`
(copy it from an existing one: it's the same key).

The full story (creating and backing up the key, the Gradle and workflow setup) is in
[release-signing.md](https://github.com/LjLies/android-development/blob/main/docs/release-signing.md)
in LjLies/android-development.

## When an update is refused

An app installed earlier from a **debug** build has a different signature, and Android refuses the
update. Uninstall it once (that deletes its data, so note its settings), then install it from
F-Droid.
