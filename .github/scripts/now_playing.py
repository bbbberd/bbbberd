import os, re, json, sys, time, hashlib
import urllib.request, urllib.parse, urllib.error

user = os.environ["LASTFM_USER"].strip()
key = os.environ["LASTFM_API_KEY"].strip()

url = "https://ws.audioscrobbler.com/2.0/?" + urllib.parse.urlencode({
    "method": "user.getrecenttracks",
    "user": user,
    "api_key": key,
    "format": "json",
    "limit": 1,
})
req = urllib.request.Request(url, headers={
    "User-Agent": "bbbberd-profile-readme/1.0 (github.com/bbbberd/bbbberd)",
    "Accept": "application/json",
})

data = None
for attempt in range(1, 4):
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            data = json.load(r)
        break
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")[:300]
        print(f"Attempt {attempt}: HTTP {e.code} {e.reason}")
        print("Response body:", body)
    except Exception as e:
        print(f"Attempt {attempt}: {type(e).__name__}: {e}")
    time.sleep(5)

if data is None:
    print("Could not reach Last.fm, leaving README unchanged.")
    sys.exit(0)

if "error" in data:
    print("Last.fm error:", data.get("message"))
    sys.exit(0)

tracks = data.get("recenttracks", {}).get("track", [])
if isinstance(tracks, dict):
    tracks = [tracks]
if not tracks:
    print("No recent tracks found, leaving README unchanged.")
    sys.exit(0)

track = tracks[0]
artist = track["artist"]["#text"]
title = track["name"]
playing = track.get("@attr", {}).get("nowplaying") == "true"
print(f"Last.fm says: {artist} - {title} (playing={playing})")

label = "now_playing:" if playing else "last_played:"

# Braille bars, seeded from the song name: same song, same pattern.
# Idle bars stay low.
blocks = "⣀⣤⣶⣿"
digest = hashlib.sha256(f"{artist}{title}".encode("utf-8")).digest()
levels = [b % 4 if playing else b % 2 for b in digest[:24]]
bars = "".join(blocks[l] for l in levels)
status = "[ playing ]" if playing else "[ idle ]"

new_text = f"{label}\n> {artist} - {title}\n  {bars}  {status}"

with open("README.md", encoding="utf-8") as f:
    readme = f.read()

# Tolerates trailing spaces and CRLF line endings. Matches only the label
# line, the "> Artist - Title" line, and the optional bar line.
pattern = (
    r"(\$ spotifyctl status[ \t]*\r?\n)"
    r"[ \t]*(?:now_playing|last_played):[ \t]*\r?\n"
    r"[ \t]*> [^\n]*\n"
    r"(?:[ \t]*[\u2581-\u2588\u2800-\u28ff][^\n]*\n)?"
)
readme, count = re.subn(
    pattern, lambda m: m.group(1) + new_text + "\n", readme, count=1
)

if count == 0:
    print("ERROR: could not find the '$ spotifyctl status' block in README.md")
    idx = readme.find("spotifyctl")
    if idx == -1:
        print("The text 'spotifyctl' does not appear in README.md at all.")
    else:
        print("README text around it:")
        print(repr(readme[max(0, idx - 20): idx + 300]))
    sys.exit(1)

with open("README.md", "w", encoding="utf-8") as f:
    f.write(readme)
print("README updated.")
