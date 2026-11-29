"""Publish a carousel post to Instagram via the official Instagram API (Instagram Login).

Usage:
  IG_ACCESS_TOKEN=... python3 ig_publish.py --caption-file caption.txt URL1 URL2 ...
Image URLs must be public JPEGs (e.g. raw.githubusercontent.com links).
Only run after 윤 approved this exact post ("올려줘").
"""
import argparse, os, sys, time, json, urllib.request, urllib.parse

API = os.environ.get("IG_API_BASE", "https://graph.instagram.com/v21.0")
FB_API = "https://graph.facebook.com/v21.0"
IG_USER_ID = os.environ.get("IG_USER_ID", "17841471585627583")  # @yoon_baek.space
TOKEN = os.environ.get("IG_ACCESS_TOKEN")
OWNER = "me"

def call(path, params, method="POST", soft=False):
    params = dict(params, access_token=TOKEN)
    data = urllib.parse.urlencode(params).encode()
    url = f"{API}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data.decode())
    else:
        req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if soft:
            return None
        sys.exit(f"API error {e.code}: {e.read().decode()[:500]}")

def wait_ready(cid, tries=30):
    for _ in range(tries):
        s = call(cid, {"fields": "status_code"}, "GET").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            sys.exit(f"container {cid} status {s}")
        time.sleep(5)
    sys.exit(f"container {cid} not ready")

def detect():
    """Instagram-Login tokens use graph.instagram.com/me; Facebook-type tokens use graph.facebook.com/{ig-user-id}."""
    global API, OWNER
    me = call("me", {"fields": "user_id,username"}, "GET", soft=True)
    if me and me.get("username"):
        print("account:", me["username"], "(graph.instagram.com)"); return
    API, OWNER = FB_API, IG_USER_ID
    me = call(IG_USER_ID, {"fields": "username"}, "GET")
    print("account:", me.get("username"), "(graph.facebook.com)")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--caption-file", required=False)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--check", action="store_true", help="only verify the token, never posts")
    ap.add_argument("urls", nargs="*")
    a = ap.parse_args()
    if a.check:
        if not TOKEN: sys.exit("IG_ACCESS_TOKEN not set")
        detect(); return
    if not a.caption_file: sys.exit("--caption-file is required to publish")
    caption = open(a.caption_file, encoding="utf-8").read().strip()
    if not 2 <= len(a.urls) <= 10:
        sys.exit("carousel needs 2-10 images")
    if a.dry_run:
        print(json.dumps({"caption": caption, "urls": a.urls}, ensure_ascii=False, indent=2)); return
    if not TOKEN:
        sys.exit("IG_ACCESS_TOKEN not set")
    detect()
    children = []
    for u in a.urls:
        c = call(f"{OWNER}/media", {"image_url": u, "is_carousel_item": "true"})["id"]
        wait_ready(c); children.append(c)
    parent = call(f"{OWNER}/media", {"media_type": "CAROUSEL", "children": ",".join(children), "caption": caption})["id"]
    wait_ready(parent)
    pub = call(f"{OWNER}/media_publish", {"creation_id": parent})
    print("published media id:", pub.get("id"))

if __name__ == "__main__":
    main()
