import os
import re
import time
import urllib.request

MEMBER_ID = os.environ.get("PDA_MEMBER_ID", "").strip()
PASS_HASH = os.environ.get("PDA_PASS_HASH", "").strip()

if not MEMBER_ID or not PASS_HASH:
    print("Пропуск 4PDA: не заданы секреты PDA_MEMBER_ID или PDA_PASS_HASH")
    exit(0)

# Точные ID тем на форуме 4PDA для ваших приложений из релиза v.1.0
APPS = {
    "FreeZona.apk":         {"topic": 1126839, "match": "FreeZona"},    # FreeZona
    "Lift.apk":             {"topic": 1121294, "match": "Lift"},        # Lift (онлайн-кинотеатр)
    "Peers.TV.apk":         {"topic": 484768,  "match": "Peers"},       # Peers.TV
    "Seena.apk":            {"topic": 1121191, "match": "Seena"},       # Seena (Android TV)
    "Send+Files+To+TV.apk": {"topic": 1017788, "match": "Send"},        # Send Files To TV
    "Vimu.apk":             {"topic": 777309,  "match": "Vimu"},        # ViMu Media Player for TV
    "zalipay.apk":          {"topic": 1131531, "match": "universal"},   # Залипай (universal APK)
}

os.makedirs("apks", exist_ok=True)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Cookie": f"member_id={MEMBER_ID}; pass_hash={PASS_HASH};",
    "Referer": "https://4pda.to/forum/index.php",
}

def fetch_url(url):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()

for target_name, cfg in APPS.items():
    topic_url = f"https://4pda.to/forum/index.php?showtopic={cfg['topic']}"
    print(f"Проверяю {target_name} ({topic_url})...")
    try:
        html = fetch_url(topic_url).decode("windows-1251", errors="ignore")
        # Берём только первый пост темы (шапку), чтобы не зацепить случайные файлы из комментариев
        first_post = html.split("<!-- end post -->")[0] if "<!-- end post -->" in html else html[:60000]

        links = re.findall(r'href=["\'](https?://4pda\.to/forum/dl/post/\d+/[^"\']+\.apk)["\']', first_post, re.IGNORECASE)
        if not links:
            print(f"  [!] Прямые ссылки на .apk не найдены в шапке (возможно, ссылки ведут на посты с модами)")
            continue

        matched = [l for l in links if cfg["match"].lower() in l.lower()]
        # В шапке 4PDA самая свежая версия обычно расположена первой в списке
        dl_url = matched[0] if matched else links[0]

        print(f"  Скачиваю: {dl_url}")
        apk_data = fetch_url(dl_url)

        if len(apk_data) > 500_000 and apk_data[:2] == b"PK":
            out_path = os.path.join("apks", target_name)
            with open(out_path, "wb") as f:
                f.write(apk_data)
            print(f"  [OK] Сохранено: {out_path} ({len(apk_data) // 1024} КБ)")
        else:
            print(f"  [!] Получен некорректный файл ({len(apk_data)} байт) — проверьте актуальность куки 4PDA")

        time.sleep(2)  # Пауза между запросами, чтобы форум не ограничил доступ
    except Exception as e:
        print(f"  [Ошибка] {target_name}: {e}")
