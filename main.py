import urllib.request
import urllib.parse
import urllib.error
import xml.etree.ElementTree as ET
import json
import os
import base64
import re
import html
import time
import io
import unicodedata
import asyncio
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageStat
import edge_tts
import imageio_ffmpeg

SCHEME = "https"
SEP = "://"
BASE_PREFIX = SCHEME + SEP

WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK", "").strip()
HISTORY_FILE = "sent_news.txt"

GITHUB_REPO = "kamil1946/strona-bot-pilkarski"
GITHUB_FILE_PATH = "news.json"
SITE_URL = BASE_PREFIX + "pitchzone.pl"
LOGO_PATH = "logo-bramkarz.png"
BG_MUSIC_PATH = "bg_music.mp3"
GH_TOKEN = os.environ.get("GH_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
ELEVENLABS_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or "TX3LPaxmHKxFdv7VOQHJ"

VOICE_NAME = "pl-PL-MarekNeural"
VOICE_RATE = "+24%"
VOICE_PITCH = "+2Hz"

RSS_SOURCES = [
    ("Weszło", BASE_PREFIX + "weszlo.com/feed/", "EKS", 2),
    ("Football Italia", BASE_PREFIX + "football-italia.net/feed/", "SA", 3),
    ("Bulinews", BASE_PREFIX + "bulinews.com/rss.xml", "BL", 3),
    ("Football España", BASE_PREFIX + "www.football-espana.net/feed", "LL", 3),
    ("BBC Sport", BASE_PREFIX + "feeds.bbci.co.uk/sport/football/rss.xml", "PL", 2),
    ("Sky Sports", BASE_PREFIX + "www.skysports.com/rss/11095", "PL", 2),
]

OFFICIAL_CLUB_X_HANDLES = {
    "arsenal": "Arsenal",
    "liverpool": "LFC",
    "manchester city": "ManCity",
    "man city": "ManCity",
    "manchester united": "ManUtd",
    "man utd": "ManUtd",
    "chelsea": "ChelseaFC",
    "tottenham": "SpursOfficial",
    "newcastle": "NUFC",
    "aston villa": "AVFCOfficial",
    "west ham": "WestHam",
    "crystal palace": "CPFC",
    "palace": "CPFC",
    "coventry": "Coventry_City",
    "real madrid": "realmadrid",
    "real madryt": "realmadrid",
    "barcelona": "FCBarcelona",
    "barca": "FCBarcelona",
    "lewandowski": "FCBarcelona",
    "szczęsny": "FCBarcelona",
    "szczesny": "FCBarcelona",
    "atletico": "Atleti",
    "atlético": "Atleti",
    "juventus": "juventusfc",
    "inter": "Inter",
    "interu": "Inter",
    "interem": "Inter",
    "chivu": "Inter",
    "zieliński": "Inter",
    "zielinski": "Inter",
    "barella": "Inter",
    "ac milan": "acmilan",
    "milan": "acmilan",
    "napoli": "sscnapoli",
    "roma": "OfficialASRoma",
    "atalanta": "Atalanta_BC",
    "como": "Como_1907",
    "fabregas": "Como_1907",
    "fàbregas": "Como_1907",
    "bayern": "FCBayern",
    "borussia dortmund": "BVB",
    "dortmund": "BVB",
    "leverkusen": "bayer04fussball",
    "bayer": "bayer04fussball",
    "psg": "PSG_inside",
    "legia": "LegiaWarszawa",
    "lech poznań": "LechPoznan",
    "lecha poznań": "LechPoznan",
    "raków": "Rakow1921",
    "rakow": "Rakow1921",
    "jagiellonia": "Jagiellonia1920",
    "pogoń": "PogonSzczecin",
    "pogon": "PogonSzczecin",
    "widzew": "RTS_Widzew_Lodz",
    "widzewie": "RTS_Widzew_Lodz",
    "cracovia": "MKSCracoviaSSA",
    "cracovią": "MKSCracoviaSSA",
    "cracovii": "MKSCracoviaSSA",
    "vukovic": "MKSCracoviaSSA",
    "vuković": "MKSCracoviaSSA",
    "lechia": "LechiaGdanskSA",
    "lechii": "LechiaGdanskSA",
    "lechią": "LechiaGdanskSA",
    "reprezentacja polski": "LaczyNasPilka",
    "ekstraklasa": "_Ekstraklasa_",
    "liga mistrzów": "ChampionsLeague",
    "champions league": "ChampionsLeague",
    "premier league": "premierleague",
    "la liga": "LaLiga",
    "serie a": "SerieA",
    "bundesliga": "Bundesliga_EN",
}

NITTER_RSS_MIRRORS = [
    "https://nitter.poast.org",
    "https://nitter.privacydev.net",
    "https://xcancel.com",
]

POLISH_PLAYERS_ABROAD = [
    "lewandowsk", "szczęsn", "szczesn", "zielińsk", "zielinsk", "zalewsk",
    "kiwior", "matty cash", "bednarek", "bułka", "bulka", "skorupsk",
    "grabara", "drągowsk", "dragowsk", "majeck", "piątek", "piatek",
    "świdersk", "swidersk", "buksa", "milik", "moder", "szzymańsk",
    "szymansk", "urbańsk", "urbansk", "kamińsk", "kaminsk", "frankowsk",
    "slisz", "bogusz", "walukiewicz", "dawidowicz", "bereszyńsk", "bereszynsk",
    "puchacz", "kozłowsk", "kozlowsk", "karbownik", "głuszek", "oiędzk",
    "oyedele", "marczuk", "skarżyńsk", "szymkowiak"
]

CATEGORY_META = {
    "PL_ABROAD": ("Polacy za granicą", "bg-red-700", (185, 28, 28)),
    "EKS": ("Ekstraklasa", "bg-rose-600", (225, 29, 72)),
    "BL": ("Bundesliga", "bg-amber-600", (217, 119, 6)),
    "LL": ("La Liga", "bg-red-600", (220, 38, 38)),
    "SA": ("Serie A", "bg-sky-600", (2, 132, 199)),
    "PL": ("Premier League", "bg-purple-600", (147, 51, 234)),
    "CL": ("Liga Mistrzów", "bg-indigo-600", (79, 70, 229)),
    "EL": ("Liga Europy", "bg-blue-600", (37, 99, 235)),
    "ECL": ("Liga Konferencji", "bg-teal-600", (13, 148, 136)),
    "OTHER": ("Inne Ligi", "bg-emerald-600", (5, 150, 105)),
}

DEDUP_STOPWORDS = {
    "oficjalnie", "pilne", "sensacja", "hit", "wielki", "nowy", "nowa", "nowe",
    "trener", "pilkarz", "zawodnik", "klub", "klubu", "meczu", "mecz", "ligi",
    "liga", "sezon", "sezonu", "transfer", "kontuzja", "uraz", "wygrana",
    "porazka", "remis", "przeciwko", "przed", "po", "oraz", "jest", "bedzie",
    "moze", "chce", "mowi", "zdradza", "potwierdza", "decyzja", "sprawa",
    "the", "and", "for", "with", "from", "after", "before", "against", "into",
    "over", "under", "news", "update", "report", "breaking", "official",
    "confirmed", "boss", "manager", "coach", "striker", "defender", "midfielder",
    "player", "star", "club", "team", "game", "match", "season", "league"
}

def sanitize_url(raw_url):
    u = (raw_url or "").strip()
    if "[" in u and "](" in u:
        m = re.search(r'\((https?://[^)]+)\)', u)
        if m:
            return m.group(1).strip()
    return u.replace("[", "").replace("]", "")

def get_github_contents_api_url():
    clean_repo = sanitize_url(GITHUB_REPO)
    clean_repo = re.sub(r'^https?://(api\.)?github\.com/(repos/)?', '', clean_repo).strip("/")
    clean_path = GITHUB_FILE_PATH.strip("/")
    return f"https://api.github.com/repos/{clean_repo}/contents/{clean_path}"

def strip_article_noise(text):
    if not text:
        return ""
    s = html.unescape(text)
    # Wycinamy datowniki agencyjne typu "MILAN, ITALY - NOVEMBER 28:" lub "MEDIOLAN, WŁOCHY - 28 LISTOPADA:"
    s = re.sub(
        r'\b[A-ZĄĆĘŁŃÓŚŹŻ]{3,}(?:,\s*[A-ZĄĆĘŁŃÓŚŹŻ]{3,})?\s*[-–—]\s*(?:\d{1,2}\s+[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]+|[A-ZĄĆĘŁŃÓŚŹŻa-ząćęłńóśźż]+\s+\d{1,2})\s*:[^.!?\n]*[.!?]?',
        ' ', s, flags=re.IGNORECASE
    )
    s = re.sub(r'\b\d{1,2}\s+(?:stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia)\s+\d{4},?\s*\d{1,2}:\d{2}\b', '', s, flags=re.IGNORECASE)
    s = re.sub(r'[•·|]\s*\d+\s*min(?:\s+czytania)?', '', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+\s*min\s+czytania\b', '', s, flags=re.IGNORECASE)
    s = re.sub(r'(?:Watch\s*next|Obejrzyj\s*następne|Related\s*topics|Powiązane\s*tematy|FREE\s*TO\s*WATCH|Highlights|Image\s*(?:source|caption|credit)|Photo\s*(?:credit|by)|Getty\s*Images|Press\s*Association|PA\s*Media|EPA|Reuters|AFP|AP\s*Photo|Źródło\s*zdjęcia|Podpis\s*pod\s*zdjęciem|Fot\.|Zdjęcie:|Źródło:|Czytaj\s*też:|Zobacz\s*także:)\s*:?[^.!?\n]*[.!?]?', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'(?:^|\n)\s*\d+\s*(?:\n|$)', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def normalize_title_tokens(title):
    s = (title or "").lower().replace("ł", "l")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    raw_words = re.findall(r'\b[a-z0-9]{3,}\b', s)
    tokens = set()
    for w in raw_words:
        if w in DEDUP_STOPWORDS:
            continue
        stem = w[:6] if len(w) > 6 else w
        tokens.add(stem)
    return tokens

def extract_proper_nouns_lower(text):
    words = re.findall(r'\b[A-ZÁÉÍÓÚÜÑĆŁŚŹŻ][a-záéíóúüñćłśźż]{3,}\b', text or "")
    ignore = {"The", "Oficjalnie", "Pilne", "Premier", "League", "Serie", "Liga", "Champions", "Europa", "Real", "United", "City"}
    res = set()
    for w in words:
        if w not in ignore:
            norm = unicodedata.normalize("NFD", w.lower().replace("ł", "l"))
            norm = "".join(c for c in norm if unicodedata.category(c) != "Mn")
            res.add(norm[:6] if len(norm) > 6 else norm)
    return res

def is_duplicate_topic(candidate_title, existing_titles, orig_title=""):
    cand_tokens = normalize_title_tokens(f"{candidate_title} {orig_title}")
    cand_nouns = extract_proper_nouns_lower(f"{candidate_title} {orig_title}")
    if len(cand_tokens) < 2:
        return False

    for old_title in existing_titles:
        old_tokens = normalize_title_tokens(old_title)
        if len(old_tokens) < 2:
            continue

        common = cand_tokens & old_tokens
        union = cand_tokens | old_tokens
        jaccard = len(common) / max(1, len(union))

        old_nouns = extract_proper_nouns_lower(old_title)
        common_nouns = cand_nouns & old_nouns

        if jaccard >= 0.42 or len(common) >= 4 or (len(common_nouns) >= 2 and len(common) >= 3):
            return True
    return False

def fetch_existing_titles_from_github():
    if not GH_TOKEN:
        return []
    api_url = get_github_contents_api_url()
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "PitchZone-Bot"
    }
    try:
        req = urllib.request.Request(api_url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as res:
            file_data = json.loads(res.read().decode('utf-8'))
            existing_news = json.loads(base64.b64decode(file_data["content"]).decode('utf-8'))
            return [art.get("title", "") for art in existing_news[:45] if art.get("title")]
    except Exception as e:
        print(f"Nie udało się pobrać tytułów do deduplikacji: {e}")
        return []

def create_article_slug(title):
    s = (title or "").lower().replace("ł", "l")
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:60]

def load_sent_news():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            return set(line.strip() for line in f if line.strip())
    return set()

def save_sent_news(sent_links):
    links_list = list(sent_links)[-1500:]
    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        for link in links_list:
            f.write(f"{link}\n")

def looks_english(text):
    if not text:
        return False
    t = " " + re.sub(r'[^\w\sąćęłńóśźżĄĆĘŁŃÓŚŹŻ]', ' ', text.lower()) + " "
    en_markers = [
        " the ", " with ", " from ", " after ", " before ", " against ",
        " manager ", " coach ", " striker ", " midfielder ", " defender ",
        " injury ", " transfer ", " confirms ", " reveals ", " says ",
        " win ", " defeat ", " draw ", " match ", " season ", " squad ",
        " could ", " would ", " should ", " will ", " have ", " has ",
        " in ", " on ", " at ", " for ", " to ", " by ", " of ", " as ",
        " crisis ", " game ", " games ", " lose ", " loses ", " lost ",
        " first ", " league ", " goals ", " goal ", " boss ", " star ",
        " update ", " latest ", " news ", " beat ", " beats ", " ahead "
    ]
    pl_markers = [
        " w ", " z ", " na ", " do ", " po ", " dla ", " przez ", " oraz ",
        " się ", " nie ", " jest ", " są ", " był ", " była ", " będzie ",
        " mecz ", " meczu ", " bramki ", " trener ", " piłkarz ", " klub ",
        " ligi ", " sezon ", " zwycięstwo ", " porażka ", " remis "
    ]
    en_hits = sum(1 for m in en_markers if m in t)
    pl_hits = sum(1 for m in pl_markers if m in t)
    has_pl_chars = bool(re.search(r'[ąćęłńóśźż]', t))

    if has_pl_chars or pl_hits >= 2:
        return False
    return en_hits >= 1

def translate_chunk_to_pl(text):
    if not text or not text.strip():
        return ""
    clean_q = text.strip()[:480]

    try:
        params = urllib.parse.urlencode({
            "q": clean_q,
            "langpair": "en|pl",
            "de": "kontakt@pitchzone.pl"
        })
        url = f"{BASE_PREFIX}api.mymemory.translated.net/get?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "PitchZoneBot/1.0"})
        with urllib.request.urlopen(req, timeout=12) as res:
            data = json.loads(res.read().decode("utf-8"))
            translated = data.get("responseData", {}).get("translatedText", "").strip()
            if translated and "MYMEMORY WARNING" not in translated.upper() and not looks_english(translated):
                return html.unescape(translated)
    except Exception as e:
        print(f"Błąd MyMemory: {e}")

    try:
        params = urllib.parse.urlencode({
            "client": "gtx",
            "sl": "auto",
            "tl": "pl",
            "dt": "t",
            "q": clean_q
        })
        url = f"{BASE_PREFIX}translate.googleapis.com/translate_a/single?{params}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode("utf-8"))
            translated = "".join(part[0] for part in data[0] if part and part[0])
            return translated.strip() or text
    except Exception as e:
        print(f"Błąd tłumaczenia fragmentu: {e}")
        return text

def fallback_translate_to_pl(text):
    if not text or not text.strip():
        return ""
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    chunks = []
    current = ""
    for s in sentences:
        if len(current) + len(s) + 1 <= 450:
            current = (current + " " + s).strip()
        else:
            if current:
                chunks.append(current)
            current = s[:450]
    if current:
        chunks.append(current)

    translated_parts = []
    for ch in chunks:
        translated_parts.append(translate_chunk_to_pl(ch))
        time.sleep(0.4)
    return " ".join(translated_parts).strip()

def extract_english_entities(orig_title):
    if not orig_title:
        return []
    stop_words = {
        "The", "A", "An", "In", "On", "At", "To", "For", "With", "From", "By", "Of", "And", "Or",
        "After", "Before", "Against", "Over", "Under", "Into", "Why", "How", "What", "When", "Where",
        "Who", "Is", "Are", "Was", "Were", "Be", "Been", "Has", "Have", "Had", "Will", "Would",
        "Could", "Should", "May", "Might", "Must", "Can", "Report", "Official", "Confirmed", "Breaking",
        "Update", "News", "Transfer", "Deal", "Boss", "Coach", "Manager", "Star", "Striker", "Defender",
        "Midfielder", "Goalkeeper", "Keeper", "Captain", "Premier", "League", "Serie", "Liga", "Champions",
        "Europa", "Conference", "Cup", "World", "Euro", "Watch", "Video", "Live", "Exclusive",
        "Man", "Utd", "United", "City", "Real", "Madrid", "Club", "Hotspur", "Villa", "Ham", "Palace"
    }
    phrases = re.findall(r'\b[A-ZÁÉÍÓÚÜÑĆŁŚŹŻ][a-záéíóúüñćłśźż]+(?:\s+[A-ZÁÉÍÓÚÜÑĆŁŚŹŻ][a-záéíóúüñćłśźż]+){0,2}\b', orig_title)
    results = []
    for p in phrases:
        words = p.split()
        filtered = [w for w in words if w not in stop_words and len(w) > 2]
        if filtered:
            candidate = " ".join(filtered)
            if candidate not in results:
                results.append(candidate)
    results.sort(key=lambda x: (-len(x.split()), -len(x)))
    return results[:6]

def is_football_article(title, full_text=""):
    t = (title + " " + full_text[:400]).lower()
    spam_keywords = [
        "t.me/", "telegram", "join our channel", "lootmudra", "free earning",
        "promo code", "airdrop", "crypto", "casino", "kasyno", "giveaway",
        "whatsapp", "subscribe to", "click here", "match of the day",
        "football daily podcast", "bbc radio 5 live"
    ]
    if any(spam in t for spam in spam_keywords):
        return False

    non_football_keywords = [
        "tenis", "tennis", "iga świątek", "hubert hurkacz", "wta", "atp", "roland garros", "wimbledon",
        "formuła 1", "formula 1", "f1", "verstappen", "hamilton", "leclerc", "grand prix",
        "żużel", "speedway", "zmarzlik", "pge ekstraliga",
        "siatkówka", "volleyball", "plusliga", "fornal", "leon", "grbić",
        "koszykówka", "nba", "lebron", "sochan",
        "mma", "ufc", "ksw", "fame mma", "boks", "boxing", "usyk", "fury",
        "skoki narciarskie", "stoch", "kubacki", "żyła", "małysz",
        "hokej", "nhl", "golf", "kolarstwo", "tour de france"
    ]
    return not any(bad in t for bad in non_football_keywords)

def has_polish_player_abroad(title, full_text=""):
    t_title = (title or "").lower()
    t_body = (title + " " + full_text[:650]).lower()
    if any(p in t_title for p in POLISH_PLAYERS_ABROAD):
        return True
    if "ekstraklas" not in t_body and "puchar polski" not in t_body:
        if any(p in t_body for p in POLISH_PLAYERS_ABROAD):
            return True
    return False

def detect_category(title, full_text="", default_cat=None):
    t_title = (title or "").lower()
    t = (title + " " + full_text[:700]).lower()

    if default_cat != "EKS" and has_polish_player_abroad(title, full_text):
        return "PL_ABROAD", CATEGORY_META["PL_ABROAD"][0], CATEGORY_META["PL_ABROAD"][1]

    if re.search(r'\b(liga mistrzów|champions league|ucl)\b', t_title) or re.search(r'\b(liga mistrzów|champions league|ucl)\b', t):
        return "CL", CATEGORY_META["CL"][0], CATEGORY_META["CL"][1]
    if re.search(r'\b(liga europy|europa league|uel)\b', t_title) or re.search(r'\b(liga europy|europa league|uel)\b', t):
        return "EL", CATEGORY_META["EL"][0], CATEGORY_META["EL"][1]
    if re.search(r'\b(liga konferencji|conference league|uecl)\b', t_title) or re.search(r'\b(liga konferencji|conference league|uecl)\b', t):
        return "ECL", CATEGORY_META["ECL"][0], CATEGORY_META["ECL"][1]

    eks_keywords = [
        "ekstraklasa", "pko bp ekstraklasa", "puchar polski",
        "legia", "legii", "legią", "lech poznań", "lecha poznań",
        "raków", "rakowa", "jagielloni", "pogoń", "pogoni",
        "górnik zabrze", "śląsk wrocław", "cracovi", "widzew",
        "motor lublin", "piast gliwice", "korona kielce", "radomiak", "stal mielec",
        "puszcza niepołomice", "zagłębie lubin", "gks katowice", "lechia", "lechii", "lechią", "wisła kraków"
    ]
    pl_keywords = [
        "premier league", "arsenal", "arteta", "liverpool", "man utd", "manchester united",
        "man city", "manchester city", "chelsea", "tottenham", "newcastle", "aston villa",
        "everton", "west ham", "crystal palace", "brighton", "fulham", "bournemouth",
        "wolves", "wolverhampton", "brentford", "nottingham", "ipswich", "leicester",
        "southampton"
    ]
    ll_keywords = [
        "la liga", "laliga", "real madrid", "real madryt", "barcelona", "barca",
        "atletico", "atlético", "mbappe", "mbappé", "vinicius", "yamal",
        "sevilla", "espanyol", "bilbao", "athletic club", "sociedad",
        "villarreal", "valencia", "betis", "celta", "girona", "osasuna", "mallorca",
        "getafe", "rayo vallecano", "alaves", "alavés", "bernabeu"
    ]
    sa_keywords = [
        "serie a", "juventus", "inter mediolan", "ac milan", "napoli", "as roma",
        "lazio", "atalanta", "fiorentina", "bologna", "torino", "monza", "udinese",
        "genoa", "cagliari", "verona", "parma", "como", "empoli", "lecce", "venezia"
    ]
    bl_keywords = [
        "bundesliga", "bayern", "monachium", "munich", "borussia", "dortmund",
        "leverkusen", "bayer", "leipzig", "lipsk", "eintracht", "stuttgart",
        "wolfsburg", "werder", "brema", "union berlin", "freiburg", "hoffenheim",
        "mainz", "augsburg", "st. pauli", "bochum", "heidenheim"
    ]

    for scope in (t_title, t):
        if any(k in scope for k in eks_keywords):
            return "EKS", CATEGORY_META["EKS"][0], CATEGORY_META["EKS"][1]
        if any(k in scope for k in pl_keywords):
            return "PL", CATEGORY_META["PL"][0], CATEGORY_META["PL"][1]
        if any(k in scope for k in ll_keywords):
            return "LL", CATEGORY_META["LL"][0], CATEGORY_META["LL"][1]
        if any(k in scope for k in sa_keywords):
            return "SA", CATEGORY_META["SA"][0], CATEGORY_META["SA"][1]
        if any(k in scope for k in bl_keywords):
            return "BL", CATEGORY_META["BL"][0], CATEGORY_META["BL"][1]

    if default_cat and default_cat in CATEGORY_META:
        if default_cat == "EKS" and "ekstraklas" not in t and "liga" not in t:
            return "OTHER", CATEGORY_META["OTHER"][0], CATEGORY_META["OTHER"][1]
        return default_cat, CATEGORY_META[default_cat][0], CATEGORY_META[default_cat][1]

    return "OTHER", CATEGORY_META["OTHER"][0], CATEGORY_META["OTHER"][1]

def clean_html(raw_html):
    if not raw_html:
        return ""
    text = re.sub(r'<[^<]+?>', '', raw_html)
    text = html.unescape(text)
    text = re.sub(r'Shareclose panel.*?Copy link[A-Z]?', '', text, flags=re.IGNORECASE)
    return strip_article_noise(text)

# ================= 100% BEZPIECZNE ZDJĘCIA Z 3 CZYSTYCH ŹRÓDEŁ (ZAWSZE KILKA RÓŻNYCH UJĘĆ!) =================
def _extract_rss_item_images(rss_item):
    urls = []
    if rss_item is None:
        return urls
    for elem in rss_item.iter():
        tag_low = elem.tag.lower()
        if tag_low.endswith("content") or tag_low.endswith("thumbnail") or tag_low.endswith("enclosure"):
            u = elem.attrib.get("url", "").strip()
            mtype = elem.attrib.get("type", "").lower()
            if u and (not mtype or mtype.startswith("image/")):
                clean_u = sanitize_url(html.unescape(u))
                if clean_u.startswith("http") and clean_u not in urls:
                    urls.append(clean_u)
        elif tag_low.endswith("description") or tag_low.endswith("encoded"):
            if elem.text:
                for m in re.findall(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', elem.text, flags=re.IGNORECASE):
                    clean_u = sanitize_url(html.unescape(m))
                    if clean_u not in urls:
                        urls.append(clean_u)
    return urls

def _match_official_club_x_handle(combined_text):
    lower = (combined_text or "").lower()
    for key, x_handle in OFFICIAL_CLUB_X_HANDLES.items():
        if re.search(r'\b' + re.escape(key) + r'\b', lower):
            return x_handle
    return None

def _fetch_fresh_photos_from_official_x(x_handle, max_photos=6):
    if not x_handle:
        return []
    found = []
    bad_tokens = ("emoji", "profile_images", "banner", "1x1", "pixel", ".svg", ".gif", "card_img")

    syndication_url = f"https://syndication.twitter.com/srv/timeline-profile/screen-name/{x_handle}"
    try:
        req = urllib.request.Request(syndication_url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        })
        with urllib.request.urlopen(req, timeout=10) as res:
            page_data = res.read().decode("utf-8", errors="ignore")
            media_urls = re.findall(r'https://pbs\.twimg\.com/media/[A-Za-z0-9_-]+(?:\?[^"\'\\]+|\.(?:jpg|png|webp))', page_data)
            for mu in media_urls:
                clean_m = html.unescape(mu).replace("\\/", "/")
                base_id = clean_m.split("?")[0]
                clean_m = f"{base_id}?format=jpg&name=large"
                if not any(b in clean_m.lower() for b in bad_tokens) and clean_m not in found:
                    found.append(clean_m)
                if len(found) >= max_photos:
                    return found
    except Exception:
        pass

    for mirror in NITTER_RSS_MIRRORS:
        rss_u = f"{mirror}/{x_handle}/rss"
        try:
            req = urllib.request.Request(rss_u, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as res:
                rss_txt = res.read().decode("utf-8", errors="ignore")
                imgs = re.findall(r'<img[^>]+src=["\'](https?://[^"\']+)["\']', rss_txt, flags=re.IGNORECASE)
                for im in imgs:
                    clean_im = html.unescape(im)
                    if not any(b in clean_im.lower() for b in bad_tokens) and clean_im not in found:
                        found.append(clean_im)
                    if len(found) >= max_photos:
                        return found
        except Exception:
            continue

    return found

def _fetch_wikimedia_football_photos(person_or_club, max_photos=5):
    if not person_or_club or len(person_or_club.strip()) < 3:
        return []
    found = []
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f'filetype:bitmap "{person_or_club.strip()}" football OR soccer OR stadium',
        "gsrnamespace": "6",
        "gsrlimit": "10",
        "prop": "imageinfo",
        "iiprop": "url|size"
    })
    url = f"https://commons.wikimedia.org/w/api.php?{params}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "PitchZoneBot/1.0 (kontakt@pitchzone.pl)"})
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            for _, pdata in pages.items():
                iinfo = (pdata.get("imageinfo") or [{}])[0]
                u = iinfo.get("url", "")
                w = iinfo.get("width", 0)
                h = iinfo.get("height", 0)
                low = u.lower()
                if u and w >= 550 and h >= 350 and (low.endswith(".jpg") or low.endswith(".jpeg")):
                    if "logo" not in low and "kit" not in low and "flag" not in low:
                        found.append(u)
                if len(found) >= max_photos:
                    break
    except Exception as e:
        print(f"Błąd Wikimedia ({person_or_club}): {e}")
    return found

def collect_topic_specific_fresh_photos(orig_title, pl_title, people_list, topic_name, article_images=None, source_name=""):
    pool = []

    for u in (article_images or []):
        clean_u = sanitize_url(u)
        low = clean_u.lower()
        if clean_u.startswith("http") and not any(bad in low for bad in ("logo", "avatar", "icon", "1x1", "pixel", ".svg", ".gif")):
            if not any(existing[0] == clean_u for existing in pool):
                pool.append((clean_u, f"Redakcja {source_name}" if source_name else "Materiał prasowy"))

    combined = f"{orig_title} {pl_title} {' '.join(people_list or [])} {topic_name}"
    x_handle = _match_official_club_x_handle(combined)
    if x_handle:
        x_photos = _fetch_fresh_photos_from_official_x(x_handle, max_photos=6)
        for u in x_photos:
            if not any(existing[0] == u for existing in pool):
                pool.append((u, f"X / @{x_handle}"))
        if x_photos:
            print(f"[FOTO-OFICJALNE-X] Pobrano {len(x_photos)} aktualnych zdjęć z @{x_handle}")

    search_subjects = []
    for p in (people_list or []):
        clean_p = (p or "").strip()
        if len(clean_p) > 3 and clean_p not in search_subjects:
            search_subjects.append(clean_p)
    if topic_name and len(topic_name.strip()) > 3 and topic_name.strip() not in search_subjects:
        search_subjects.append(topic_name.strip())
    for ent in extract_english_entities(orig_title):
        if ent not in search_subjects:
            search_subjects.append(ent)

    # Zawsze przeszukujemy do 3 różnych tematów (piłkarz + trener + klub/stadion), żeby zebrać min. 5-6 RÓŻNYCH zdjęć!
    for subj in search_subjects[:3]:
        if len(pool) >= 8:
            break
        wiki_imgs = _fetch_wikimedia_football_photos(subj, max_photos=4)
        for u in wiki_imgs:
            if not any(existing[0] == u for existing in pool):
                pool.append((u, f"{subj} (Wikimedia Commons)"))
        if wiki_imgs:
            print(f"[FOTO-WIKIMEDIA] Znaleziono {len(wiki_imgs)} zweryfikowanych zdjęć dla: {subj}")

    return pool[:10]

# ================= DOPAMINOWY GENERATOR WIDEO (ZMIANA ZDJĘĆ POD ZDANIA LEKTORA + FLASH/ZOOM/WHIP) =================
def load_font_safe(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def load_white_logo(target_height=42):
    logo_img = None
    try:
        if os.path.exists(LOGO_PATH):
            logo_img = Image.open(LOGO_PATH).convert("RGBA")
        else:
            req = urllib.request.Request(f"{SITE_URL}/{LOGO_PATH}", headers={"User-Agent": "PitchZoneBot/1.0"})
            with urllib.request.urlopen(req, timeout=8) as res:
                logo_img = Image.open(io.BytesIO(res.read())).convert("RGBA")
    except Exception:
        return None

    if logo_img:
        aspect = logo_img.width / max(1, logo_img.height)
        new_w = max(1, int(target_height * aspect))
        logo_img = logo_img.resize((new_w, target_height), Image.Resampling.LANCZOS)
        r, g, b, a = logo_img.split()
        white_layer = Image.new("RGBA", logo_img.size, (255, 255, 255, 255))
        white_layer.putalpha(a)
        return white_layer
    return None

def _is_real_photo_not_logo(rgba_img):
    rgb = rgba_img.convert("RGB").resize((120, 120))
    pixels = list(rgb.getdata())
    white_or_flat = sum(1 for r, g, b in pixels if r > 238 and g > 238 and b > 238)
    if (white_or_flat / len(pixels)) > 0.35:
        return False
    stat = ImageStat.Stat(rgb)
    if sum(stat.stddev) < 75:
        return False
    return True

def _clean_tv_thumbnail_right_side(rgba_img):
    w, h = rgba_img.size
    if w < 600:
        return rgba_img
    right_strip = rgba_img.convert("RGB").crop((int(w * 0.72), 0, w, h)).resize((40, 40))
    pixels = list(right_strip.getdata())
    blue_panel = sum(1 for r, g, b in pixels if b > 140 and r < 40 and g < 110)
    if (blue_panel / len(pixels)) > 0.45:
        return rgba_img.crop((0, 0, int(w * 0.62), h))
    return rgba_img

def download_image_rgba(url):
    clean_u = sanitize_url(url)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    }
    req = urllib.request.Request(clean_u, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as res:
        img = Image.open(io.BytesIO(res.read())).convert("RGBA")
        if img.width < 480 or img.height < 300:
            raise ValueError(f"Zbyt mała rozdzielczość ({img.width}x{img.height})")
        if not _is_real_photo_not_logo(img):
            raise ValueError("Odrzucono grafikę/logo (zbyt dużo białego tła)")
        return _clean_tv_thumbnail_right_side(img)

def fit_summary_cleanly(summary_text, max_chars=155):
    clean = strip_article_noise(summary_text)
    if not clean:
        return ""
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', clean) if len(s.strip()) > 15]
    if sentences:
        out = sentences[0]
        if len(sentences) > 1 and len(out) + len(sentences[1]) + 1 <= max_chars:
            out = f"{out} {sentences[1]}"
        if len(out) <= max_chars:
            return out
    trimmed = clean[:max_chars].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return trimmed + "..." if trimmed else ""

def _enhance_sports_photo(img):
    rgb = img.convert("RGB")
    rgb = ImageEnhance.Contrast(rgb).enhance(1.20)
    rgb = ImageEnhance.Color(rgb).enhance(1.24)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.28)
    return rgb.convert("RGBA")

def _render_clean_photo_layer(raw_img, W=1080, H=1920, crop_mode="center"):
    bg = _enhance_sports_photo(raw_img)
    if crop_mode == "closeup":
        cw = int(bg.width * 0.76)
        ch = int(bg.height * 0.76)
        left_c = (bg.width - cw) // 2
        top_c = max(0, int((bg.height - ch) * 0.14))
        bg = bg.crop((left_c, top_c, left_c + cw, top_c + ch))
    elif crop_mode == "left":
        cw = int(bg.width * 0.80)
        bg = bg.crop((0, 0, cw, bg.height))
    elif crop_mode == "right":
        cw = int(bg.width * 0.80)
        bg = bg.crop((bg.width - cw, 0, bg.width, bg.height))

    bg_ratio = bg.width / max(1, bg.height)

    if bg_ratio > 1.25:
        fill_h = H
        fill_w = int(fill_h * bg_ratio)
        blurred = bg.resize((fill_w, fill_h), Image.Resampling.LANCZOS)
        lb = max(0, (fill_w - W) // 2)
        blurred = blurred.crop((lb, 0, lb + W, H)).filter(ImageFilter.GaussianBlur(radius=24))
        blurred = Image.alpha_composite(blurred, Image.new("RGBA", (W, H), (6, 8, 16, 135)))

        fg_w = int(W * 1.14)
        fg_h = int(fg_w / bg_ratio)
        fg = bg.resize((fg_w, fg_h), Image.Resampling.LANCZOS)
        fg = fg.crop(((fg_w - W) // 2, 0, (fg_w - W) // 2 + W, fg_h))

        paste_y = max(150, (H - fg_h) // 2 - 140)
        blurred.paste(fg, (0, paste_y))

        mask = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        dm = ImageDraw.Draw(mask)
        for dy in range(70):
            a = int(225 * (1 - dy / 70))
            dm.line([(0, paste_y + dy), (W, paste_y + dy)], fill=(6, 8, 16, a))
        bottom_y = paste_y + fg_h
        for dy in range(90):
            a = int(235 * (dy / 90))
            if bottom_y - 90 + dy < H:
                dm.line([(0, bottom_y - 90 + dy), (W, bottom_y - 90 + dy)], fill=(6, 8, 16, a))
        canvas = Image.alpha_composite(blurred, mask)
    else:
        target_ratio = W / H
        if bg_ratio > target_ratio:
            nh = H
            nw = int(nh * bg_ratio)
        else:
            nw = W
            nh = int(nw / bg_ratio)
        resized = bg.resize((nw, nh), Image.Resampling.LANCZOS)
        left = max(0, (nw - W) // 2)
        top = 0
        canvas = resized.crop((left, top, left + W, min(nh, top + H)))

    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dg = ImageDraw.Draw(grad)
    for y in range(210):
        dg.line([(0, y), (W, y)], fill=(5, 6, 12, int(205 * (1 - y / 210))))
    for y in range(1140, H):
        r = min(1.0, (y - 1140) / 540)
        dg.line([(0, y), (W, y)], fill=(5, 6, 12, int(245 * (r ** 1.3))))
    return Image.alpha_composite(canvas, grad)

def _render_transparent_caption_card(
    caption_words, highlight_color, badge_text, cat_code,
    ticker_text, credit_label, progress_ratio, W=1080, H=1920
):
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    badge_rgb = CATEGORY_META.get(cat_code, CATEGORY_META["PL"])[2]

    prog_w = int(W * min(1.0, max(0.05, progress_ratio)))
    draw.rectangle([(0, 0), (prog_w, 16)], fill=(*badge_rgb, 255))

    text_x = 54
    logo = load_white_logo(target_height=40)
    if logo:
        overlay.paste(logo, (54, 52), logo)
        text_x = 54 + logo.width + 12

    f_brand = load_font_safe(34, bold=True)
    draw.text((text_x, 54), "PITCH", font=f_brand, fill=(255, 255, 255, 255))
    pw = draw.textbbox((0, 0), "PITCH", font=f_brand)[2]
    draw.text((text_x + pw + 7, 54), "ZONE", font=f_brand, fill=(*badge_rgb, 255))

    pill_txt = f"PILNE • {(badge_text or 'NEWS').upper()}"
    f_pill = load_font_safe(22, bold=True)
    p_box = draw.textbbox((0, 0), pill_txt, font=f_pill)
    p_w = (p_box[2] - p_box[0]) + 32
    draw.rounded_rectangle([(W - 54 - p_w, 50), (W - 54, 94)], radius=22, fill=(18, 20, 32, 230), outline=(*badge_rgb, 255), width=3)
    draw.text((W - 54 - p_w + 16, 59), pill_txt, font=f_pill, fill=(255, 255, 255, 255))

    if caption_words:
        w1 = caption_words[0].upper()
        w2 = caption_words[1].upper() if len(caption_words) > 1 else ""

        f_cap = load_font_safe(84, bold=True)
        b1 = draw.textbbox((0, 0), w1, font=f_cap)
        w1_px = b1[2] - b1[0]
        space_px = 24 if w2 else 0
        w2_px = (draw.textbbox((0, 0), w2, font=f_cap)[2] - draw.textbbox((0, 0), w2, font=f_cap)[0]) if w2 else 0

        if w2 and (w1_px + space_px + w2_px) > 920:
            f_cap = load_font_safe(74, bold=True)
            b1 = draw.textbbox((0, 0), w1, font=f_cap)
            b2 = draw.textbbox((0, 0), w2, font=f_cap)
            x1 = (W - (b1[2] - b1[0])) // 2
            x2 = (W - (b2[2] - b2[0])) // 2
            y1 = 1320
            y2 = 1408

            draw.text((x1 + 5, y1 + 6), w1, font=f_cap, fill=(0, 0, 0, 220))
            draw.text((x2 + 5, y2 + 6), w2, font=f_cap, fill=(0, 0, 0, 220))
            draw.text((x1, y1), w1, font=f_cap, fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0, 255))
            draw.text((x2, y2), w2, font=f_cap, fill=(*highlight_color, 255), stroke_width=7, stroke_fill=(0, 0, 0, 255))
        else:
            if w1_px > 940:
                f_cap = load_font_safe(68, bold=True)
                b1 = draw.textbbox((0, 0), w1, font=f_cap)
                w1_px = b1[2] - b1[0]
                w2_px = (draw.textbbox((0, 0), w2, font=f_cap)[2] - draw.textbbox((0, 0), w2, font=f_cap)[0]) if w2 else 0

            total_w = w1_px + space_px + w2_px
            start_x = (W - total_w) // 2
            pos_y = 1365

            draw.text((start_x + 5, pos_y + 6), w1, font=f_cap, fill=(0, 0, 0, 220))
            draw.text((start_x, pos_y), w1, font=f_cap, fill=(255, 255, 255, 255), stroke_width=7, stroke_fill=(0, 0, 0, 255))
            if w2:
                x2 = start_x + w1_px + space_px
                draw.text((x2 + 5, pos_y + 6), w2, font=f_cap, fill=(0, 0, 0, 220))
                draw.text((x2, pos_y), w2, font=f_cap, fill=(*highlight_color, 255), stroke_width=7, stroke_fill=(0, 0, 0, 255))

    if credit_label:
        f_cred = load_font_safe(18, bold=False)
        cred_txt = f"Foto: {credit_label[:48]}"
        cw = draw.textbbox((0, 0), cred_txt, font=f_cred)[2]
        draw.text(((W - cw) // 2, H - 144), cred_txt, font=f_cred, fill=(210, 215, 225, 210))

    draw.rectangle([(0, H - 108), (W, H - 22)], fill=(10, 13, 24, 245))
    draw.rectangle([(0, H - 108), (W, H - 103)], fill=(*badge_rgb, 255))
    draw.rectangle([(0, H - 103), (175, H - 22)], fill=(220, 38, 38, 255))

    f_badge = load_font_safe(30, bold=True)
    draw.text((34, H - 80), "PILNE", font=f_badge, fill=(255, 255, 255, 255))

    f_tick = load_font_safe(28, bold=True)
    clean_t = (ticker_text or "WIĘCEJ WIADOMOŚCI NA PITCHZONE.PL").upper()
    if len(clean_t) > 46:
        clean_t = clean_t[:45].rsplit(" ", 1)[0] + "..."
    draw.text((196, H - 79), clean_t, font=f_tick, fill=(255, 255, 255, 255))

    return overlay

def generate_dopamine_broll_frames(photo_pool_with_credits, badge_text, cat_code):
    loaded_items = []
    valid_urls = []
    seen_hashes = set()

    for u, cred in photo_pool_with_credits:
        try:
            img = download_image_rgba(u)
            # Sprawdzamy unikalny odcisk zdjęcia, żeby nie wkleić 2 identycznych kadrów z różnych linków
            thumb_hash = img.convert("L").resize((16, 16)).tobytes()
            if thumb_hash in seen_hashes:
                continue
            seen_hashes.add(thumb_hash)
            loaded_items.append((img, cred))
            valid_urls.append((u, cred))
        except Exception:
            continue
        if len(loaded_items) >= 6:
            break

    if not loaded_items:
        return [], []

    print(f"[B-ROLL-OK] Załadowano {len(loaded_items)} unikalnych zdjęć do dynamicznego montażu!")
    crop_cycle = ["center", "closeup", "left", "right", "closeup", "center"]
    broll_paths = []
    for i, (src_img, _) in enumerate(loaded_items):
        mode = crop_cycle[i % len(crop_cycle)]
        frame = _render_clean_photo_layer(src_img, crop_mode=mode)
        out_p = f"bg_clip_{i}.png"
        frame.convert("RGB").save(out_p, "PNG", optimize=True)
        broll_paths.append(out_p)

    return broll_paths, valid_urls

def _sanitize_voiceover_script(text):
    s = strip_article_noise(text or "")
    s = re.sub(r'[🚨👇🔊→•|#*`⚡🔥]', '', s)
    s = re.sub(r'https?://\S+', '', s)
    s = re.sub(r'(?:Źródło\s*zdjęcia|Podpis\s*pod\s*zdjęciem|Autor\s*zdjęcia|Fotografia|Zdjęcie|Obejrzyj\s*następne|Watch\s*next)\s*:?[^.!?]*[.!?]?', ' ', s, flags=re.IGNORECASE)
    s = re.sub(r'\s+', ' ', s).strip()

    raw_sentences = re.split(r'(?<=[.!?])\s+', s)
    clean_sentences = []
    for sent in raw_sentences:
        sent = sent.strip()
        if len(sent) < 4:
            continue
        if sent[-1] not in ".!?":
            continue
        clean_sentences.append(sent)

    result = " ".join(clean_sentences).strip()
    if len(result) < 25:
        result = "W piłkarskim świecie znów zawrzało! Zobacz szczegóły tej sytuacji i napisz w komentarzu, kto ma tu rację!"
    return result

def _prepare_tts_pronunciation(text):
    s = _sanitize_voiceover_script(text)
    replacements = [
        (r'\bPremier League\b', 'Premjer Lig'),
        (r'\bChampions League\b', 'Lidze Mistrzów'),
        (r'\bEuropa League\b', 'Lidze Europy'),
        (r'\bConference League\b', 'Lidze Konferencji'),
        (r'\bLa Liga\b', 'La Lidze'),
        (r'\bSerie A\b', 'Serii A'),
        (r'\bvs\.?\b', 'kontra'),
        (r'\bmln\b', 'milionów'),
        (r'\bmld\b', 'miliardów'),
        (r'\btys\.\b', 'tysięcy'),
        (r'\bMbappé\b|\bMbappe\b', 'Mbape'),
        (r'\bVinicius\b|\bVinícius\b', 'Winicjusz'),
        (r'\bBellingham\b', 'Belingam'),
        (r'\bGuardiola\b', 'Gwardiola'),
        (r'\bMourinho\b', 'Murinio'),
        (r'\bFabregas\b|\bFàbregas\b', 'Fabregas'),
        (r'\bLiverpool\b', 'Liwerpul'),
        (r'\bManchester United\b|\bMan Utd\b', 'Manczester Junajted'),
        (r'\bManchester City\b|\bMan City\b', 'Manczester Siti'),
        (r'\bNewcastle\b', 'Njukasl'),
        (r'\bTottenham\b', 'Totenham'),
        (r'\bChelsea\b', 'Czelsi'),
        (r'\bBayern\b', 'Bajern'),
        (r'\bJuventus\b', 'Juwentus'),
        (r'\bFC Barcelona\b', 'Barcelona'),
        (r'\bReal Madrid\b', 'Real Madryt'),
    ]
    for pattern, repl in replacements:
        s = re.sub(pattern, repl, s, flags=re.IGNORECASE)
    s = s.replace(" — ", ", ").replace(" – ", ", ").replace(" - ", ", ")
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def _synthesize_elevenlabs_tts_with_timings(script_text, audio_path="lektor.mp3"):
    if not ELEVENLABS_API_KEY:
        print("[TTS-INFO] Brak ELEVENLABS_API_KEY w env — używam Edge-TTS")
        return False, []

    url = f"{BASE_PREFIX}api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}/with-timestamps"
    payload = json.dumps({
        "text": script_text,
        "model_id": "eleven_flash_v2_5",
        "language_code": "pl",
        "voice_settings": {
            "stability": 0.40,
            "similarity_boost": 0.80,
            "style": 0.50,
            "use_speaker_boost": True
        }
    }).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as res:
            data = json.loads(res.read().decode("utf-8"))
            audio_b64 = data.get("audio_base64", "")
            if not audio_b64:
                print("[TTS-ELEVENLABS-WARN] Puste audio_base64 — przełączam na Edge-TTS")
                return False, []

            with open(audio_path, "wb") as f:
                f.write(base64.b64decode(audio_b64))

            align = data.get("alignment") or {}
            chars = align.get("characters") or []
            starts = align.get("character_start_times_seconds") or []
            ends = align.get("character_end_times_seconds") or []

            word_timings = []
            curr_word = ""
            w_start = None
            w_end = None

            for ch, st, en in zip(chars, starts, ends):
                if ch.isspace():
                    if curr_word:
                        word_timings.append({"word": curr_word, "start": w_start, "end": w_end})
                        curr_word = ""
                        w_start = None
                else:
                    if w_start is None:
                        w_start = float(st)
                    w_end = float(en)
                    curr_word += ch

            if curr_word:
                word_timings.append({"word": curr_word, "start": w_start, "end": w_end})

            print(f"[TTS-ELEVENLABS-OK] Wygenerowano lektora ElevenLabs ({len(word_timings)} słów zsynchronizowanych)")
            return True, word_timings
    except urllib.error.HTTPError as he:
        err_msg = he.read().decode("utf-8", errors="ignore")
        print(f"[TTS-ELEVENLABS-ERR] HTTP {he.code}: {err_msg[:300]} — przełączam awaryjnie na Edge-TTS")
        return False, []
    except Exception as e:
        print(f"[TTS-ELEVENLABS-ERR] {e} — przełączam awaryjnie na Edge-TTS")
        return False, []

async def _synthesize_polish_tts_with_timings_async(script_text, audio_path="lektor.mp3"):
    communicate = edge_tts.Communicate(script_text, VOICE_NAME, rate=VOICE_RATE, pitch=VOICE_PITCH)
    word_timings = []
    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                word_timings.append({
                    "word": chunk["text"],
                    "start": start_s,
                    "end": start_s + dur_s
                })
    return word_timings

def _build_synchronized_caption_segments(display_script, raw_timings, audio_dur):
    display_words = [w.strip() for w in display_script.split() if w.strip()]
    if not display_words:
        return [(["PITCHZONE", "NEWS"], 0.0, audio_dur)], [(0.0, audio_dur)]

    n = len(display_words)
    if len(raw_timings) >= max(3, int(n * 0.55)):
        mapped_times = []
        m = len(raw_timings)
        for i in range(n):
            j = min(m - 1, int(round(i * (m - 1) / max(1, n - 1)))) if n > 1 else 0
            mapped_times.append((raw_timings[j]["start"], raw_timings[j]["end"]))
    else:
        total_chars = sum(max(2, len(w)) for w in display_words)
        cur = 0.0
        mapped_times = []
        for w in display_words:
            dur = audio_dur * (max(2, len(w)) / total_chars)
            mapped_times.append((cur, cur + dur))
            cur += dur

    # 1. Segmenty napisów (pary słów karaoke)
    caption_segments = []
    for i in range(0, n, 2):
        pair = display_words[i:i+2]
        seg_start = 0.0 if i == 0 else mapped_times[i][0]
        if i + 2 < n:
            seg_end = max(seg_start + 0.16, mapped_times[i + 2][0])
        else:
            seg_end = max(seg_start + 0.25, audio_dur)
        caption_segments.append((pair, seg_start, seg_end))

    # 2. Segmenty ZMIANY ZDJĘĆ zsynchronizowane dokładnie ze zdaniami i beatami wypowiedzi lektora!
    cut_indices = [0]
    for idx, w in enumerate(display_words[:-1]):
        # Zmiana zdjęcia dokładnie po zakończeniu zdania (. ! ?) lub średnika/dwukropka
        if w[-1] in ".!?:" and (idx + 1) - cut_indices[-1] >= 3:
            cut_indices.append(idx + 1)
        # Jeśli zdanie jest długie (> 7 słów), robimy dynamiczne cięcie w połowie myśli
        elif (idx + 1) - cut_indices[-1] >= 7 and (n - (idx + 1)) >= 3:
            cut_indices.append(idx + 1)

    photo_cuts = []
    for k, w_idx in enumerate(cut_indices):
        c_start = 0.0 if k == 0 else mapped_times[w_idx][0]
        if k + 1 < len(cut_indices):
            next_w_idx = cut_indices[k + 1]
            c_end = max(c_start + 0.9, mapped_times[next_w_idx][0])
        else:
            c_end = max(c_start + 1.0, audio_dur + 0.45)
        photo_cuts.append((c_start, c_end))

    return caption_segments, photo_cuts

def generate_voiced_video(broll_paths, voiceover_script, ticker_title="", badge_text="NEWS", credit_label="", cat_code="PL", output_video="pitchzone_lektor.mp4", audio_path="lektor.mp3"):
    if not broll_paths:
        return None

    display_script = _sanitize_voiceover_script(voiceover_script)
    spoken_script = _prepare_tts_pronunciation(display_script)

    el_ok, raw_timings = _synthesize_elevenlabs_tts_with_timings(spoken_script, audio_path=audio_path)
    if not el_ok:
        raw_timings = asyncio.run(_synthesize_polish_tts_with_timings_async(spoken_script, audio_path=audio_path))

    if not os.path.exists(audio_path) or os.path.getsize(audio_path) < 1000:
        print("BŁĄD TTS: Nie udało się wygenerować pliku audio lektora.")
        return None

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    probe = subprocess.run([ffmpeg_exe, "-i", audio_path], stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", probe.stderr or "")
    audio_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 10.5

    total_dur = max(8.5, audio_dur + 0.45)
    fps = 25

    caption_segments, photo_cuts = _build_synchronized_caption_segments(display_script, raw_timings, audio_dur)
    accent_cycle = [(255, 214, 0), (255, 55, 75), (0, 225, 255), (0, 245, 135)]

    caption_pngs = []
    cap_durations = []
    for idx, (pair, seg_start, seg_end) in enumerate(caption_segments):
        prog = (idx + 1) / len(caption_segments)
        cap_img = _render_transparent_caption_card(
            pair, accent_cycle[idx % len(accent_cycle)],
            badge_text, cat_code, ticker_title, credit_label, prog
        )
        c_path = f"cap_overlay_{idx}.png"
        cap_img.save(c_path, "PNG")
        caption_pngs.append(c_path)
        if idx < len(caption_segments) - 1:
            cap_durations.append(max(0.16, seg_end - seg_start))
        else:
            cap_durations.append(max(0.45, total_dur - seg_start))

    # Dopasowujemy liczbę klipów wideo dokładnie do punktów cięć zdań lektora!
    num_cuts = len(photo_cuts)
    cut_clips = []
    cut_durations = []
    for idx, (c_start, c_end) in enumerate(photo_cuts):
        img_path = broll_paths[idx % len(broll_paths)]
        dur_s = max(0.8, (total_dur - c_start) if idx == num_cuts - 1 else (c_end - c_start))
        cut_clips.append(img_path)
        cut_durations.append(dur_s)

    # Dopaminowe presety ruchu kamery: celują w twarze/klatkę piersiową (y=0.35*ih), nigdy w buty!
    motion_presets = [
        # 1. Szybki, agresywny najazd (Punch-in na hooka!)
        "z='min(1.03+0.0045*on,1.24)':x='iw/2-(iw/zoom/2)':y='ih*0.36-(ih/zoom/2)'",
        # 2. Dynamiczny odjazd (Snap zoom-out z przybliżenia)
        "z='max(1.22-0.004*on,1.03)':x='iw/2-(iw/zoom/2)':y='ih*0.36-(ih/zoom/2)'",
        # 3. Płynny przejazd kamerą w prawo + lekki zoom
        "z='min(1.06+0.0025*on,1.18)':x='iw/2-(iw/zoom/2)+min(on*2.2,90)':y='ih*0.38-(ih/zoom/2)'",
        # 4. Płynny przejazd kamerą w lewo + lekki zoom
        "z='min(1.06+0.0025*on,1.18)':x='iw/2-(iw/zoom/2)-min(on*2.2,90)':y='ih*0.38-(ih/zoom/2)'",
    ]

    cmd = [ffmpeg_exe, "-y"]
    for p, d_s in zip(cut_clips, cut_durations):
        cmd.extend(["-loop", "1", "-t", f"{d_s:.3f}", "-i", p])
    for c_p, c_d in zip(caption_pngs, cap_durations):
        cmd.extend(["-loop", "1", "-t", f"{c_d:.3f}", "-i", c_p])
    audio_idx = num_cuts + len(caption_pngs)
    cmd.extend(["-i", audio_path])

    filters = []
    for idx, d_s in enumerate(cut_durations):
        frames_cnt = max(15, int(round(d_s * fps)))
        preset = motion_presets[idx % len(motion_presets)]
        # Krótki biały błysk flesza (0.14s) przy zmianie każdego zdjęcia oprócz pierwszego!
        flash_fx = ",fade=t=in:st=0:d=0.14:color=white" if idx > 0 else ""
        filters.append(
            f"[{idx}:v]scale=1512:2688,zoompan={preset}:d={frames_cnt}:s=1080x1920:fps={fps}{flash_fx},format=rgba[bg{idx}];"
        )
    bg_concat = "".join(f"[bg{i}]" for i in range(num_cuts))
    filters.append(f"{bg_concat}concat=n={num_cuts}:v=1:a=0[bg_track];")

    for c_idx in range(len(caption_pngs)):
        in_i = num_cuts + c_idx
        filters.append(f"[{in_i}:v]fps={fps},format=rgba[cap{c_idx}];")
    cap_concat = "".join(f"[cap{i}]" for i in range(len(caption_pngs)))
    filters.append(f"{cap_concat}concat=n={len(caption_pngs)}:v=1:a=0[cap_track];")

    filters.append(f"[bg_track][cap_track]overlay=0:0:shortest=1,format=yuv420p[vout];")
    filters.append(f"[{audio_idx}:a]apad=pad_dur=0.45[aout]")

    cmd.extend([
        "-filter_complex", "".join(filters),
        "-map", "[vout]",
        "-map", "[aout]",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "160k",
        "-t", f"{total_dur:.2f}",
        output_video
    ])

    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if res.returncode == 0 and os.path.exists(output_video) and os.path.getsize(output_video) > 10000:
        print(f"[VIDEO-SYNC-OK] Wygenerowano rolkę MP4 ({total_dur:.1f}s, {num_cuts} cięć pod lektora): {output_video}")
        return output_video

    print(f"BŁĄD FFmpeg ({res.returncode}): {res.stderr[-600:]}")
    return None

def fetch_source_text_and_images(url, fallback_summary):
    found_images = []
    try:
        clean_u = sanitize_url(url)
        req = urllib.request.Request(clean_u, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
        })
        with urllib.request.urlopen(req, timeout=12) as res:
            page_html = res.read().decode('utf-8', errors='ignore')

        meta_patterns = [
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\'](https?://[^"\']+)["\']',
            r'<meta[^>]+content=["\'](https?://[^"\']+)["\'][^>]+property=["\']og:image["\']',
            r'<meta[^>]+name=["\']twitter:image["\'][^>]+content=["\'](https?://[^"\']+)["\']',
        ]
        for pat in meta_patterns:
            for m in re.findall(pat, page_html, flags=re.IGNORECASE):
                cu = sanitize_url(html.unescape(m))
                if cu not in found_images:
                    found_images.append(cu)

        cleaned_html = re.sub(r'<(script|style|nav|header|footer|button|aside|figcaption)[^>]*>.*?</\1>', '', page_html, flags=re.DOTALL | re.IGNORECASE)
        raw_paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', cleaned_html, flags=re.DOTALL | re.IGNORECASE)

        bad_ui_phrases = (
            "football f1", "cookie", "shareclose", "copy link",
            "share page", "read more", "sign up", "subscribe", "watch live",
            "watch next", "obejrzyj następne", "related topics", "highlights",
            "min czytania", "komentarzy", "zaloguj się", "polityka prywatności",
            "image source", "image caption", "photo credit", "getty images", "press association"
        )
        paragraphs = []
        for p in raw_paragraphs:
            text = clean_html(p)
            if len(text) >= 85 and not any(bad in text.lower() for bad in bad_ui_phrases):
                if text not in paragraphs:
                    paragraphs.append(text)
            if len(paragraphs) >= 8:
                break

        if paragraphs:
            return "\n".join(paragraphs), found_images
    except Exception as e:
        print(f"Nie udało się odczytać źródła {url}: {e}")
    return clean_html(fallback_summary), found_images

def get_available_flash_models():
    if not GEMINI_API_KEY:
        print("UWAGA: Brak klucza GEMINI_API_KEY w zmiennych środowiskowych!")
        return []
    return ["gemini-2.0-flash", "gemini-flash-latest"]

def generate_smart_hashtags(pl_title, badge_text):
    tags = []
    league_tag = "#" + re.sub(r'[^a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]', '', badge_text or "PiłkaNożna")
    if league_tag and len(league_tag) > 2:
        tags.append(league_tag)

    club_tags_map = {
        r'\breal(?:u|em|owi)?\s+madryt': "#RealMadryt",
        r'\bbarcelon': "#FCBarcelona",
        r'\barsenal': "#Arsenal",
        r'\bliverpool': "#Liverpool",
        r'\bchelsea\b': "#Chelsea",
        r'\bmanchester\s+united|\bman\s+utd': "#ManUtd",
        r'\bmanchester\s+city|\bman\s+city': "#ManCity",
        r'\bpalace\b': "#CrystalPalace",
        r'\baston\s+vill': "#AstonVilla",
        r'\bbayern': "#FCBayern",
        r'\bdortmund': "#BVB",
        r'\bleverkusen': "#Bayer04",
        r'\bjuventus': "#Juventus",
        r'\binter(?:u|em|owi)?\b': "#Inter",
        r'\bmilan': "#ACMilan",
        r'\bnapoli\b': "#Napoli",
        r'\blegi[aęi]': "#Legia",
        r'\blech(?:a|em|owi|u)?\s+pozna': "#LechPoznań",
        r'\blechi[aęi]': "#LechiaGdańsk",
        r'\bwidzew': "#WidzewŁódź",
        r'\bcracovi': "#Cracovia",
        r'\brak[oó]w': "#Raków",
        r'\bjagielloni': "#Jagiellonia",
        r'\blewandowsk': "#Lewandowski",
        r'\bzieli[nń]sk': "#Zieliński",
        r'\bszcz[eę]sn': "#Szczęsny",
    }
    lower_t = (pl_title or "").lower()
    for pattern, tag in club_tags_map.items():
        if re.search(pattern, lower_t) and tag not in tags:
            tags.append(tag)
        if len(tags) >= 3:
            break

    for extra in ("#PiłkaNożna", "#PitchZone"):
        if extra not in tags:
            tags.append(extra)
    return " ".join(tags[:5])

def build_clean_social_post(pl_title, pl_summary, badge_text):
    clean_sum = fit_summary_cleanly(pl_summary, max_chars=170)
    hashtags = generate_smart_hashtags(pl_title, badge_text)
    if clean_sum and clean_sum.lower() not in pl_title.lower():
        return (
            f"🚨 {pl_title}\n\n"
            f"▪️ {clean_sum}\n\n"
            f"Kto ma tu rację? Dajcie znać w komentarzach! 👇\n\n"
            f"{hashtags}"
        )
    return (
        f"🚨 {pl_title}\n\n"
        f"Pełne szczegóły wydarzenia znajdziecie w artykule na portalu. Co o tym sądzicie? 👇\n\n"
        f"{hashtags}"
    )

def summarize_in_polish_with_gemini(orig_title, source_text, source_name, models_list):
    cleaned_source_text = strip_article_noise(source_text)
    if GEMINI_API_KEY and models_list:
        prompt = (
            f"Jesteś topowym polskim twórcą viralowych rolek piłkarskich na TikToka (styl kanałów z milionowymi zasięgami — dynamiczny, emocjonalny, bez redakcyjnego drętwego języka).\n"
            f"Na podstawie artykułu ze źródła ({source_name}) przygotuj materiały na portal oraz scenariusz dla lektora.\n\n"
            f"BEZWZGLĘDNE ZASADY DLA 'voiceover_script':\n"
            f"- Podawaj WYŁĄCZNIE czyste, najważniejsze fakty sportowe! ZAKAZ wspominania o źródłach zdjęć, podpisach pod zdjęciami, polecanych wideo ('Obejrzyj następne'), agencjach prasowych (Getty, Reuters, Press Association) czy autorach artykułu.\n"
            f"- Każde zdanie musi być krótkie, kompletne i zakończone kropką, wykrzyknikiem lub znakiem zapytania.\n"
            f"- ZAKAZ drętwych zwrotów typu: 'Jak informują media', 'Według doniesień', 'W dniu dzisiejszym'.\n"
            f"- Struktura 4 kroków (łącznie 30–38 słów, ok. 10–12 sekund mówienia):\n"
            f"  1) HOOK (max 5 słów — uderzenie od 1. sekundy!): np. 'Na Old Trafford znów gorąco!' lub 'Nikt nie spodziewał się takiego ruchu!'\n"
            f"  2) KONKRET (2 krótkie zdania z nazwiskami, liczbami i czystym faktem z artykułu).\n"
            f"  3) STAWKA (1 krótkie zdanie, co to zmienia w tabeli, transferze lub meczu).\n"
            f"  4) PROWOKACJA (krótkie pytanie do widza na koniec): np. 'Dobra decyzja czy wielki błąd? Napisz w komentarzu!'\n\n"
            f"Zwróć odpowiedź WYŁĄCZNIE jako czysty obiekt JSON z jedenastoma polami:\n"
            f'- "title": konkretny nagłówek na stronę www po polsku (max 75 znaków)\n'
            f'- "summary": pełne 1-2 zdania po polsku z głównym faktem (max 150 znaków)\n'
            f'- "paragraphs": lista 3 konkretnych akapitów po polsku opisujących szczegóły wydarzenia\n'
            f'- "carousel_hook": mocny, emocjonalny hook (max 42 znaki)\n'
            f'- "carousel_facts": lista 3 krótkich punktów z faktami (każdy max 85 znaków)\n'
            f'- "carousel_question": polaryzujące pytanie do kibiców (max 75 znaków)\n'
            f'- "voiceover_script": żywy, mówiony tekst lektora wg powyższej struktury 4 kroków (30-38 słów, zero źródeł zdjęć, zero hashtagów i emotikonów)\n'
            f'- "tiktok_caption": angażujący opis pod TikToka/Reels (320-460 znaków): 1. linijka to mocny hook z emoji, potem 2-3 konkretne zdania z kulisami/liczbami pod wyszukiwarkę TikToka, potem pytanie A czy B, na końcu 5 trafnych hashtagów (zawsze #PiłkaNożna #PitchZone)\n'
            f'- "x_post": ostry wpis newsowy na X/Twitter (max 230 znaków): zaczyna się od 🚨, potem 2 krótkie myślniki ▪️ z faktami + krótkie pytanie + 3 hashtagi (bez linku)\n'
            f'- "people": lista do 3 PEŁNYCH imion i nazwisk (imię + nazwisko!) głównych piłkarzy lub trenerów z artykułu w pisowni angielskiej\n'
            f'- "topic": dokładna angielska nazwa głównego klubu lub stadionu z artykułu\n\n'
            f"Oryginalny tytuł: {orig_title}\n"
            f"Treść artykułu źródłowego:\n{cleaned_source_text[:3500]}"
        )

        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.75}
        }).encode('utf-8')

        for model_name in models_list:
            api_url = f"{BASE_PREFIX}generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
            try:
                req = urllib.request.Request(api_url, data=payload, headers={'Content-Type': 'application/json'})
                with urllib.request.urlopen(req, timeout=25) as res:
                    data = json.loads(res.read().decode('utf-8'))
                    raw_reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                    raw_reply = re.sub(r'^```json\s*|\s*```$', '', raw_reply, flags=re.IGNORECASE).strip()
                    parsed = json.loads(raw_reply)

                    pl_title = strip_article_noise(parsed.get("title", ""))
                    pl_summary = strip_article_noise(parsed.get("summary", ""))
                    paragraphs = [strip_article_noise(p) for p in parsed.get("paragraphs", []) if strip_article_noise(p)]
                    carousel_hook = strip_article_noise(parsed.get("carousel_hook", "")) or pl_title[:42]
                    carousel_facts = [strip_article_noise(f) for f in parsed.get("carousel_facts", []) if strip_article_noise(f)]
                    carousel_question = strip_article_noise(parsed.get("carousel_question", ""))
                    voiceover_script = _sanitize_voiceover_script(parsed.get("voiceover_script", ""))
                    tiktok_caption = (parsed.get("tiktok_caption") or "").strip()
                    x_post = (parsed.get("x_post") or "").strip()
                    people_list = parsed.get("people", [])
                    if isinstance(people_list, str):
                        people_list = [people_list] if people_list else []
                    topic_name = parsed.get("topic", "")

                    if pl_title and pl_summary and not looks_english(pl_title) and not looks_english(pl_summary):
                        html_body = "".join(f"<p>{p}</p>" for p in paragraphs) if paragraphs else f"<p>{pl_summary}</p>"
                        if len(carousel_facts) < 3:
                            carousel_facts = (paragraphs + [pl_summary])[:3]
                        if not voiceover_script:
                            voiceover_script = _sanitize_voiceover_script(f"{carousel_hook}! {' '.join(carousel_facts[:2])} {carousel_question}")
                        print(f"SUKCES Gemini ({model_name}): {pl_title}")
                        return (
                            pl_title, pl_summary, html_body, tiktok_caption, x_post,
                            people_list, topic_name, carousel_hook, carousel_facts, carousel_question, voiceover_script
                        )
            except urllib.error.HTTPError as he:
                print(f"Błąd HTTP Gemini ({model_name}): {he.code}")
                if he.code == 429:
                    time.sleep(4)
            except Exception as e:
                print(f"Błąd Gemini ({model_name}): {e}")

    print(f"Używam awaryjnego tłumaczenia PL dla: {orig_title}")
    pl_title = strip_article_noise(translate_chunk_to_pl(orig_title))
    if looks_english(pl_title):
        time.sleep(1)
        pl_title = strip_article_noise(translate_chunk_to_pl(orig_title))

    pl_full = strip_article_noise(fallback_translate_to_pl(cleaned_source_text[:800]))
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', pl_full) if len(s.strip()) > 20 and s.strip()[-1] in ".!?"]
    pl_summary = " ".join(sentences[:2])[:170].rsplit(".", 1)[0] + "." if sentences else f"{pl_title}."
    html_body = "".join(f"<p>{s}</p>" for s in sentences[:4]) or f"<p>{pl_summary}</p>"
    fallback_facts = sentences[:3] if sentences else [pl_summary]
    fallback_q = "Co o tym myślisz? Napisz w komentarzu!"
    core_fact = sentences[0] if sentences else ""
    fallback_vo = _sanitize_voiceover_script(f"Nikt się tego nie spodziewał! {pl_title}. {core_fact} {fallback_q}")

    entities = extract_english_entities(f"{orig_title} {pl_title}")
    guess_topic = entities[1] if len(entities) > 1 else (entities[0] if entities else "")
    return (
        pl_title, pl_summary, html_body, "", "",
        entities[:3], guess_topic, pl_title[:42], fallback_facts, fallback_q, fallback_vo
    )

def send_to_discord_with_video(title, summary, portal_link, source, video_path, cover_slide_path=None, tiktok_caption="", x_post="", badge_text=""):
    if not WEBHOOK_URL or "TUTAJ_WKLEJ" in WEBHOOK_URL:
        print("BŁĄD DISCORD: Brak poprawnego adresu DISCORD_WEBHOOK w Secrets!")
        return

    hashtags = generate_smart_hashtags(title, badge_text)

    clean_x = re.sub(r'https?://\S+', '', (x_post or "")).strip()
    if not clean_x:
        clean_x = build_clean_social_post(title, summary, badge_text)
    if "#pitchzone" not in clean_x.lower():
        clean_x = f"{clean_x}\n\n{hashtags}".strip()

    clean_tt = re.sub(r'https?://\S+', '', (tiktok_caption or "")).strip()
    if not clean_tt:
        clean_tt = (
            f"🚨 {title.upper()}\n\n"
            f"{summary}\n\n"
            f"Zgadzacie się z takim obrotem spraw czy to duży błąd? Dajcie znać w komentarzu! 👇\n\n"
            f"{hashtags}"
        )
    if "#pitchzone" not in clean_tt.lower():
        clean_tt = f"{clean_tt}\n\n{hashtags}".strip()
    clean_tt = f"{clean_tt}\n\n📲 Więcej szczegółów i tabele na PITCHZONE.PL (link w bio)"

    content_text = (
        f"🚨 **NOWY NEWS PIŁKARSKI Z LEKTOREM ({source})**\n"
        f"🔗 {portal_link}\n\n"
        f"🎬 **OPIS NA TIKTOK / REELS / SHORTS (gotowy do wklejenia):**\n"
        f"```\n{clean_tt}\n```\n"
        f"🐦 **WPIS NA X / TWITTER:**\n"
        f"```\n{clean_x}\n\n🔗 {portal_link}\n```"
    )

    if len(content_text) > 1950:
        content_text = content_text[:1940] + "\n```"

    attachments = []
    if video_path and os.path.exists(video_path):
        with open(video_path, "rb") as f:
            attachments.append(("file1", "pitchzone_lektor.mp4", "video/mp4", f.read()))
    elif cover_slide_path and os.path.exists(cover_slide_path):
        with open(cover_slide_path, "rb") as f:
            attachments.append(("file1", "pitchzone_okladka.png", "image/png", f.read()))

    if attachments:
        boundary = "----PitchZoneBoundary7MA4YWxkTrZu0gW"
        payload_json = json.dumps({"content": content_text})

        body_parts = [
            (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="payload_json"\r\n'
                f"Content-Type: application/json\r\n\r\n"
                f"{payload_json}\r\n"
            ).encode("utf-8")
        ]

        for field_name, file_name, mime_type, file_bytes in attachments:
            header_part = (
                f"--{boundary}\r\n"
                f'Content-Disposition: form-data; name="{field_name}"; filename="{file_name}"\r\n'
                f"Content-Type: {mime_type}\r\n\r\n"
            ).encode("utf-8")
            body_parts.append(header_part + file_bytes + b"\r\n")

        body_parts.append(f"--{boundary}--\r\n".encode("utf-8"))
        body = b"".join(body_parts)

        req = urllib.request.Request(
            WEBHOOK_URL,
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": "PitchZoneBot/1.0"
            }
        )
        try:
            with urllib.request.urlopen(req, timeout=45) as resp:
                print(f"SUKCES Discord ({attachments[0][1]}): HTTP {resp.status}")
                return
        except urllib.error.HTTPError as he:
            err_body = he.read().decode("utf-8", errors="ignore")
            print(f"Błąd HTTP wysyłki na Discord ({he.code}): {err_body}")
        except Exception as e:
            print(f"Błąd wysyłki na Discord: {e}")

    req = urllib.request.Request(
        WEBHOOK_URL,
        data=json.dumps({"content": content_text}).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': 'PitchZoneBot/1.0'}
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            print(f"SUKCES Discord (tekst): HTTP {resp.status}")
    except Exception as e:
        print(f"Błąd wysyłki tekstu na Discord: {e}")

def balance_news_by_category(articles, max_per_category=25, max_total=150):
    counts = {}
    balanced = []
    for art in articles:
        cat = art.get("category", "OTHER")
        if counts.get(cat, 0) < max_per_category:
            balanced.append(art)
            counts[cat] = counts.get(cat, 0) + 1
        if len(balanced) >= max_total:
            break
    return balanced

def push_news_to_website(new_articles):
    if not GH_TOKEN or not new_articles:
        return

    api_url = get_github_contents_api_url()
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "PitchZone-Bot"
    }

    try:
        req = urllib.request.Request(api_url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as res:
            file_data = json.loads(res.read().decode('utf-8'))
            sha = file_data["sha"]
            existing_news = json.loads(base64.b64decode(file_data["content"]).decode('utf-8'))

        combined = new_articles + existing_news
        updated_news = balance_news_by_category(combined, max_per_category=25, max_total=150)

        encoded_content = base64.b64encode(
            json.dumps(updated_news, ensure_ascii=False, indent=2).encode('utf-8')
        ).decode('utf-8')

        payload = json.dumps({
            "message": f"Auto-news PL: dodano {len(new_articles)} zbalansowanych artykułów",
            "content": encoded_content,
            "sha": sha
        }).encode('utf-8')

        put_req = urllib.request.Request(api_url, data=payload, headers=headers, method="PUT")
        with urllib.request.urlopen(put_req, timeout=15) as put_res:
            print(f"SUKCES zapisu news.json na GitHub (HTTP {put_res.status}): dodano {len(new_articles)} art.")
    except Exception as e:
        print(f"Błąd zapisu news.json na GitHub ({api_url}): {e}")

def check_news():
    sent_links = load_sent_news()
    known_titles = fetch_existing_titles_from_github()
    new_sent_count = 0
    website_batch = []
    models_list = get_available_flash_models()

    for source, raw_url, default_cat, limit_per_run in RSS_SOURCES:
        url = sanitize_url(raw_url)
        try:
            req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'})
            with urllib.request.urlopen(req, timeout=12) as response:
                xml_data = response.read()

            root = ET.fromstring(xml_data)
            items = root.findall('.//item')[:limit_per_run]

            for item in reversed(items):
                title_elem = item.find('title')
                link_elem = item.find('link')
                desc_elem = item.find('description')

                if title_elem is not None and link_elem is not None:
                    orig_title = clean_html(title_elem.text)
                    link = sanitize_url(link_elem.text)
                    rss_summary = clean_html(desc_elem.text) if desc_elem is not None else ""
                    rss_images = _extract_rss_item_images(item)

                    if link not in sent_links:
                        if not is_football_article(orig_title, rss_summary):
                            sent_links.add(link)
                            continue

                        if is_duplicate_topic(orig_title, known_titles):
                            print(f"[DUPLIKAT-WSTĘPNY] Pominięto powtórzony temat: {orig_title}")
                            sent_links.add(link)
                            continue

                        if new_sent_count > 0:
                            time.sleep(4)

                        source_context, page_images = fetch_source_text_and_images(link, rss_summary)
                        all_article_images = list(dict.fromkeys(rss_images + page_images))

                        (
                            pl_title, pl_summary, pl_html_body, tiktok_caption, x_post,
                            people_list, topic_name, carousel_hook, carousel_facts, carousel_question, voiceover_script
                        ) = summarize_in_polish_with_gemini(
                            orig_title, source_context, source, models_list
                        )

                        if looks_english(pl_title) or looks_english(pl_summary):
                            print(f"Pominięto nieprzetłumaczony wpis: {pl_title}")
                            continue

                        if is_duplicate_topic(pl_title, known_titles, orig_title=orig_title):
                            print(f"[DUPLIKAT-PL] Pominięto powtórzony temat: {pl_title}")
                            sent_links.add(link)
                            continue

                        cat_code, badge_text, badge_color = detect_category(
                            orig_title + " " + pl_title, pl_html_body, default_cat=default_cat
                        )

                        photo_pool_with_credits = collect_topic_specific_fresh_photos(
                            orig_title, pl_title, people_list, topic_name,
                            article_images=all_article_images, source_name=source
                        )

                        broll_paths, valid_photo_pool = generate_dopamine_broll_frames(
                            photo_pool_with_credits, badge_text, cat_code
                        )

                        if not broll_paths or not valid_photo_pool:
                            print(f"[POMINIĘTO-BRAK-PRAWDZIWEGO-FOTO] Brak czystych zdjęć boiskowych dla: {pl_title}")
                            continue

                        main_img_url, main_img_credit = valid_photo_pool[0]

                        video_path = None
                        try:
                            video_path = generate_voiced_video(
                                broll_paths, voiceover_script,
                                ticker_title=pl_title, badge_text=badge_text,
                                credit_label=main_img_credit, cat_code=cat_code
                            )
                        except Exception as ge:
                            print(f"Błąd generowania wideo z lektorem: {ge}")

                        portal_direct_link = f"{SITE_URL}/?news={create_article_slug(pl_title)}"
                        cover_path = broll_paths[0] if broll_paths else None
                        send_to_discord_with_video(
                            pl_title, pl_summary, portal_direct_link, source,
                            video_path=video_path, cover_slide_path=cover_path,
                            tiktok_caption=tiktok_caption, x_post=x_post, badge_text=badge_text
                        )

                        sent_links.add(link)
                        known_titles.insert(0, pl_title)
                        new_sent_count += 1
                        now_str = datetime.now(ZoneInfo("Europe/Warsaw")).strftime("%d.%m • %H:%M")

                        website_batch.insert(0, {
                            "category": cat_code,
                            "badge": badge_text,
                            "badgeColor": badge_color,
                            "time": now_str,
                            "source": f"Na podstawie: {source}",
                            "img": main_img_url,
                            "imgCredit": main_img_credit,
                            "title": pl_title,
                            "summary": pl_summary,
                            "content": f"{pl_html_body}<p class='pt-3 border-t border-gray-100 dark:border-border text-xs text-gray-400'>Podsumowanie faktów opracowane na podstawie publikacji {source}. <a href='{link}' target='_blank' rel='noopener' class='text-purple-500 font-bold underline ml-1'>Przeczytaj oryginalny artykuł →</a></p>"
                        })

        except Exception as e:
            print(f"Błąd przetwarzania kanału {source} ({url}): {e}")

    if new_sent_count > 0:
        save_sent_news(sent_links)
        push_news_to_website(website_batch)
    elif len(sent_links) > 0:
        save_sent_news(sent_links)

if __name__ == "__main__":
    check_news()
