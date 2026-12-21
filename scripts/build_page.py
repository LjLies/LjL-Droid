#!/usr/bin/env python3
"""Build the landing page (https://ljlies.github.io/LjL-Droid/) into the folder given.

Run after `fdroid update`: names, texts, icons and screenshots all come from the index it writes
(repo/index-v2.json), hence from each app's fastlane metadata, so the page needs no upkeep when
an app changes. The page itself is page/index.html, where {{placeholders}} are filled in here.

Each app is shown with its summary and the beginning of its description (see excerpt), in a colour
taken from its icon. The screenshot is the first one unless apps.yml names another.

Images get addresses that don't change with their content (apps/<app>/icon.webp, screenshot.webp,
screenshot-dark.webp), so that other pages, such as a GitHub profile README, can use them.
"""

import colorsys
import json
import math
import re
import shutil
import sys
from html import escape
from html.parser import HTMLParser
from pathlib import Path

import qrcode
import yaml
from PIL import Image

REPO = Path("repo")
PAGE = Path("page")
EXCERPT_LENGTH = 200  # characters after which no further block is added
LIST_ITEMS = 3


class Blocks(HTMLParser):
    """Split a description into [kind, html, text] blocks, where kind is "p" or "li".

    F-Droid shows blank lines as paragraph breaks too, and descriptions use both those and tags.
    Only <b> and <i> are kept inside a block.
    """

    def __init__(self):
        super().__init__()
        self.blocks = [["p", "", ""]]

    def start(self, kind):
        self.blocks.append([kind, "", ""])

    def handle_starttag(self, tag, attrs):
        if tag in ("p", "li"):
            self.start(tag)
        elif tag in ("b", "i"):
            self.blocks[-1][1] += f"<{tag}>"
        elif tag == "br":
            self.handle_data("\n")

    def handle_endtag(self, tag):
        if tag in ("p", "li", "ul", "ol"):
            self.start("p")
        elif tag in ("b", "i"):
            self.blocks[-1][1] += f"</{tag}>"

    def handle_data(self, data):
        for number, part in enumerate(re.split(r"\n\s*\n|\n(?=\s*[*•-] )", data)):
            bullet = re.match(r"\s*[*•-] ", part)
            if number or bullet:
                self.start("li" if bullet else "p")
            part = part[bullet.end():] if bullet else part
            self.blocks[-1][1] += escape(part)
            self.blocks[-1][2] += part


def excerpt(description):
    """The first paragraphs of a description, as HTML.

    Takes whole blocks until EXCERPT_LENGTH is reached, stopping before the next section's
    heading, but never ends on a heading or on a paragraph that introduces a list.
    """
    parser = Blocks()
    parser.feed(description)
    parser.close()
    html, length, items, introduces = [], 0, 0, False
    for kind, content, text in parser.blocks:
        content, text = content.strip(), text.strip()
        if not text:
            continue
        heading = kind == "p" and re.fullmatch(r"<b>[^<]*</b>", content) and text[-1] not in ".!?"
        if kind == "li":
            if items >= LIST_ITEMS or (not items and length >= EXCERPT_LENGTH and not introduces):
                continue
            # List items may end with ";" because more follow
            html.append(("" if items else "<ul>") + f"<li>{content.rstrip(';')}</li>")
            items += 1
        else:
            if items:
                html.append("</ul>")
            if html and not introduces and (heading or length >= EXCERPT_LENGTH):
                items = 0
                break
            items = 0
            html.append(f"<p>{content}</p>")
            introduces = heading or text.endswith(":")
        length += len(text)
        if items:
            introduces = False
    return "".join(html) + ("</ul>" if items else "")


def hue(icon):
    """The icon's main hue, from 0 to 1: the most common one, counting vivid pixels more."""
    weights = [0.0] * 36
    small = icon.convert("RGBA").resize((64, 64))
    data = small.tobytes()
    for red, green, blue, alpha in zip(data[::4], data[1::4], data[2::4], data[3::4]):
        h, s, v = colorsys.rgb_to_hsv(red / 255, green / 255, blue / 255)
        if alpha > 128:
            weights[int(h * 36) % 36] += (s * v) ** 2
    return (weights.index(max(weights)) + 0.5) / 36


def colours(icon):
    """CSS variables for the app's card: background and accent, in the light and dark themes."""
    h = hue(icon)

    def tone(lightness, saturation):
        """The hue at a given luminance, so that text contrast is the same for every app."""
        low, high = 0.0, 1.0
        for _ in range(20):
            middle = (low + high) / 2
            rgb = colorsys.hls_to_rgb(h, middle, saturation)
            linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
            luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
            low, high = (middle, high) if luminance < lightness else (low, middle)
        return "#" + "".join(f"{round(c * 255):02x}" for c in rgb)

    return (f"--tint-light:{tone(.84, .55)};--accent-light:{tone(.075, .7)};"
            f"--tint-dark:{tone(.025, .4)};--accent-dark:{tone(.55, .75)}")


def localized(value):
    return value.get("en-US") or next(iter(value.values()))


def save(source, target, width):
    image = Image.open(source)
    image.load()
    if image.width > width:
        image = image.resize((width, round(image.height * width / image.width)), Image.LANCZOS)
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target, quality=88)
    return image


def read_apps(site):
    """The apps, with their images saved: those with a normal release first, and in each group the
    most recently updated first."""
    packages = json.loads((REPO / "index-v2.json").read_text())["packages"]
    by_source = {p["metadata"].get("sourceCode", "").lower(): p for p in packages.values()}
    apps = []
    for entry in yaml.safe_load(Path("apps.yml").read_text())["apps"]:
        url = f"https://github.com/{entry['repo']}"
        package = by_source.get(url.lower())
        if not package:
            print(f"::notice::{entry['repo']}: not in the index, left out of the page")
            continue
        metadata = package["metadata"]
        slug = entry["repo"].split("/")[1].lower()
        folder = site / "apps" / slug
        icon = save(REPO / localized(metadata["icon"])["name"].lstrip("/"),
                    folder / "icon.webp", 256)
        phone = metadata.get("screenshots", {}).get("phone")
        shots = {Path(s["name"]).stem: s["name"] for s in localized(phone)} if phone else {}
        chosen = {}
        for key, name in (("screenshot", "screenshot"), ("screenshot_dark", "screenshot-dark")):
            wanted = str(entry[key]) if key in entry else None
            if shots and wanted and wanted not in shots:
                print(f"::warning::{entry['repo']}: no screenshot named {wanted} ({key})")
            path = shots.get(wanted)
            if not path and key == "screenshot" and shots:
                path = shots[min(shots)]
            if path:
                save(REPO / path.lstrip("/"), folder / f"{name}.webp", 520)
                chosen[key] = f"apps/{slug}/{name}.webp"
        apps.append({
            "slug": slug,
            "url": url,
            "name": localized(metadata["name"]),
            "summary": localized(metadata.get("summary") or {"en-US": ""}),
            "excerpt": excerpt(localized(metadata.get("description") or {"en-US": ""})),
            "icon": f"apps/{slug}/icon.webp",
            "colours": colours(icon),
            "beta": all("Beta" in v.get("releaseChannels", [])
                        for v in package["versions"].values()),
            "updated": metadata["lastUpdated"],
            **chosen,
        })
    return sorted(apps, key=lambda app: (app["beta"], -app["updated"]))


def app_card(app):
    name = escape(app["name"])
    if "screenshot" in app:
        dark = (f'<source srcset="{app["screenshot_dark"]}" media="(prefers-color-scheme: dark)">'
                if "screenshot_dark" in app else "")
        shot = (f'<div class="shot"><picture>{dark}<img src="{app["screenshot"]}" '
                f'alt="{name} screenshot" loading="lazy"></picture></div>')
    else:
        shot = f'<div class="shot none"><img src="{app["icon"]}" alt="" loading="lazy"></div>'
    beta = '<span class="beta">Beta</span>' if app["beta"] else ""
    return f"""  <article class="app" id="{app['slug']}" style="{app['colours']}">
    <img class="icon" src="{app['icon']}" alt="" width="256" height="256">
    <div class="text">
      <h3><a href="{app['url']}">{name}</a>{beta}</h3>
      <p class="summary">{escape(app['summary'])}</p>
      {app['excerpt']}
      <p class="more" aria-hidden="true">More on GitHub</p>
    </div>
    {shot}
  </article>"""


def orbit(apps):
    """The apps' icons in a circle around the QR code."""
    size = min(11, 170 / max(len(apps), 1))  # percent of the circle's box
    html = []
    for number, app in enumerate(apps):
        angle = 2 * math.pi * (number + 0.5) / len(apps) - math.pi / 2
        left, top = 50 + 42 * math.cos(angle), 50 + 42 * math.sin(angle)
        html.append(f'<a class="orbit" href="#{app["slug"]}" title="{escape(app["name"])}" '
                    f'style="left:{left:.1f}%;top:{top:.1f}%;width:{size:.1f}%">'
                    f'<img src="{app["icon"]}" alt="{escape(app["name"])}"></a>')
    return "\n      ".join(html)


def qr_svg(text):
    code = qrcode.QRCode(border=0)
    code.add_data(text)
    code.make()
    matrix = code.get_matrix()
    path = "".join(f"M{x} {y}h1v1h-1z" for y, row in enumerate(matrix)
                   for x, dark in enumerate(row) if dark)
    return (f'<svg viewBox="0 0 {len(matrix)} {len(matrix)}" role="img" aria-label="QR code to '
            f'add the repository" shape-rendering="crispEdges"><path d="{path}"/></svg>')


def main():
    site = Path(sys.argv[1])
    # fdroid's own page has the "add repository" link, with the signing key's fingerprint
    link = re.search(r'https://fdroid\.link/#([^"?]*)\?fingerprint=(\w+)',
                     (REPO / "index.html").read_text())
    apps = read_apps(site)
    beta_note = ('<p class="note">Those marked Beta only have test versions for now. F-Droid '
                 'shows them after you turn on “unstable updates” in its settings.</p>'
                 if any(app["beta"] for app in apps) else "")
    values = {
        "link": escape(link[0]),
        "address": link[1],
        "fingerprint": " ".join(re.findall("..", link[2])),
        "names": escape(", ".join(app["name"] for app in apps)),
        "qr": qr_svg(link[0]),
        "orbit": orbit(apps),
        "beta_note": beta_note,
        "apps": "\n".join(app_card(app) for app in apps),
    }
    html = re.sub(r"\{\{(\w+)\}\}", lambda m: values[m[1]], (PAGE / "index.html").read_text())
    (site / "index.html").write_text(html)
    shutil.copytree(PAGE, site / "page", ignore=shutil.ignore_patterns("index.html"),
                    dirs_exist_ok=True)
    print(f"Landing page: {len(apps)} apps")


if __name__ == "__main__":
    main()
