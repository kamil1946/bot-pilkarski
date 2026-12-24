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
import math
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
CAT_LOOP_VIDEO_PATH = "kotka_loop.mp4"
GH_TOKEN = os.environ.get("GH_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()
ELEVENLABS_VOICE_ID = os.environ.get("ELEVENLABS_VOICE_ID", "").strip() or "TX3LPaxmHKxFdv7VOQHJ"

VOICE_NAME = "pl-PL-ZofiaNeural"
VOICE_RATE = "+18%"
VOICE_PITCH = "+5Hz"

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

# ================= BEZPIECZNE ZDJĘCIA Z 3 ŹRÓDEŁ =================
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

# ================= GENERATOR WIDEO: ZAPĘTLONE WIDEO KOTKI + FALLBACK PNG =================
def load_font_safe(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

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
        return img

def _choose_cat_pose_file(t_sec, total_dur, is_mouth_open, is_talking):
    """Przełącza pozy kotki segmentami (używane tylko jako fallback, gdy brak kotka_loop.mp4)."""
    has_zdziwiona = os.path.exists("kotka_zdziwiona.png")
    has_wskazuje = os.path.exists("kotka_wskazuje.png")

    if (t_sec < 2.8 or t_sec > max(2.8, total_dur - 2.8)) and has_zdziwiona:
        return "kotka_zdziwiona.png" if is_mouth_open else "kotka_zamknieta.png"
    if 2.8 <= t_sec <= max(3.5, total_dur - 2.8) and has_wskazuje:
        return "kotka_wskazuje.png" if is_mouth_open else "kotka_zamknieta.png"
    return "kotka_otwarta.png" if is_mouth_open else "kotka_zamknieta.png"

def _render_studio_base_frame(
    photo_img,
    ticker_title,
    badge_text,
    cat_code,
    is_mouth_open=False,
    t_sec=0.0,
    total_dur=12.0,
    is_talking=False,
    W=1080,
    H=1920,
):
    if os.path.exists("studio_tlo.png"):
        studio_bg = Image.open("studio_tlo.png").convert("RGBA")
        if studio_bg.size != (W, H):
            studio_bg = studio_bg.resize((W, H), Image.Resampling.LANCZOS)
    else:
        print("[STUDIO-WARN] Brak pliku studio_tlo.png — używam pustego tła")
        studio_bg = Image.new("RGBA", (W, H), (12, 24, 48, 255))

    tv_x, tv_y, tv_w, tv_h = 48, 600, 584, 440
    if photo_img:
        photo_rgba = photo_img.convert("RGBA")
        p_ratio = photo_rgba.width / max(1, photo_rgba.height)
        tv_ratio = tv_w / tv_h
        if p_ratio > tv_ratio:
            nh = tv_h
            nw = int(nh * p_ratio)
        else:
            nw = tv_w
            nh = int(nw / p_ratio)
        p_resized = photo_rgba.resize((nw, nh), Image.Resampling.LANCZOS)
        p_crop = p_resized.crop(((nw - tv_w) // 2, (nh - tv_h) // 2, (nw - tv_w) // 2 + tv_w, (nh - tv_h) // 2 + tv_h))
        studio_bg.paste(p_crop, (tv_x, tv_y), p_crop)

        tv_overlay = Image.new("RGBA", (tv_w, tv_h), (0, 0, 0, 0))
        draw_tv = ImageDraw.Draw(tv_overlay)
        draw_tv.rectangle([(0, tv_h - 95), (tv_w, tv_h - 38)], fill=(185, 28, 28, 235))
        draw_tv.rectangle([(0, tv_h - 38), (tv_w, tv_h)], fill=(15, 23, 42, 235))
        f_tv_p = load_font_safe(26, bold=True)
        draw_tv.text((16, tv_h - 90), "PILNE: PITCH ZONE", font=f_tv_p, fill=(255, 255, 255, 255))
        f_tv_s = load_font_safe(20, bold=True)
        draw_tv.text((16, tv_h - 32), f"WIADOMOŚCI SPORTOWE • {(badge_text or 'NEWS').upper()}", font=f_tv_s, fill=(192, 219, 255, 255))
        studio_bg.paste(tv_overlay, (tv_x, tv_y), tv_overlay)

    char_file = _choose_cat_pose_file(t_sec, total_dur, is_mouth_open, is_talking)
    if os.path.exists(char_file):
        cat_img = Image.open(char_file).convert("RGBA")

        if is_talking:
            angle = math.sin(t_sec * 5.2) * 4.2
            scale_pulse = 1.0 + (0.036 if is_mouth_open else 0.012) + math.sin(t_sec * 7.5) * 0.016
            x_sway = int(math.sin(t_sec * 2.8) * 16)
            y_bounce = int(-16 * abs(math.sin(t_sec * 6.5))) + (-8 if is_mouth_open else 0)
        else:
            angle = math.sin(t_sec * 1.6) * 1.4
            scale_pulse = 1.0 + math.sin(t_sec * 2.2) * 0.012
            x_sway = 0
            y_bounce = int(math.sin(t_sec * 2.2) * 5)

        cat_w = int(600 * scale_pulse)
        cat_h = int(cat_img.height * (cat_w / max(1, cat_img.width)))
        cat_resized = cat_img.resize((cat_w, cat_h), Image.Resampling.LANCZOS)
        cat_rot = cat_resized.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

        base_x = 510 + (600 - cat_rot.width) // 2 + x_sway
        base_y = 615 + (600 - cat_rot.height) // 2 + y_bounce
        studio_bg.paste(cat_rot, (base_x, base_y), cat_rot)
    else:
        print(f"[STUDIO-WARN] Brak pliku postaci: {char_file}")

    draw = ImageDraw.Draw(studio_bg)

    f_pill = load_font_safe(22, bold=True)
    pill_txt = "PILNE NEWSY • PITCH ZONE"
    pb = draw.textbbox((0, 0), pill_txt, font=f_pill)
    pw = (pb[2] - pb[0]) + 36
    draw.rounded_rectangle([(W - pw) // 2, 85, (W + pw) // 2, 135], radius=25, fill=(185, 28, 28, 230))
    draw.text(((W - (pb[2] - pb[0])) // 2 - pb[0], 95 - pb[1]), pill_txt, font=f_pill, fill=(255, 255, 255, 255))

    def _wrap_banner(text, max_lines=3, max_chars=28):
        words = (text or "HIT TRANSFEROWY!").upper().split()
        lines, cur = [], ""
        for w in words:
            trial = (cur + " " + w).strip()
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = w
                if len(lines) == max_lines:
                    break
        if cur and len(lines) < max_lines:
            lines.append(cur)
        return lines or ["HIT TRANSFEROWY!"]

    banner_lines = _wrap_banner(ticker_title)
    font_sz = 36 if len(banner_lines) >= 3 else (40 if len(banner_lines) == 2 else 44)
    line_step = 44 if len(banner_lines) >= 3 else 48
    f_banner = load_font_safe(font_sz, bold=True)
    line_boxes = [draw.textbbox((0, 0), ln, font=f_banner) for ln in banner_lines]
    max_tw = max((b[2] - b[0]) for b in line_boxes)
    bw = min(W - 80, max_tw + 56)
    x0 = (W - bw) // 2
    x1 = x0 + bw
    bh = line_step * len(banner_lines) + 36
    draw.rounded_rectangle([(x0, 160), (x1, 160 + bh)], radius=24, fill=(255, 255, 255, 255), outline=(15, 23, 42, 255), width=3)
    for idx, (ln, b) in enumerate(zip(banner_lines, line_boxes)):
        tw = b[2] - b[0]
        tx = x0 + (bw - tw) // 2 - b[0]
        ty = 178 + idx * line_step - b[1]
        draw.text((tx, ty), ln, font=f_banner, fill=(0, 0, 0, 255))

    f_brand = load_font_safe(24, bold=True)
    draw.text((45, 95), "PITCH\nZONE", font=f_brand, fill=(255, 255, 255, 180))

    return studio_bg

def _render_studio_caption_overlay(base_frame, words, is_mouth_open, W=1080, H=1920):
    canvas = base_frame.copy()
    draw = ImageDraw.Draw(canvas)

    if words:
        w1 = words[0].upper()
        w2 = words[1].upper() if len(words) > 1 else ""

        f_cap = load_font_safe(82, bold=True)
        b1 = draw.textbbox((0, 0), w1, font=f_cap)
        w1_px = b1[2] - b1[0]
        space_px = 24 if w2 else 0
        w2_px = (draw.textbbox((0, 0), w2, font=f_cap)[2] - draw.textbbox((0, 0), w2, font=f_cap)[0]) if w2 else 0

        if w2 and (w1_px + space_px + w2_px) > 940:
            f_cap = load_font_safe(72, bold=True)
            b1 = draw.textbbox((0, 0), w1, font=f_cap)
            b2 = draw.textbbox((0, 0), w2, font=f_cap)
            x1 = (W - (b1[2] - b1[0])) // 2 - b1[0]
            x2 = (W - (b2[2] - b2[0])) // 2 - b2[0]
            y1 = 1380
            y2 = 1475

            draw.text((x1 + 5, y1 + 6), w1, font=f_cap, fill=(0, 0, 0, 220))
            draw.text((x2 + 5, y2 + 6), w2, font=f_cap, fill=(0, 0, 0, 220))
            draw.text((x1, y1), w1, font=f_cap, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
            draw.text((x2, y2), w2, font=f_cap, fill=(255, 220, 0, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
        else:
            total_w = w1_px + space_px + w2_px
            start_x = (W - total_w) // 2 - b1[0]
            pos_y = 1425

            draw.text((start_x + 5, pos_y + 6), w1, font=f_cap, fill=(0, 0, 0, 220))
            draw.text((start_x, pos_y), w1, font=f_cap, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
            if w2:
                x2 = start_x + w1_px + space_px
                draw.text((x2 + 5, pos_y + 6), w2, font=f_cap, fill=(0, 0, 0, 220))
                draw.text((x2, pos_y), w2, font=f_cap, fill=(255, 220, 0, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))

    return canvas

def _build_overlay_layer(photo_img, ticker_title, badge_text, curr_words, W=1080, H=1920):
    """Tworzy przezroczystą warstwę z telewizorkiem, banerem i napisami do nałożenia na kotka_loop.mp4."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))

    tv_x, tv_y, tv_w, tv_h = 48, 600, 584, 440
    if photo_img:
        photo_rgba = photo_img.convert("RGBA")
        p_ratio = photo_rgba.width / max(1, photo_rgba.height)
        tv_ratio = tv_w / tv_h
        if p_ratio > tv_ratio:
            nh = tv_h
            nw = int(nh * p_ratio)
        else:
            nw = tv_w
            nh = int(nw / p_ratio)
        p_resized = photo_rgba.resize((nw, nh), Image.Resampling.LANCZOS)
        p_crop = p_resized.crop(((nw - tv_w) // 2, (nh - tv_h) // 2, (nw - tv_w) // 2 + tv_w, (nh - tv_h) // 2 + tv_h))
        overlay.paste(p_crop, (tv_x, tv_y), p_crop)

        tv_bar = Image.new("RGBA", (tv_w, tv_h), (0, 0, 0, 0))
        draw_tv = ImageDraw.Draw(tv_bar)
        draw_tv.rectangle([(0, tv_h - 95), (tv_w, tv_h - 38)], fill=(185, 28, 28, 235))
        draw_tv.rectangle([(0, tv_h - 38), (tv_w, tv_h)], fill=(15, 23, 42, 235))
        draw_tv.text((16, tv_h - 90), "PILNE: PITCH ZONE", font=load_font_safe(26, bold=True), fill=(255, 255, 255, 255))
        draw_tv.text((16, tv_h - 32), f"WIADOMOŚCI SPORTOWE • {(badge_text or 'NEWS').upper()}", font=load_font_safe(20, bold=True), fill=(192, 219, 255, 255))
        overlay.paste(tv_bar, (tv_x, tv_y), tv_bar)

    draw = ImageDraw.Draw(overlay)

    f_pill = load_font_safe(22, bold=True)
    pill_txt = "PILNE NEWSY • PITCH ZONE"
    pb = draw.textbbox((0, 0), pill_txt, font=f_pill)
    pw = (pb[2] - pb[0]) + 36
    draw.rounded_rectangle([(W - pw) // 2, 85, (W + pw) // 2, 135], radius=25, fill=(185, 28, 28, 230))
    draw.text(((W - (pb[2] - pb[0])) // 2 - pb[0], 95 - pb[1]), pill_txt, font=f_pill, fill=(255, 255, 255, 255))

    words_title = (ticker_title or "HIT TRANSFEROWY!").upper().split()
    banner_lines, cur = [], ""
    for w in words_title:
        trial = (cur + " " + w).strip()
        if len(trial) <= 28:
            cur = trial
        else:
            if cur:
                banner_lines.append(cur)
            cur = w
            if len(banner_lines) == 3:
                break
    if cur and len(banner_lines) < 3:
        banner_lines.append(cur)
    banner_lines = banner_lines or ["HIT TRANSFEROWY!"]

    font_sz = 36 if len(banner_lines) >= 3 else (40 if len(banner_lines) == 2 else 44)
    line_step = 44 if len(banner_lines) >= 3 else 48
    f_banner = load_font_safe(font_sz, bold=True)
    line_boxes = [draw.textbbox((0, 0), ln, font=f_banner) for ln in banner_lines]
    bw = min(W - 80, max((b[2] - b[0]) for b in line_boxes) + 56)
    x0 = (W - bw) // 2
    bh = line_step * len(banner_lines) + 36
    draw.rounded_rectangle([(x0, 160), (x0 + bw, 160 + bh)], radius=24, fill=(255, 255, 255, 255), outline=(15, 23, 42, 255), width=3)
    for idx, (ln, b) in enumerate(zip(banner_lines, line_boxes)):
        tx = x0 + (bw - (b[2] - b[0])) // 2 - b[0]
        ty = 178 + idx * line_step - b[1]
        draw.text((tx, ty), ln, font=f_banner, fill=(0, 0, 0, 255))

    draw.text((45, 95), "PITCH\nZONE", font=load_font_safe(24, bold=True), fill=(255, 255, 255, 180))

    if curr_words:
        w1 = curr_words[0].upper()
        w2 = curr_words[1].upper() if len(curr_words) > 1 else ""
        f_cap = load_font_safe(82, bold=True)
        b1 = draw.textbbox((0, 0), w1, font=f_cap)
        w1_px = b1[2] - b1[0]
        space_px = 24 if w2 else 0
        w2_px = (draw.textbbox((0, 0), w2, font=f_cap)[2] - draw.textbbox((0, 0), w2, font=f_cap)[0]) if w2 else 0

        if w2 and (w1_px + space_px + w2_px) > 940:
            f_cap = load_font_safe(72, bold=True)
            b1 = draw.textbbox((0, 0), w1, font=f_cap)
            b2 = draw.textbbox((0, 0), w2, font=f_cap)
            x1 = (W - (b1[2] - b1[0])) // 2 - b1[0]
            x2 = (W - (b2[2] - b2[0])) // 2 - b2[0]
            draw.text((x1, 1380), w1, font=f_cap, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
            draw.text((x2, 1475), w2, font=f_cap, fill=(255, 220, 0, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
        else:
            start_x = (W - (w1_px + space_px + w2_px)) // 2 - b1[0]
            draw.text((start_x, 1425), w1, font=f_cap, fill=(255, 255, 255, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))
            if w2:
                draw.text((start_x + w1_px + space_px, 1425), w2, font=f_cap, fill=(255, 220, 0, 255), stroke_width=8, stroke_fill=(0, 0, 0, 255))

    return overlay

def generate_studio_video(photo_pool_with_credits, voiceover_script, ticker_title="", badge_text="NEWS", cat_code="PL", output_video="pitchzone_lektor.mp4", audio_path="lektor.mp3"):
    display_script = _sanitize_voiceover_script(voiceover_script)
    spoken_script = _prepare_tts_pronunciation(display_script)

    el_ok, raw_timings = _synthesize_elevenlabs_tts_with_timings(spoken_script, audio_path=audio_path)
    if not el_ok:
        raw_timings = asyncio.run(_synthesize_polish_tts_with_timings_async(spoken_script, audio_path=audio_path))

    if not os.path.exists(audio_path) or os.path.getsize(audio_path) < 1000:
        print("BŁĄD TTS: Brak audio.")
        return None

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    probe = subprocess.run([ffmpeg_exe, "-i", audio_path], stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", probe.stderr or "")
    audio_dur = (int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))) if m else 10.5
    total_dur = max(8.5, audio_dur + 0.45)

    use_loop = os.path.exists(CAT_LOOP_VIDEO_PATH)
    print(
        f"[STUDIO-ASSETS] kotka_loop={use_loop}, "
        f"bg_music={os.path.exists(BG_MUSIC_PATH)}, "
        f"tlo={os.path.exists('studio_tlo.png')}, "
        f"wskazuje={os.path.exists('kotka_wskazuje.png')}, "
        f"zdziwiona={os.path.exists('kotka_zdziwiona.png')}"
    )

    loaded_photos = []
    for u, _ in photo_pool_with_credits[:4]:
        try:
            loaded_photos.append(download_image_rgba(u))
        except Exception:
            continue
    if not loaded_photos:
        loaded_photos.append(Image.new("RGBA", (800, 600), (30, 40, 60, 255)))

    caption_segments, photo_cuts = _build_synchronized_caption_segments(display_script, raw_timings, audio_dur)

    fps = 24
    total_frames = int(round(total_dur * fps))
    frame_paths = []

    for f_idx in range(total_frames):
        t_sec = f_idx / fps
        photo_idx = 0
        for idx, (c_start, c_end) in enumerate(photo_cuts):
            if c_start <= t_sec <= c_end:
                photo_idx = idx % len(loaded_photos)
                break

        curr_words = []
        for pair, seg_start, seg_end in caption_segments:
            if seg_start <= t_sec <= seg_end:
                curr_words = pair
                break

        p = f"frame_{f_idx:04d}.png"
        if use_loop:
            ov = _build_overlay_layer(loaded_photos[photo_idx], ticker_title, badge_text, curr_words)
            ov.save(p, "PNG")
        else:
            is_talking = any(wt["start"] <= t_sec <= wt["end"] + 0.08 for wt in raw_timings)
            is_mouth_open = is_talking and ((f_idx // 3) % 2 == 1)
            base_fr = _render_studio_base_frame(
                loaded_photos[photo_idx], ticker_title, badge_text, cat_code,
                is_mouth_open=is_mouth_open, t_sec=t_sec, total_dur=total_dur, is_talking=is_talking,
            )
            _render_studio_caption_overlay(base_fr, curr_words, is_mouth_open).convert("RGB").save(p, "PNG")
        frame_paths.append(p)

    has_bgm = os.path.exists(BG_MUSIC_PATH)
    if use_loop:
        cmd = [
            ffmpeg_exe, "-y",
            "-stream_loop", "-1", "-i", CAT_LOOP_VIDEO_PATH,
            "-framerate", str(fps), "-i", "frame_%04d.png",
            "-i", audio_path,
        ]
        if has_bgm:
            cmd += ["-stream_loop", "-1", "-i", BG_MUSIC_PATH]
            fc = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[bg];[bg][1:v]overlay=0:0[vout];[2:a]volume=1.0[vo];[3:a]volume=0.12[bgm];[vo][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        else:
            fc = "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920[bg];[bg][1:v]overlay=0:0[vout];[2:a]volume=1.0[aout]"
        cmd += ["-filter_complex", fc, "-map", "[vout]", "-map", "[aout]"]
    else:
        cmd = [ffmpeg_exe, "-y", "-framerate", str(fps), "-i", "frame_%04d.png", "-i", audio_path]
        if has_bgm:
            cmd += [
                "-stream_loop", "-1", "-i", BG_MUSIC_PATH,
                "-filter_complex", "[1:a]volume=1.0[vo];[2:a]volume=0.12[bgm];[vo][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "0:v", "-map", "[aout]",
            ]

    cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest",
        output_video,
    ]
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    for p in frame_paths:
        try:
            os.remove(p)
        except Exception:
            pass

    if res.returncode == 0 and os.path.exists(output_video):
        size_mb = os.path.getsize(output_video) / (1024 * 1024)
        print(f"[VIDEO-STUDIO-OK] Wygenerowano wideo: {output_video} ({size_mb:.2f} MB)")
        return output_video

    print(f"[VIDEO-STUDIO-ERR] FFmpeg kod={res.returncode}: {(res.stderr or '')[-500:]}")
    return None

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
        result = "Sprawdź najnowsze doniesienia piłkarskie na PitchZone. Co o tym sądzisz? Napisz w komentarzu!"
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
                print("[TTS-ELEVENLABS-WARN] Puste audio_base64")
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

            return True, word_timings
    except Exception as e:
        print(f"[TTS-ELEVENLABS-ERR] {e} — przełączam na Edge-TTS")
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

    caption_segments = []
    for i in range(0, n, 2):
        pair = display_words[i:i+2]
        seg_start = 0.0 if i == 0 else mapped_times[i][0]
        if i + 2 < n:
            seg_end = max(seg_start + 0.16, mapped_times[i + 2][0])
        else:
            seg_end = max(seg_start + 0.25, audio_dur)
        caption_segments.append((pair, seg_start, seg_end))

    cut_indices = [0]
    for idx, w in enumerate(display_words[:-1]):
        if w[-1] in ".!?:" and (idx + 1) - cut_indices[-1] >= 3:
            cut_indices.append(idx + 1)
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
        print("UWAGA: Brak klucza GEMINI_API_KEY!")
        return []
    discovered = []
    blocked_tokens = ("lite", "tts", "image", "audio", "live", "native")
    try:
        url = f"{BASE_PREFIX}generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
        req = urllib.request.Request(url, headers={"User-Agent": "PitchZoneBot/1.0"})
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode("utf-8"))
            for m in data.get("models", []):
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                low = name.lower()
                if "generateContent" in methods and "flash" in low and not any(tok in low for tok in blocked_tokens):
                    discovered.append(name)
    except Exception as e:
        print(f"Nie udało się pobrać listy modeli Gemini: {e}")

    fallbacks = ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest"]
    for fb in fallbacks:
        if fb not in discovered:
            discovered.append(fb)
    return discovered[:4]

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

def fit_summary_cleanly(text, max_chars=170):
    s = re.sub(r'\s+', ' ', (text or "").strip())
    if len(s) <= max_chars:
        return s
    cut = s[:max_chars].rsplit(" ", 1)[0].rstrip(",;:- ")
    return (cut + "...") if cut else s[:max_chars]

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
            f"Jesteś dynamiczną, zadziorną prezenterką krótkich newsów piłkarskich na TikToku (styl Breaking News).\n"
            f"Widz musi w PIERWSZEJ sekundzie dostać mocny, konkretny fakt: KTO, CO ZROBIŁ, JAKI WYNIK lub JAKA DECYZJA.\n\n"
            f"BEZWZGLĘDNE ZASADY DLA 'voiceover_script' (30–40 słów, 3–4 krótkie, dynamiczne zdania):\n"
            f"- ZDANIE 1 (MOCNY HOOK): Krótkie, energiczne wejście prosto z konkretami (np. 'Pilne wieści! Jagiellonia tylko remisuje 1:1 z Santą Clarą.').\n"
            f"- ZDANIE 2-3 (KLUCZOWY KONKRET): Najważniejszy szczegół z artykułu (kto strzelił, jaka kwota, co powiedział trener).\n"
            f"- ZDANIE 4 (PYTANIE): Krótkie pytanie do widza na koniec, np. 'Dobra decyzja czy wielki błąd? Napisz w komentarzu!'\n"
            f"- ZAKAZ wspominania o zdjęciach, źródłach, agencjach prasowych, emotikonach czy hashtagach.\n\n"
            f"Zwróć odpowiedź WYŁĄCZNIE jako czysty obiekt JSON z jedenastoma polami:\n"
            f'- "title": konkretny nagłówek na stronę www po polsku (max 75 znaków)\n'
            f'- "summary": pełne 1-2 zdania po polsku z głównym faktem (max 150 znaków)\n'
            f'- "paragraphs": lista 3 konkretnych akapitów po polsku opisujących szczegóły wydarzenia\n'
            f'- "carousel_hook": konkretny nagłówek bez lania wody (max 42 znaki)\n'
            f'- "carousel_facts": lista 3 krótkich punktów z faktami (każdy max 85 znaków)\n'
            f'- "carousel_question": konkretne pytanie do kibiców (max 75 znaków)\n'
            f'- "voiceover_script": konkretny, mówiony tekst lektorki z mocnym hookiem od 1. zdania (30-40 słów)\n'
            f'- "tiktok_caption": angażujący opis pod TikToka/Reels (320-460 znaków): 1. linijka to konkretny news z emoji, potem 2-3 zdania z kulisami/liczbami, potem pytanie A czy B, na końcu 5 trafnych hashtagów (zawsze #PiłkaNożna #PitchZone)\n'
            f'- "x_post": ostry wpis newsowy na X/Twitter (max 230 znaków): zaczyna się od 🚨, potem 2 krótkie myślniki ▪️ z faktami + krótkie pytanie + 3 hashtagi (bez linku)\n'
            f'- "people": lista do 3 PEŁNYCH imion i nazwisk (imię + nazwisko!) głównych piłkarzy lub trenerów z artykułu w pisowni angielskiej\n'
            f'- "topic": dokładna angielska nazwa głównego klubu lub stadionu z artykułu\n\n'
            f"Oryginalny tytuł: {orig_title}\n"
            f"Treść artykułu źródłowego:\n{cleaned_source_text[:3500]}"
        )

        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.45}
        }).encode('utf-8')

        for model_name in models_list:
            api_url = f"{BASE_PREFIX}generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
            for attempt in range(2):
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
                                voiceover_script = _sanitize_voiceover_script(f"{pl_title}. {' '.join(carousel_facts[:2])} {carousel_question}")
                            print(f"SUKCES Gemini ({model_name}): {pl_title}")
                            return (
                                pl_title, pl_summary, html_body, tiktok_caption, x_post,
                                people_list, topic_name, carousel_hook, carousel_facts, carousel_question, voiceover_script
                            )
                    break
                except urllib.error.HTTPError as he:
                    print(f"Błąd HTTP Gemini ({model_name}): {he.code}")
                    if he.code == 429 and attempt == 0:
                        time.sleep(5)
                        continue
                    break
                except Exception as e:
                    print(f"Błąd Gemini ({model_name}): {e}")
                    break

    print(f"Używam awaryjnego tłumaczenia PL dla: {orig_title}")
    pl_title = strip_article_noise(translate_chunk_to_pl(orig_title))
    if looks_english(pl_title):
        time.sleep(1)
        pl_title = strip_article_noise(translate_chunk_to_pl(orig_title))

    pl_full = strip_article_noise(fallback_translate_to_pl(cleaned_source_text[:800]))
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', pl_full) if len(s.strip()) > 25 and s.strip()[-1] in ".!?"]
    pl_summary = " ".join(sentences[:2])[:170].rsplit(".", 1)[0] + "." if sentences else f"{pl_title}."
    html_body = "".join(f"<p>{s}</p>" for s in sentences[:4]) or f"<p>{pl_summary}</p>"
    fallback_facts = sentences[:3] if sentences else [pl_summary]
    fallback_q = "Co o tym sądzisz? Napisz w komentarzu!"
    lead_facts = " ".join(sentences[:2]) if sentences else ""
    fallback_vo = _sanitize_voiceover_script(f"{pl_title}. {lead_facts} {fallback_q}")

    entities = extract_english_entities(f"{orig_title} {pl_title}")
    guess_topic = entities[1] if len(entities) > 1 else (entities[0] if entities else "")
    return (
        pl_title, pl_summary, html_body, "", "",
        entities[:3], guess_topic, pl_title[:42], fallback_facts, fallback_q, fallback_vo
    )

def send_to_discord_with_video(title, summary, portal_link, source, video_path, cover_slide_path=None, tiktok_caption="", x_post="", badge_text=""):
    if not WEBHOOK_URL or "TUTAJ_WKLEJ" in WEBHOOK_URL:
        print("BŁĄD DISCORD: Brak adresu DISCORD_WEBHOOK!")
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
        f"🚨 **STUDIO TELEWIZYJNE PITCH ZONE — WYDANIE SPECJALNE ({source})**\n"
        f"🔗 {portal_link}\n\n"
        f"🎬 **OPIS NA TIKTOK / REELS / SHORTS (gotowy do wklejenia):**\n"
        f"```\n{clean_tt[:750]}\n```\n"
        f"🐦 **WPIS NA X / TWITTER:**\n"
        f"```\n{clean_x[:400]}\n\n🔗 {portal_link}\n```"
    )

    if len(content_text) > 1950:
        content_text = content_text[:1940] + "\n```"

    attachments = []
    if video_path and os.path.exists(video_path):
        with open(video_path, "rb") as f:
            attachments.append(("file1", "pitchzone_lektor.mp4", "video/mp4", f.read()))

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

                        if not photo_pool_with_credits:
                            print(f"[POMINIĘTO] Brak zdjęć dla: {pl_title}")
                            continue

                        main_img_url, main_img_credit = photo_pool_with_credits[0]

                        video_path = None
                        try:
                            video_path = generate_studio_video(
                                photo_pool_with_credits, voiceover_script,
                                ticker_title=pl_title, badge_text=badge_text,
                                cat_code=cat_code
                            )
                        except Exception as ge:
                            print(f"Błąd generowania wideo w studio: {ge}")

                        portal_direct_link = f"{SITE_URL}/?news={create_article_slug(pl_title)}"
                        send_to_discord_with_video(
                            pl_title, pl_summary, portal_direct_link, source,
                            video_path=video_path, cover_slide_path=None,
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
