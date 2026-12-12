"""Завантажує фото з Instagram у репозиторій: img/instagram/*.jpg + data/instagram.json

Запуск:  IG_TOKEN=... python scripts/fetch_instagram.py
Лише стандартна бібліотека Python 3.9+. Працює з Instagram API with Instagram Login
(професійний акаунт Instagram: «Автор» або «Бізнес»).
"""
import json
import os
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IMG_DIR = ROOT / "img" / "instagram"
JSON_FILE = ROOT / "data" / "instagram.json"
API = os.environ.get("IG_API_BASE", "https://graph.instagram.com")
TOKEN = os.environ.get("IG_TOKEN", "").strip()
MAX_POSTS = int(os.environ.get("IG_MAX_POSTS", "150"))

# Категорія визначається за хештегами/словами в підписі до посту.
# Перший збіг виграє, решта потрапляє в «Інше». Додавайте свої слова сюди.
RULES = [
    ("wedding", ["#весілля", "#весільн", "#wedding", "#bride", "#наречена", "весілля", "весільн"]),
    ("lovestory", ["#lovestory", "#love_story", "#лавсторі", "#coupleshoot", "love story", "lovestory"]),
    ("pregnancy", ["#вагітн", "#pregnancy", "#maternity", "#очікуваннядива", "вагітн", "в очікуванні"]),
    ("family", ["#сімейн", "#family", "#родина", "#діти", "#kids", "сімейн", "родин"]),
]


def categorize(caption):
    c = (caption or "").lower()
    for cat, words in RULES:
        if any(w in c for w in words):
            return cat
    return "other"


def get(url):
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        # Текст помилки від API, але без URL (у ньому токен).
        try:
            msg = json.loads(e.read()).get("error", {}).get("message", "")
        except Exception:
            msg = ""
        raise RuntimeError(f"HTTP {e.code} {msg}".strip()) from None


def api(path_or_url, **params):
    if path_or_url.startswith("http"):
        url = path_or_url
    else:
        params["access_token"] = TOKEN
        url = f"{API}{path_or_url}?{urllib.parse.urlencode(params)}"
    return json.loads(get(url))


def jpeg_size(buf):
    """(ширина, висота) з заголовка JPEG або None."""
    i = 2
    while i < len(buf) - 9:
        if buf[i] != 0xFF:
            i += 1
            continue
        m = buf[i + 1]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            h, w = struct.unpack(">HH", buf[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack(">H", buf[i + 2:i + 4])[0]
    return None


def main():
    if not TOKEN:
        sys.exit("Немає IG_TOKEN")

    # 1. Продовжуємо токен ще на 60 днів; новий токен віддаємо workflow через файл.
    if os.environ.get("IG_REFRESH") == "1":
        try:
            r = api("/refresh_access_token", grant_type="ig_refresh_token")
            out = os.environ.get("IG_NEW_TOKEN_FILE")
            if r.get("access_token") and out:
                Path(out).write_text(r["access_token"])
            print(f"Токен оновлено, діє ще ~{round(r.get('expires_in', 0) / 86400)} днів")
        except Exception as e:
            print("Не вдалось оновити токен:", e)

    # 2. Забираємо пости (з пагінацією).
    fields = "id,caption,media_type,media_url,permalink,timestamp,children{id,media_type,media_url}"
    page = api("/me/media", fields=fields, limit=50)
    posts = list(page.get("data", []))
    while page.get("paging", {}).get("next") and len(posts) < MAX_POSTS:
        page = api(page["paging"]["next"])
        posts += page.get("data", [])
    posts = posts[:MAX_POSTS]
    print("Постів отримано:", len(posts))

    # 3. Розгортаємо каруселі, відео пропускаємо.
    items = []
    for p in posts:
        media = p.get("children", {}).get("data", []) if p.get("media_type") == "CAROUSEL_ALBUM" else [p]
        for m in media:
            if m.get("media_type") == "IMAGE" and m.get("media_url"):
                items.append({
                    "id": m["id"], "url": m["media_url"], "cat": categorize(p.get("caption")),
                    "permalink": p.get("permalink"), "timestamp": p.get("timestamp"),
                    "caption": (p.get("caption") or "").split("\n")[0][:140],
                })

    # 4. Качаємо лише нові файли.
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    JSON_FILE.parent.mkdir(parents=True, exist_ok=True)
    try:
        known = {o["id"]: o for o in json.loads(JSON_FILE.read_text("utf-8")).get("photos", [])}
    except Exception:
        known = {}

    photos = []
    for it in items:
        f = IMG_DIR / f"{it['id']}.jpg"
        old = known.get(it["id"])
        if old and f.exists():
            w, h = old["w"], old["h"]
        else:
            try:
                buf = get(it["url"])
            except Exception as e:
                print("Пропуск", it["id"], e)
                continue
            f.write_bytes(buf)
            w, h = jpeg_size(buf) or (1080, 1350)
        photos.append({
            "id": it["id"], "cat": it["cat"], "src": f"img/instagram/{it['id']}.jpg", "w": w, "h": h,
            "permalink": it["permalink"], "caption": it["caption"], "timestamp": it["timestamp"],
        })

    # 5. Прибираємо фото видалених постів.
    keep = {f"{p['id']}.jpg" for p in photos}
    for f in IMG_DIR.iterdir():
        if f.name not in keep:
            f.unlink()

    JSON_FILE.write_text(json.dumps({
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "photos": photos,
    }, ensure_ascii=False, indent=1), "utf-8")
    counts = {}
    for p in photos:
        counts[p["cat"]] = counts.get(p["cat"], 0) + 1
    print(f"Збережено {len(photos)} фото:", counts)


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as e:
        sys.exit(f"Помилка Instagram API: {e}")
