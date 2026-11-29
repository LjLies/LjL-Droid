#!/usr/bin/env python3
"""Download the signed APKs attached to the apps' GitHub Releases into repo/.

Reads apps.yml. Each APK gets its release's publication date as its file date, so that
`fdroid update --use-date-from-apk` gives every version a stable "added" date from one run to
the next. Writes sources.txt, one line per downloaded asset, which the workflow uses to tell
whether anything changed since the last deployment.

For each app's newest release, also copies the app's fastlane metadata (fastlane/metadata/android/
<locale>/: title, descriptions, changelogs, screenshots) from that release's tag into
metadata/<applicationId>/<locale>/, where `fdroid update` picks it up. Texts found there take
precedence over the ones in metadata/<applicationId>.yml.

GitHub pre-releases are offered too, but only while they're newer than the app's newest normal
release, and never as the suggested version: CurrentVersionCode is set to the newest normal
release, and fdroid update puts anything above it in the Beta channel, which phones only install
with F-Droid's "unstable updates" setting on.

Needs GH_TOKEN (any token that can read the repositories' releases).
"""

import io
import json
import os
import sys
import tarfile
import urllib.request
from datetime import datetime
from pathlib import Path

import yaml
from fdroidserver import common

API = "https://api.github.com"
REPO_DIR = Path("repo")


def request(url, accept="application/vnd.github+json"):
    headers = {"Accept": accept, "X-GitHub-Api-Version": "2022-11-28"}
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120)


def releases(repo):
    with request(f"{API}/repos/{repo}/releases?per_page=100") as response:
        return json.load(response)


def copy_fastlane_metadata(repo, tag, apk):
    """Copy fastlane/metadata/android/ at `tag` into metadata/<applicationId>/."""
    app_id = common.get_apk_id(str(apk))[0]
    target = Path("metadata") / app_id
    prefix = "fastlane/metadata/android/"
    copied = 0
    with request(f"{API}/repos/{repo}/tarball/{tag}") as response:
        archive = tarfile.open(fileobj=io.BytesIO(response.read()), mode="r:gz")
    for member in archive.getmembers():
        # Paths in the archive start with a "<owner>-<repo>-<commit>/" folder
        path = member.name.split("/", 1)[-1]
        if not member.isfile() or not path.startswith(prefix):
            continue
        relative = Path(path[len(prefix):])
        if relative.is_absolute() or ".." in relative.parts:
            continue
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(archive.extractfile(member).read())
        copied += 1
    if copied:
        print(f"{repo} {tag}: {copied} fastlane metadata files")


def suggest(app_id, version_code):
    """Make version_code the app's suggested version, unless metadata/<id>.yml sets one."""
    metadata = Path("metadata") / f"{app_id}.yml"
    text = metadata.read_text() if metadata.exists() else ""
    if "CurrentVersionCode" in (yaml.safe_load(text) or {}):
        return
    metadata.write_text(text.rstrip("\n") + f"\n\nCurrentVersionCode: {version_code}\n")


def wanted(asset):
    """Release APKs only: a debug build can't update a release-signed install."""
    name = asset["name"].lower()
    return name.endswith(".apk") and "debug" not in name and "unsigned" not in name


def main():
    apps = yaml.safe_load(Path("apps.yml").read_text())["apps"]
    REPO_DIR.mkdir(exist_ok=True)
    sources = []
    problems = 0

    for app in apps:
        repo = app["repo"]
        keep = int(app.get("keep", 3))
        try:
            published = [r for r in releases(repo) if not r["draft"]]
        except Exception as error:  # noqa: BLE001 - report and go on with the other apps
            print(f"::warning::{repo}: can't list releases ({error}). A private repository "
                  "needs the APPS_TOKEN secret.")
            problems += 1
            continue
        published = [r for r in published if any(wanted(a) for a in r["assets"])]
        published.sort(key=lambda r: r["published_at"], reverse=True)

        # The newest `keep` normal releases, plus any pre-release newer than all of them
        normal = [r for r in published if not r["prerelease"]]
        newest_normal = normal[0]["published_at"] if normal else ""
        chosen = normal[:keep] + [r for r in published
                                  if r["prerelease"] and r["published_at"] > newest_normal]

        found = len(chosen)
        for release in chosen:
            date = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
            for asset in [a for a in release["assets"] if wanted(a)]:
                # Unique per release: some apps give every release's APK the same name.
                filename = f"{repo.split('/')[1]}-{release['tag_name']}-{asset['name']}"
                filename = filename.replace("/", "_")
                target = REPO_DIR / filename
                kind = " (pre-release)" if release["prerelease"] else ""
                print(f"{repo} {release['tag_name']}{kind}: {asset['name']}")
                with request(asset["url"], accept="application/octet-stream") as response:
                    target.write_bytes(response.read())
                os.utime(target, (date.timestamp(), date.timestamp()))
                # The pre-release flag is in here so that ticking or unticking it on GitHub
                # counts as a change and gets deployed.
                sources.append(f"{repo} {release['tag_name']} {asset['id']} "
                               f"{asset['updated_at']} prerelease={release['prerelease']}")
            # Texts and screenshots come from the newest normal release (or the newest
            # pre-release, while there's no normal one), which is also the suggested version.
            if release is (normal[0] if normal else chosen[0]):
                copy_fastlane_metadata(repo, release["tag_name"], target)
                app_id, version_code, _ = common.get_apk_id(str(target))
                if normal:
                    suggest(app_id, version_code)
        if not found:
            print(f"::notice::{repo}: no release with a signed APK yet")

    Path("sources.txt").write_text("".join(line + "\n" for line in sorted(sources)))
    print(f"{len(sources)} APKs downloaded")
    # Don't publish a repository with apps silently missing from it.
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
