#!/usr/bin/env python3
"""Build the live playlist and guide from channels.m3u.

channels.m3u is the list to edit by hand. Each channel may carry
  x-src / x-key   where its address came from, so a changed address is picked up
Output (in dist/): hotel-tv.m3u and epg.xml.gz (only channels in the list).
"""
import gzip
import io
import os
import re
import sys
import urllib.request
import xml.etree.ElementTree as ET

RAW = "https://raw.githubusercontent.com/"
SOURCES = {
    "iptv-org": "https://iptv-org.github.io/iptv/index.m3u",
    "vbskycn": RAW + "vbskycn/iptv/master/tv/iptv4.m3u",
}
GUIDES = [
    RAW + "AqFad2811/epg/main/epg.xml",
    RAW + "fanmingming/live/main/e.xml",
    RAW + "matthuisman/i.mjh.nz/master/PlutoTV/us.xml.gz",
    RAW + "matthuisman/i.mjh.nz/master/PlutoTV/gb.xml.gz",
    RAW + "matthuisman/i.mjh.nz/master/SamsungTVPlus/gb.xml.gz",
    RAW + "matthuisman/i.mjh.nz/master/SamsungTVPlus/us.xml.gz",
]
# Re-streamed films and recorded clips are never taken from a source.
BLOCKED = re.compile(r"metshop|kwimgs|bdstatic")


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    return gzip.decompress(data) if data[:2] == b"\x1f\x8b" else data


def attr(line, key):
    m = re.search(rf'{key}="([^"]*)"', line)
    return m.group(1) if m else ""


def parse(text):
    """Return channels as lists of lines: options, #EXTINF, address."""
    channels, block = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#EXTM3U"):
            continue
        if line.startswith("#EXT") or not line.startswith("#"):
            block.append(line)
        if not line.startswith("#"):
            channels.append(block)
            block = []
    return channels


def info(block):
    return next((x for x in block if x.startswith("#EXTINF")), "")


def source_index(name, text):
    index = {}
    for block in parse(text):
        line, url = info(block), block[-1]
        if not line or BLOCKED.search(url) or not url.startswith("http"):
            continue
        key = attr(line, "tvg-id") if name == "iptv-org" else line.rsplit(",", 1)[-1].strip()
        if key:
            index.setdefault(key, []).append(url)
    return index


def build_guide(ids):
    root = ET.Element("tv", {"generator-info-name": "AssamFish/iptv-list"})
    channels, programmes, done = [], [], set()
    for url in GUIDES:
        try:
            found, seen = set(), set()
            for _, el in ET.iterparse(io.BytesIO(fetch(url))):
                cid = el.get("id") if el.tag == "channel" else el.get("channel")
                if el.tag not in ("channel", "programme"):
                    continue
                if cid in ids and cid not in done:
                    if el.tag == "programme":
                        programmes.append(el)
                        found.add(cid)
                    elif cid not in seen:
                        channels.append(el)
                        seen.add(cid)
                else:
                    el.clear()
            done |= found
            print(f"guide ok   {len(found):4} channels  {url}")
        except Exception as e:  # one broken guide must not stop the rest
            print(f"guide FAIL {url}: {e}")
    root.extend(channels)
    root.extend(programmes)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True), len(done)


def main():
    guide_url = sys.argv[1] if len(sys.argv) > 1 else "epg.xml.gz"
    with open("channels.m3u", encoding="utf-8-sig") as f:
        channels = parse(f.read())
    if len(channels) < 10:
        sys.exit("channels.m3u looks empty; keeping the published list")

    indexes = {}
    for name, url in SOURCES.items():
        try:
            indexes[name] = source_index(name, fetch(url).decode("utf-8", "replace"))
        except Exception as e:
            print(f"source FAIL {name}: {e}")

    out, changed = [f'#EXTM3U url-tvg="{guide_url}" x-tvg-url="{guide_url}"'], 0
    for number, block in enumerate(channels, 1):
        line, url = info(block), block[-1]
        found = indexes.get(attr(line, "x-src"), {}).get(attr(line, "x-key"), [])
        if found and url not in found:
            block[-1] = found[0]
            changed += 1
        for x in block:
            if x.startswith("#EXTINF"):
                x = re.sub(r' x-(src|key)="[^"]*"', "", x)
                x = re.sub(r'tvg-chno="[^"]*"', f'tvg-chno="{number}"', x)
            out.append(x)

    os.makedirs("dist", exist_ok=True)
    with open("dist/hotel-tv.m3u", "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    guide, count = build_guide({attr(info(b), "tvg-id") for b in channels} - {""})
    with open("dist/epg.xml.gz", "wb") as f:
        f.write(gzip.compress(guide, mtime=0))
    print(f"{len(channels)} channels, {changed} addresses refreshed, {count} with a guide")


if __name__ == "__main__":
    main()
