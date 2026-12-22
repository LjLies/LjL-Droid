#!/usr/bin/env python3
"""Download the signed APKs attached to the apps' GitHub Releases into repo/.

Reads apps.yml. Each APK gets its release's publication date as its file date, so that
`fdroid update --use-date-from-apk` gives every version a stable "added" date from one run to
the next. Writes sources.txt, one line per downloaded asset, which the workflow uses to tell
whether anything changed since the last deployment.

For each app's newest release, also copies the app's fastlane metadata (fastlane/metadata/android/
<locale>/: title, descriptions, changelogs, screenshots) from that release's tag into
metadata/<applicationId>/<locale>/, where `fdroid update` picks it up. When the app has its own
texts there, the Name, Summary and Description in metadata/<applicationId>.yml are dropped for the
build (see use_fastlane_texts): fdroidserver would otherwise let them override the app's texts in
every language. So they only serve as a fallback for an app whose release has no fastlane texts.
A pre-release offered next to normal releases only adds its own changelog to those texts.

F-Droid's "What's new" comes from those changelogs, but fdroidserver only reads them for versions
listed under Builds in metadata/<applicationId>.yml, so add_changelog_builds lists them there.

GitHub pre-releases are offered too, but never as the suggested version: CurrentVersionCode is set
to the highest-numbered normal release (or to 0 while an app has only pre-releases), and fdroid update puts
anything above it in the Beta channel, which phones only install with F-Droid's "unstable
updates" setting on. A pre-release is offered only while its versionCode is above the suggested
one, so it works with apps that number betas and normal releases on parallel tracks (EarthPing:
0.4.5 is 40599, 0.5.0-beta2 is 50002), whichever was published last.
"""

import io
import json
import os
import re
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


def copy_fastlane_metadata(repo, tag, apk, changelog_only=False):
    """Copy fastlane/metadata/android/ at `tag` into metadata/<applicationId>/.

    With changelog_only, copy just the changelog of the APK's own version, in every language.
    """
    app_id, version_code, _ = common.get_apk_id(str(apk))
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
        if changelog_only and relative.parts[1:] != ("changelogs", f"{version_code}.txt"):
            continue
        destination = target / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(archive.extractfile(member).read())
        copied += 1
    if copied:
        kind = "changelog" if changelog_only else "metadata"
        print(f"{repo} {tag}: {copied} fastlane {kind} files")
    if copied and not changelog_only:
        use_fastlane_texts(app_id, target)


def use_fastlane_texts(app_id, target):
    """Drop metadata/<id>.yml's own texts (in this build's copy) when fastlane provides them."""
    texts = ("title.txt", "short_description.txt", "full_description.txt")
    if not any(target.glob(f"*/{name}") for name in texts):
        return
    metadata = Path("metadata") / f"{app_id}.yml"
    if not metadata.exists():
        return
    data = yaml.safe_load(metadata.read_text()) or {}
    dropped = [key for key in ("Name", "Summary", "Description") if data.pop(key, None) is not None]
    if dropped:
        metadata.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))
        print(f"  {app_id}: using the app's own texts, not {', '.join(dropped)} from {metadata}")


def suggest(app_id, version_code):
    """Make version_code the app's suggested version, unless metadata/<id>.yml sets one."""
    metadata = Path("metadata") / f"{app_id}.yml"
    text = metadata.read_text() if metadata.exists() else ""
    if "CurrentVersionCode" in (yaml.safe_load(text) or {}):
        return
    metadata.write_text(text.rstrip("\n") + f"\n\nCurrentVersionCode: {version_code}\n")


def keep_out_of_archive(app_id, count):
    """Set ArchivePolicy in metadata/<id>.yml (this build's copy) to the number of versions offered.

    fdroidserver counts betas and normal releases together, so with one number for every app a
    beta would push a normal release into the archive.
    """
    metadata = Path("metadata") / f"{app_id}.yml"
    data = yaml.safe_load(metadata.read_text()) or {}
    data.setdefault("ArchivePolicy", count)
    metadata.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))


def add_changelog_builds(app_id, version_codes):
    """List the versions with a changelog under Builds in metadata/<id>.yml (this build's copy).

    Versions without one are left out: fdroidserver would give the newest of them the suggested
    version's changelog. It also lowers the number of versions kept out of the archive to the
    number of Builds, unless ArchivePolicy is set (see keep_out_of_archive).
    """
    metadata = Path("metadata") / f"{app_id}.yml"
    changelogs = (Path("metadata") / app_id).glob("*/changelogs/*.txt")
    with_changelog = version_codes & {int(f.stem) for f in changelogs if f.stem.isdecimal()}
    data = yaml.safe_load(metadata.read_text()) or {}
    if not with_changelog or "Builds" in data:
        return
    data["Builds"] = [{"versionCode": code} for code in sorted(with_changelog)]
    metadata.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True))


def version(release):
    """The numbers in a release's tag, to sort by: v0.10.1 is (0, 10, 1)."""
    return tuple(int(number) for number in re.findall(r"\d+", release["tag_name"]))


def wanted(asset):
    """Release APKs only: a debug build can't update a release-signed install."""
    name = asset["name"].lower()
    return name.endswith(".apk") and "debug" not in name and "unsigned" not in name


def download(repo, release, sources):
    """Download a release's APKs into repo/, dated as the release; return their paths."""
    date = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
    paths = []
    for asset in [a for a in release["assets"] if wanted(a)]:
        # Unique per release: some apps give every release's APK the same name.
        filename = f"{repo.split('/')[1]}-{release['tag_name']}-{asset['name']}".replace("/", "_")
        target = REPO_DIR / filename
        kind = " (pre-release)" if release["prerelease"] else ""
        print(f"{repo} {release['tag_name']}{kind}: {asset['name']}")
        with request(asset["url"], accept="application/octet-stream") as response:
            target.write_bytes(response.read())
        os.utime(target, (date.timestamp(), date.timestamp()))
        # The pre-release flag is in here so that ticking or unticking it on GitHub counts as a
        # change and gets deployed.
        sources.append(f"{repo} {release['tag_name']} {asset['id']} {asset['updated_at']} "
                       f"prerelease={release['prerelease']}")
        paths.append(target)
    return paths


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
        # By version, not date: a 0.6.2 published after 0.7.0 doesn't take its place.
        normal = sorted((r for r in published if not r["prerelease"]), key=version, reverse=True)
        normal = normal[:keep]
        pre = [r for r in published if r["prerelease"]]

        found = 0
        app_id = None
        suggested = 0  # versionCode of the newest normal release; 0 while there's none
        version_codes = set()  # of every APK offered
        for release in normal:
            apks = download(repo, release, sources)
            found += 1
            version_codes.update(common.get_apk_id(str(apk))[1] for apk in apks)
            if release is normal[0]:
                # Texts and screenshots come from the newest normal release
                copy_fastlane_metadata(repo, release["tag_name"], apks[0])
                app_id, suggested, _ = common.get_apk_id(str(apks[0]))

        # The newest pre-releases above the suggested versionCode. Older ones are tried in
        # turn, newest first, until `keep_prereleases` have been taken.
        taken = 0
        for release in pre:
            if taken >= int(app.get("keep_prereleases", 2)):
                break
            apks = download(repo, release, sources)
            pre_id, version_code, _ = common.get_apk_id(str(apks[0]))
            if version_code <= suggested:
                # Superseded by a normal release: not offered
                for apk in apks:
                    apk.unlink()
                del sources[-len(apks):]
                print(f"  {release['tag_name']}: superseded by a normal release, left out")
                continue
            taken += 1
            found += 1
            app_id = app_id or pre_id
            version_codes.update(common.get_apk_id(str(apk))[1] for apk in apks)
            # Everything from the newest pre-release if there's no normal release, or else just
            # its changelog
            copy_fastlane_metadata(repo, release["tag_name"], apks[0],
                                   changelog_only=bool(normal) or taken > 1)

        if app_id:
            suggest(app_id, suggested)
            keep_out_of_archive(app_id, len(version_codes))
            add_changelog_builds(app_id, version_codes)
        else:
            print(f"::notice::{repo}: no release with a signed APK yet")

    Path("sources.txt").write_text("".join(line + "\n" for line in sorted(sources)))
    print(f"{len(sources)} APKs downloaded")
    # Don't publish a repository with apps silently missing from it.
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
