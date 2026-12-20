import time, re, random, os, json, requests
from datetime import datetime, timezone
from bs4 import BeautifulSoup

TOKEN = os.environ.get("TELEGRAM_TOKEN")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")
GROQ_KEY = os.environ.get("GROQ_API_KEY")
OPENROUTER_KEY = os.environ.get("OPENROUTER_API_KEY")
HAFIZA = "gorulenler_startup.txt"
REDDEDILENLER = "reddedilen_startuplar.txt"
KUTU = chr(96) * 3

GROQ_BEKLEME = 3
OPENROUTER_BEKLEME = 5

GROQ_MODELLER = ["openai/gpt-oss-120b"]
OPENROUTER_MODELLER = ["openrouter/free"]

# Genel keşif sorguları
GENEL_SORGULAR = [
    "new SaaS tool",
    "new AI startup",
    "new micro SaaS",
    "new indie hacker project",
    "new B2B software",
]

# Sürpriz / niş sorgular (rastgele seçilecek)
NIS_SORGULAR = [
    "AI for pets",
    "tool for musicians",
    "developer tools",
    "API for",
    "privacy-first analytics",
    "no-code tool",
    "AI agents",
    "travel planning AI",
    "app for teachers",
    "software for restaurants",
]

def gorulenleri_yukle():
    if os.path.exists(HAFIZA):
        return set(open(HAFIZA, encoding="utf-8").read().splitlines())
    return set()

def gorulenleri_kaydet(g):
    open(HAFIZA, "w", encoding="utf-8").write("\n".join(sorted(g)))

def reddedilenleri_kaydet(satir):
    with open(REDDEDILENLER, "a", encoding="utf-8") as f:
        f.write(satir + "\n")

def yapay_zekaya_sor(prompt):
    if GROQ_KEY and "BURAYA" not in GROQ_KEY:
        for model in GROQ_MODELLER:
            try:
                r = requests.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [{"role": "user", "content": prompt}],
                        "temperature": 0.6,
                        "max_tokens": 350
                    },
                    timeout=30
                )
                if r.status_code == 200:
                    cevap = (r.json()["choices"][0]["message"].get("content") or "").strip()
                    if cevap:
                        return cevap
                elif r.status_code == 429:
                    print(f"⏳ Groq ({model}) Rate Limit. {GROQ_BEKLEME} sn bekleniyor...")
                    time.sleep(GROQ_BEKLEME)
                else:
                    print(f"Groq ({model}) yanıt vermedi (Kod: {r.status_code}) - {r.text[:120]}")
            except Exception as e:
                print(f"Groq ({model}) bağlantı hatası:", e)

    if OPENROUTER_KEY and "BURAYA" not in OPENROUTER_KEY:
        print("DEBUG: OpenRouter deneniyor...")
        for model in OPENROUTER_MODELLER:
            for deneme in range(2):
                print(f"DEBUG: OpenRouter model {model} deneniyor... (Deneme {deneme+1}/2)")
                try:
                    r = requests.post(
                        "https://openrouter.ai/api/v1/chat/completions",
                        headers={"Authorization": f"Bearer {OPENROUTER_KEY}", "Content-Type": "application/json"},
                        json={
                            "model": model,
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": 0.6,
                            "max_tokens": 350
                        },
                        timeout=45
                    )
                    if r.status_code == 200:
                        cevap = (r.json()["choices"][0]["message"].get("content") or "").strip()
                        if cevap:
                            return cevap
                    elif r.status_code == 429:
                        print(f"⏳ OpenRouter ({model}) Rate Limit. {OPENROUTER_BEKLEME} sn bekleniyor...")
                        time.sleep(OPENROUTER_BEKLEME)
                        continue
                    else:
                        print(f"DEBUG: OpenRouter {model} yanıt kodu: {r.status_code} - {r.text[:120]}")
                        break
                except Exception as e:
                    print(f"OpenRouter ({model}) hatası:", e)
                    break
    else:
        print("DEBUG: OPENROUTER_KEY boş veya geçersiz, OpenRouter atlanıyor.")
    return ""

def telegram_at(mesaj, link=""):
    if not TOKEN or "BURAYA" in TOKEN:
        print("Telegram TOKEN eksik!")
        return False
    base = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    veri = {
        "chat_id": CHAT_ID,
        "text": mesaj,
        "parse_mode": "Markdown",
        "disable_web_page_preview": True
    }
    if link and link.startswith("http"):
        veri["reply_markup"] = json.dumps({
            "inline_keyboard": [[{"text": "🔗 Siteye Git", "url": link}]]
        })
    for deneme in range(3):
        try:
            r = requests.post(base, data=veri, timeout=15)
            if r.status_code == 200:
                return True
            else:
                print(f"Telegram hata kodu: {r.status_code} - {r.text[:200]}")
        except Exception as e:
            print(f"Telegram deneme {deneme+1} hatası:", e)
            time.sleep(2)
    return False

def site_dilini_bul(url):
    try:
        r = requests.get(url, timeout=10, headers={"User-Agent": "Mozilla/5.0"})
        if r.status_code == 200:
            soup = BeautifulSoup(r.content, "lxml")
            html_tag = soup.find("html")
            if html_tag and html_tag.get("lang"):
                return html_tag["lang"][:2].upper()
            text = soup.get_text()[:500].lower()
            if any(w in text for w in ["the ", "and ", "with "]):
                return "EN"
            if any(w in text for w in ["der ", "und ", "mit "]):
                return "DE"
            if any(w in text for w in ["le ", "et ", "avec "]):
                return "FR"
    except Exception:
        pass
    return "?"

def domain_yasini_bul(domain):
    try:
        r = requests.get(f"https://rdap.org/domain/{domain}", timeout=10)
        if r.status_code == 200:
            data = r.json()
            for event in data.get("events", []):
                if event.get("eventAction") == "registration":
                    reg_date = datetime.fromisoformat(event["eventDate"].replace("Z", "+00:00"))
                    yas = (datetime.now(timezone.utc) - reg_date).days
                    return f"{yas} gün"
    except Exception:
        pass
    return "?"

def novum_tara(sorgu, discovered_within="7d"):
    try:
        from novum_search import Novum
        client = Novum()
        results = client.search(sorgu, discovered_within=discovered_within)
        return results
    except Exception as e:
        print(f"Novum Search hatası ({sorgu}):", e)
        return []

def tara():
    print("🚀 Startup Radarı başlıyor...")
    gorulenler = gorulenleri_yukle()
    yeni_eklendi = False
    gonderilen_sayisi = 0

    # Sorguları birleştir: genel + rastgele 2 niş
    sorgular = list(GENEL_SORGULAR)
    if NIS_SORGULAR:
        sorgular += random.sample(NIS_SORGULAR, min(2, len(NIS_SORGULAR)))

    for sorgu in sorgular:
        print(f"🔎 Sorgu: {sorgu}")
        results = novum_tara(sorgu, discovered_within="7d")
        print(f"✅ {len(results)} sonuç bulundu.")

        for r in results:
            domain = r.domain
            if domain in gorulenler:
                continue
            gorulenler.add(domain)
            yeni_eklendi = True

            ozet = getattr(r, "summary", "") or ""
            tarih = getattr(r, "discovered_at", None)
            tarih_str = tarih.strftime("%d %b %Y") if tarih else "?"
            link = f"https://{domain}"

            print(f"🔍 İnceleniyor: {domain} - {ozet[:60]}...")
            time.sleep(1)

            onay = yapay_zekaya_sor(
                f"Is this website a newly launched startup's own product page (not a directory, agency, or personal blog)? "
                f"Reply YES if it is a genuine startup/SaaS/AI product. "
                f"Reply NO if it is a directory, marketplace, agency, or unrelated. "
                f"Reply ONLY 'YES' or 'NO'.\nDomain: {domain}\nSummary: {ozet}"
            ).upper()

            if "YES" in onay:
                dil = site_dilini_bul(link)
                yas = domain_yasini_bul(domain)
                kategori = yapay_zekaya_sor(
                    f"Classify this startup in one short category (e.g., SaaS, AI tool, Developer tool, Marketplace, Fintech, Healthtech, Travel, Other). "
                    f"Reply ONLY the category.\nDomain: {domain}\nSummary: {ozet}"
                ).strip()

                print(f"🎯 STARTUP BULUNDU: {domain}")
                if telegram_at(
                    f"🚀 *YENİ STARTUP* | `{domain}`\n\n"
                    f"📅 *Keşif:* {tarih_str}\n"
                    f"🏷️ *Kategori:* {kategori}\n"
                    f"🌐 *Dil:* {dil}\n"
                    f"⏳ *Domain Yaşı:* {yas}\n\n"
                    f"📝 *Özet:* {ozet}\n\n"
                    f"🔗 {link}",
                    link=link
                ):
                    gonderilen_sayisi += 1
                    print(f"✅ Telegram'a gönderildi. Toplam: {gonderilen_sayisi}")
                else:
                    print("⚠️ Telegram gönderimi BAŞARISIZ oldu!")
                time.sleep(2)
            elif onay.strip() == "":
                print(f"⚠️ YZ Cevap Vermedi (tekrar denenecek): {domain}")
                gorulenler.discard(domain)
            else:
                print(f"❌ YZ Reddetti: {domain} | Cevap: {onay}")
                reddedilenleri_kaydet(f"[{onay}] {domain} | {link} | Summary: {ozet}")

        time.sleep(2)

    if yeni_eklendi:
        gorulenleri_kaydet(gorulenler)

    print(f"🏁 Tarama bitti. Gönderilen startup sayısı: {gonderilen_sayisi}")

if __name__ == "__main__":
    tara()
