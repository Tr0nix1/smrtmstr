import os
import re
import time
import urllib.request
import urllib.error

MEMBER_ID = os.environ.get("PDA_MEMBER_ID", "").strip()
PASS_HASH = os.environ.get("PDA_PASS_HASH", "").strip()

if not MEMBER_ID or not PASS_HASH:
    print("ОШИБКА: Не заданы секреты PDA_MEMBER_ID или PDA_PASS_HASH")
    exit(0)

APPS = {
    "FreeZona.apk":         {"topic": 1126839, "match": "FreeZona"},
    "Lift.apk":             {"topic": 1121294, "match": "Lift"},
    "Peers.TV.apk":         {"topic": 484768,  "match": "Peers"},
    "Seena.apk":            {"topic": 1121191, "match": "Seena"},
    "Send+Files+To+TV.apk": {"topic": 1017788, "match": "Send"},
    "Vimu.apk":             {"topic": 777309,  "match": "Vimu"},
    "zalipay.apk":          {"topic": 1131531, "match": "universal"},
}

os.makedirs("apks", exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "ru-RU,ru;q=0.9,en-US;q=0.8,en;q=0.7",
    "Cookie": f"member_id={MEMBER_ID}; pass_hash={PASS_HASH};",
    "Referer": "https://4pda.to",
}

def fetch_url(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read(), resp.geturl()

for target_name, cfg in APPS.items():
    topic_url = f"https://4pda.to{cfg['topic']}"
    print(f"\n--- Проверяю {target_name} ({topic_url}) ---")
    try:
        raw_html, final_url = fetch_url(topic_url)
        html = raw_html.decode("windows-1251", errors="ignore")

        title_match = re.search(r"<title>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        page_title = title_match.group(1).strip() if title_match else "Без заголовка"
        print(f"  Заголовок страницы: {page_title} (размер HTML: {len(html)} байт)")

        # Берём первый пост (шапку) с запасом до 150 КБ
        first_post = html.split("<!-- end post -->")[0] if "<!-- end post -->" in html else html[:150000]

        # Ищем пары (ссылка на dl/post, текст внутри тега <a>)
        raw_links = re.findall(
            r'<a[^>]+href=["\'](https?://4pda\.to/forum/dl/post/\d+/[^"\']+)["\'][^>]*>(.*?)</a>',
            first_post,
            re.IGNORECASE | re.DOTALL
        )

        # Оставляем только те, где в URL или в тексте ссылки есть .apk
        apk_links = []
        for href, text in raw_links:
            clean_text = re.sub(r"<[^>]+>", "", text).strip()
            if ".apk" in href.lower() or ".apk" in clean_text.lower():
                apk_links.append((href, clean_text))

        if not apk_links:
            print(f"  [!] Ссылки на .apk в шапке не найдены (всего dl/post ссылок: {len(raw_links)})")
            continue

        matched = [
            (h, t) for h, t in apk_links
            if cfg["match"].lower() in h.lower() or cfg["match"].lower() in t.lower()
        ]
        dl_url, link_text = matched[0] if matched else apk_links[0]

        print(f"  Найдена ссылка: {link_text} -> {dl_url}")
        apk_data, _ = fetch_url(dl_url)

        if len(apk_data) > 500_000 and apk_data[:2] == b"PK":
            out_path = os.path.join("apks", target_name)
            with open(out_path, "wb") as f:
                f.write(apk_data)
            print(f"  [OK] Скачано: {out_path} ({len(apk_data) // 1024} КБ)")
        else:
            snippet = apk_data[:300].decode("windows-1251", errors="ignore").replace("\n", " ")
            print(f"  [!] Ошибка файла ({len(apk_data)} байт). Начало ответа: {snippet}")

        time.sleep(2)
    except urllib.error.HTTPError as e:
        print(f"  [HTTP Ошибка {e.code}] {target_name}: {e.reason}")
    except Exception as e:
        print(f"  [Ошибка] {target_name}: {e}")
