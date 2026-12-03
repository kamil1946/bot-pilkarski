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
import textwrap
import unicodedata
import asyncio
import subprocess
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont, ImageFilter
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
GH_TOKEN = os.environ.get("GH_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
ELEVENLABS_API_KEY = os.environ.get("ELEVENLABS_API_KEY", "").strip()

# TikTokowy tuning męskiego głosu: wyraźne, naturalne tempo z lekką dynamiką
VOICE_NAME = "pl-PL-MarekNeural"
VOICE_RATE = "+6%"
VOICE_PITCH = "+4Hz"

RSS_SOURCES = [
    ("Weszło", BASE_PREFIX + "weszlo.com/feed/", "EKS", 2),
    ("Football Italia", BASE_PREFIX + "football-italia.net/feed/", "SA", 3),
    ("Bulinews", BASE_PREFIX + "bulinews.com/rss.xml", "BL", 3),
    ("Football España", BASE_PREFIX + "www.football-espana.net/feed", "LL", 3),
    ("BBC Sport", BASE_PREFIX + "feeds.bbci.co.uk/sport/football/rss.xml", "PL", 2),
    ("Sky Sports", BASE_PREFIX + "www.skysports.com/rss/11095", "PL", 2),
]

FALLBACK_IMAGES = [
    BASE_PREFIX + "images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1200&q=80",
    BASE_PREFIX + "images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&q=80",
    BASE_PREFIX + "images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&q=80",
    BASE_PREFIX + "images.unsplash.com/photo-1431324155629-1a6deb1dec8d?auto=format&fit=crop&w=1200&q=80",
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

CLUB_STADIUM_MAP = {
    "arsenal": "Emirates Stadium",
    "liverpool": "Anfield",
    "manchester city": "City of Manchester Stadium",
    "man city": "City of Manchester Stadium",
    "manchester united": "Old Trafford",
    "man utd": "Old Trafford",
    "chelsea": "Stamford Bridge",
    "tottenham": "Tottenham Hotspur Stadium",
    "newcastle": "St James' Park",
    "aston villa": "Villa Park",
    "west ham": "London Stadium",
    "everton": "Goodison Park",
    "brighton": "Falmer Stadium",
    "fulham": "Craven Cottage",
    "crystal palace": "Selhurst Park",
    "brentford": "Brentford Community Stadium",
    "nottingham": "City Ground",
    "wolves": "Molineux Stadium",
    "wolverhampton": "Molineux Stadium",
    "bournemouth": "Dean Court",
    "leicester": "King Power Stadium",
    "real madrid": "Santiago Bernabéu Stadium",
    "real madryt": "Santiago Bernabéu Stadium",
    "bernabeu": "Santiago Bernabéu Stadium",
    "barcelona": "Camp Nou",
    "barca": "Camp Nou",
    "atletico": "Metropolitano Stadium",
    "atlético": "Metropolitano Stadium",
    "sevilla": "Ramón Sánchez Pizjuán Stadium",
    "real betis": "Estadio Benito Villamarín",
    "betis": "Estadio Benito Villamarín",
    "real sociedad": "Anoeta Stadium",
    "athletic bilbao": "San Mamés Stadium (2013)",
    "athletic club": "San Mamés Stadium (2013)",
    "villarreal": "Estadio de la Cerámica",
    "valencia": "Mestalla Stadium",
    "girona": "Estadi Montilivi",
    "celta": "Balaídos",
    "juventus": "Juventus Stadium",
    "inter": "San Siro",
    "ac milan": "San Siro",
    "milan": "San Siro",
    "napoli": "Stadio Diego Armando Maradona",
    "roma": "Stadio Olimpico",
    "lazio": "Stadio Olimpico",
    "atalanta": "Stadio Atleti Azzurri d'Italia",
    "fiorentina": "Stadio Artemio Franchi",
    "bologna": "Stadio Renato Dall'Ara",
    "torino": "Stadio Olimpico Grande Torino",
    "como": "Stadio Giuseppe Sinigaglia",
    "bayern": "Allianz Arena",
    "borussia dortmund": "Westfalenstadion",
    "dortmund": "Westfalenstadion",
    "leverkusen": "BayArena",
    "bayer": "BayArena",
    "leipzig": "Red Bull Arena (Leipzig)",
    "lipsk": "Red Bull Arena (Leipzig)",
    "eintracht": "Waldstadion (Frankfurt)",
    "frankfurt": "Waldstadion (Frankfurt)",
    "stuttgart": "MHPArena",
    "wolfsburg": "Volkswagen Arena",
    "werder": "Weserstadion",
    "freiburg": "Europa-Park Stadion",
    "borussia mönchengladbach": "Borussia-Park",
    "legia": "Polish Army Stadium",
    "lech": "Poznań Stadium",
    "raków": "Miejski Stadion Piłkarski Raków",
    "rakow": "Miejski Stadion Piłkarski Raków",
    "jagiellonia": "Białystok City Stadium",
    "pogoń": "Stadion Miejski im. Floriana Krygiera",
    "pogon": "Stadion Miejski im. Floriana Krygiera",
    "śląsk": "Wrocław Stadium",
    "slask": "Wrocław Stadium",
    "górnik": "Ernest Pohl Stadium",
    "gornik": "Ernest Pohl Stadium",
    "widzew": "Stadion Widzewa",
    "cracovia": "Marshal Józef Piłsudski Stadium",
    "wisła": "Henryk Reyman Stadium",
    "wisla": "Henryk Reyman Stadium",
    "reprezentacja polski": "Stadion Narodowy, Warsaw",
    "poland": "Stadion Narodowy, Warsaw",
    "psg": "Parc des Princes",
    "paris saint-germain": "Parc des Princes",
    "benfica": "Estádio da Luz",
    "sporting": "Estádio José Alvalade",
    "porto": "Estádio do Dragão",
    "ajax": "Johan Cruyff Arena",
    "celtic": "Celtic Park",
    "rangers": "Ibrox Stadium",
}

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

OLD_YEARS_PATTERN = re.compile(r'\b(200\d|201\d|2020|2021|2022)\b')
RECENT_YEARS_PATTERN = re.compile(r'\b(2024|2025|2026)\b')

def sanitize_url(raw_url):
    u = (raw_url or "").strip()
    if "[" in u and "](" in u:
        m = re.search(r'\((https?://[^)]+)\)', u)
        if m:
            return m.group(1).strip()
    return u.replace("[", "").replace("]", "")

def strip_article_noise(text):
    if not text:
        return ""
    s = html.unescape(text)
    s = re.sub(r'\b\d{1,2}\s+(?:stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia)\s+\d{4},?\s*\d{1,2}:\d{2}\b', '', s, flags=re.IGNORECASE)
    s = re.sub(r'[•·|]\s*\d+\s*min(?:\s+czytania)?', '', s, flags=re.IGNORECASE)
    s = re.sub(r'\b\d+\s*min\s+czytania\b', '', s, flags=re.IGNORECASE)
    s = re.sub(r'\b(?:fot\.|zdjęcie:|źródło:|czytaj też:|zobacz także:).*$', '', s, flags=re.IGNORECASE)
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
    api_url = f"{BASE_PREFIX}api.github.com/repos/{GITHUB_REPO}/contents/{GITHUB_FILE_PATH}"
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
    phrases = re.findall(r'\b[A-ZÁÉÍÓÚÜÑĆŁŚŹŻ][a-záéíóúüñćłśźż]+(?:\s+[A-ZÁÉÍÓÚÜÑĆŁŚŹŻ][a-záéíóúüñćłśźż]+){1,2}\b', orig_title)
    results = []
    for p in phrases:
        words = p.split()
        filtered = [w for w in words if w not in stop_words and len(w) > 2]
        if len(filtered) >= 2:
            candidate = " ".join(filtered)
            if candidate not in results:
                results.append(candidate)
    results.sort(key=lambda x: (-len(x.split()), -len(x)))
    return results[:6]

def find_club_stadium_from_text(combined_text):
    lower = (combined_text or "").lower()
    for club_key, stadium_name in CLUB_STADIUM_MAP.items():
        if re.search(r'\b' + re.escape(club_key) + r'\b', lower):
            return stadium_name
    return None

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
        "legia warszawa", "lech poznań", "raków częstochowa", "jagiellonia białystok",
        "pogoń szczecin", "górnik zabrze", "śląsk wrocław", "cracovia", "widzew łódź",
        "motor lublin", "piast gliwice", "korona kielce", "radomiak radom", "stal mielec",
        "puszcza niepołomice", "zagłębie lubin", "gks katowice", "lechia gdańsk", "wisła kraków"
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

def is_valid_photo_url(url):
    if not url:
        return False
    lower = url.lower()
    bad_tokens = [
        "flag", "logo", "crest", "kit_", "icon", "map", "diagram",
        "signature", "trophy", "cartoon", "caricature", "drawing",
        "stadium_plan", "lineup", "formation", ".svg", ".gif"
    ]
    if any(bad in lower for bad in bad_tokens):
        return False
    return any(ext in lower for ext in [".jpg", ".jpeg", ".png"])

def _score_commons_candidate(title, meta_date, width, height, club_hint=""):
    """
    Ocenia kandydatów z Wikimedia Commons tak, aby wygrywały AKTUALNE zdjęcia (2024-2026)
    z obecnym klubem piłkarza, a stare zdjęcia z 2018 roku spadały na sam dół.
    """
    score = 0
    combined = f"{title} {meta_date}".lower()

    if "2026" in combined:
        score += 120
    elif "2025" in combined:
        score += 105
    elif "2024" in combined:
        score += 85
    elif "2023" in combined:
        score += 35

    if OLD_YEARS_PATTERN.search(combined):
        score -= 90

    if club_hint and len(club_hint.strip()) > 2:
        club_words = [w.lower() for w in club_hint.split() if len(w) > 3]
        if any(cw in combined for cw in club_words):
            score += 45

    if width and width >= 800:
        score += 15
    if height and width and height >= width * 0.7:
        score += 10

    return score

def fetch_wikimedia_commons_image(query_term, club_hint="", prefer_recent=True):
    if not query_term or len(query_term.strip()) < 3:
        return None, None
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query_term.strip()}",
        "gsrnamespace": "6",
        "gsrlimit": "15",
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
        "iiurlwidth": "1200"
    })
    url = f"{BASE_PREFIX}commons.wikimedia.org/w/api.php?{params}"
    headers = {"User-Agent": "PitchZoneBot/1.0 (https://pitchzone.pl; contact@pitchzone.pl)"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=9) as res:
            data = json.loads(res.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            candidates = []

            for page in pages.values():
                info = page.get("imageinfo", [{}])[0]
                thumb_url = info.get("thumburl") or info.get("url")
                width = info.get("thumbwidth") or info.get("width") or 0
                height = info.get("thumbheight") or info.get("height") or 0
                page_title = page.get("title", "")

                if not is_valid_photo_url(thumb_url) or not is_valid_photo_url(page_title):
                    continue
                if width and width < 450:
                    continue

                meta = info.get("extmetadata", {})
                date_val = clean_html(meta.get("DateTimeOriginal", {}).get("value", ""))
                score = _score_commons_candidate(page_title, date_val, width, height, club_hint=club_hint)

                license_name = meta.get("LicenseShortName", {}).get("value", "CC BY-SA")
                artist_raw = meta.get("Artist", {}).get("value", "Wikimedia Commons")
                artist_clean = clean_html(artist_raw)[:40].strip() or "Wikimedia Commons"
                candidates.append((score, thumb_url, f"Fot. {artist_clean} ({license_name})"))

            if candidates:
                candidates.sort(key=lambda x: x[0], reverse=True)
                best_score, best_url, best_credit = candidates[0]
                if not prefer_recent or best_score >= 20:
                    return best_url, best_credit
    except Exception:
        pass
    return None, None

def fetch_wikipedia_main_image(query_term, lang="en", require_football_context=False):
    if not query_term or len(query_term.strip()) < 3:
        return None, None
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query_term.strip(),
        "gsrlimit": "5",
        "prop": "pageimages|extracts",
        "exintro": "1",
        "explaintext": "1",
        "exsentences": "2",
        "pithumbsize": "1200",
        "pilicense": "free"
    })
    url = f"{BASE_PREFIX}{lang}.wikipedia.org/w/api.php?{params}"
    headers = {"User-Agent": "PitchZoneBot/1.0 (https://pitchzone.pl; contact@pitchzone.pl)"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as res:
            data = json.loads(res.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            sorted_pages = sorted(pages.values(), key=lambda x: x.get("index", 99))
            for page in sorted_pages:
                thumb = page.get("thumbnail", {}).get("source")
                page_image_name = page.get("pageimage", "")
                extract = (page.get("extract") or "").lower()

                if not thumb or not is_valid_photo_url(thumb) or not is_valid_photo_url(page_image_name):
                    continue

                if require_football_context:
                    football_words = ["football", "soccer", "midfielder", "striker", "defender", "goalkeeper", "manager", "coach", "piłkarz", "trener", "klub"]
                    if not any(w in extract for w in football_words):
                        continue

                return thumb, "Wikimedia Commons (CC)"
    except Exception:
        pass
    return None, None

def get_legal_article_image(people_list, club_or_topic, orig_title="", pl_title="", index=0):
    person_candidates = []
    for p in (people_list or []):
        if p and len(p.strip()) > 2:
            person_candidates.append(p.strip())

    for entity in extract_english_entities(f"{orig_title} {pl_title}"):
        if entity not in person_candidates:
            person_candidates.append(entity)

    club_clean = (club_or_topic or "").strip()
    seen_persons = set()

    for person in person_candidates:
        key = person.lower()
        if key in seen_persons:
            continue
        seen_persons.add(key)

        recent_queries = [f"{person} 2026", f"{person} 2025", f"{person} 2024"]
        if club_clean and club_clean.lower() != key:
            recent_queries.insert(0, f"{person} {club_clean}")

        for rq in recent_queries:
            img, credit = fetch_wikimedia_commons_image(rq, club_hint=club_clean, prefer_recent=True)
            if img:
                print(f"[FOTO-AKTUALNE] Znaleziono świeże zdjęcie ({rq})")
                return img, credit

        img, credit = fetch_wikimedia_commons_image(f"{person} football", club_hint=club_clean, prefer_recent=False)
        if img:
            print(f"[FOTO-COMMONS] Znaleziono zdjęcie dla: {person}")
            return img, credit

        for q in (person, f"{person} footballer", f"{person} football manager"):
            img, credit = fetch_wikipedia_main_image(q, lang="en", require_football_context=True)
            if img:
                print(f"[FOTO-WIKI] Znaleziono zdjęcie piłkarskie dla: {person}")
                return img, credit

    stadium_name = find_club_stadium_from_text(f"{orig_title} {pl_title} {club_clean}")
    if stadium_name:
        img, credit = fetch_wikimedia_commons_image(stadium_name, prefer_recent=False)
        if img:
            print(f"[FOTO-STADION] Dopasowano stadion: {stadium_name}")
            return img, credit
        img, credit = fetch_wikipedia_main_image(stadium_name, lang="en", require_football_context=False)
        if img:
            return img, credit

    if club_clean and len(club_clean) > 2:
        img, credit = fetch_wikimedia_commons_image(club_clean, prefer_recent=False)
        if img:
            print(f"[FOTO-TEMAT] Znaleziono dla tematu: {club_clean}")
            return img, credit
        img, credit = fetch_wikipedia_main_image(club_clean, lang="en", require_football_context=False)
        if img:
            return img, credit

    fallback_url = FALLBACK_IMAGES[index % len(FALLBACK_IMAGES)]
    return fallback_url, "Unsplash (CC0)"

# ================= GENERATOR DYNAMICZNEGO WIDEO TIKTOK + LEKTOR AI =================
def load_font_safe(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def load_white_logo(target_height=46):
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

def download_image_rgba(url):
    clean_u = sanitize_url(url)
    headers = {
        "User-Agent": "PitchZoneBot/1.0 (https://pitchzone.pl; contact@pitchzone.pl) Python-urllib"
    }
    req = urllib.request.Request(clean_u, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as res:
        return Image.open(io.BytesIO(res.read())).convert("RGBA")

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

def _prepare_base_photo(img_url, img_credit, W=1080, H=1920):
    bg = None
    actual_credit = img_credit or "Unsplash (CC0)"
    for candidate_url, candidate_credit in [(img_url, actual_credit), (FALLBACK_IMAGES[0], "Unsplash (CC0)")]:
        try:
            bg = download_image_rgba(candidate_url)
            actual_credit = candidate_credit
            break
        except Exception as e:
            print(f"Próba pobrania tła ({candidate_url}) nieudana: {e}")

    if bg:
        target_ratio = W / H
        bg_ratio = bg.width / max(1, bg.height)
        if bg_ratio > target_ratio:
            new_h = H
            new_w = int(new_h * bg_ratio)
        else:
            new_w = W
            new_h = int(new_w / bg_ratio)

        bg = bg.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = max(0, (new_w - W) // 2)
        top = 0
        bg = bg.crop((left, top, left + W, min(new_h, top + H)))
    else:
        bg = Image.new("RGBA", (W, H), (14, 16, 28, 255))

    return bg, actual_credit

def _draw_header_and_dots(canvas, draw, badge_rgb, slide_idx, total_slides=3):
    W = canvas.width
    text_start_x = 64
    logo_img = load_white_logo(target_height=46)
    if logo_img:
        canvas.paste(logo_img, (64, 58), logo_img)
        text_start_x = 64 + logo_img.width + 16

    font_brand = load_font_safe(38, bold=True)
    draw.text((text_start_x, 60), "PITCH", font=font_brand, fill=(255, 255, 255, 255))
    pitch_w = draw.textbbox((0, 0), "PITCH", font=font_brand)[2]
    draw.text((text_start_x + pitch_w + 10, 60), "ZONE", font=font_brand, fill=(*badge_rgb, 255))

    dot_r = 8
    gap = 14
    total_w = total_slides * (dot_r * 2) + (total_slides - 1) * gap
    start_x = W - 64 - total_w
    cy = 82
    for i in range(total_slides):
        cx = start_x + i * (dot_r * 2 + gap) + dot_r
        color = (*badge_rgb, 255) if i == slide_idx else (255, 255, 255, 95)
        draw.ellipse([(cx - dot_r, cy - dot_r), (cx + dot_r, cy + dot_r)], fill=color)

def generate_vertical_slides(img_url, img_credit, source_name, badge_text, cat_code, hook_title, facts_list, question_text):
    """
    Generuje 3 klatki bazowe (1080x1920) z pełniejszym wypełnieniem przestrzeni na 2. i 3. slajdzie,
    pozostawiając dolne ~360 px wolne na dynamiczne żółto-czarne napisy w stylu TikToka.
    """
    W, H = 1080, 1920
    badge_rgb = CATEGORY_META.get(cat_code, CATEGORY_META["PL"])[2]
    badge_label = (badge_text or "NEWS").upper()
    base_bg, actual_credit = _prepare_base_photo(img_url, img_credit, W, H)

    output_paths = []

    # ==================== SLAJD 1: HOOK ====================
    s1 = base_bg.copy()
    ov1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_ov1 = ImageDraw.Draw(ov1)
    for y in range(280):
        d_ov1.line([(0, y), (W, y)], fill=(6, 6, 10, int(205 * (1 - y / 280))))
    for y in range(660, H):
        ratio = min(1.0, (y - 660) / 760)
        d_ov1.line([(0, y), (W, y)], fill=(8, 8, 12, int(248 * (ratio ** 1.25))))
    s1 = Image.alpha_composite(s1, ov1)
    d1 = ImageDraw.Draw(s1)

    _draw_header_and_dots(s1, d1, badge_rgb, slide_idx=0)

    font_hook = load_font_safe(66, bold=True)
    wrapped_hook = textwrap.wrap(hook_title, width=21)[:4]
    hook_h = len(wrapped_hook) * 82
    hook_bottom = H - 480
    hook_top = hook_bottom - hook_h
    badge_top = hook_top - 78

    font_badge = load_font_safe(26, bold=True)
    b_box = d1.textbbox((0, 0), badge_label, font=font_badge)
    b_w = (b_box[2] - b_box[0]) + 46
    d1.rounded_rectangle([(64, badge_top), (64 + b_w, badge_top + 52)], radius=14, fill=(*badge_rgb, 255))
    d1.text((87, badge_top + 11), badge_label, font=font_badge, fill=(255, 255, 255, 255))

    d1.rectangle([(64, hook_top + 8), (74, hook_top + hook_h - 8)], fill=(*badge_rgb, 255))
    curr_y = hook_top
    for line in wrapped_hook:
        d1.text((98, curr_y + 3), line, font=font_hook, fill=(0, 0, 0, 200))
        d1.text((96, curr_y), line, font=font_hook, fill=(255, 255, 255, 255))
        curr_y += 82

    credit_short = (actual_credit or "Unsplash")[:36]
    rf_font = load_font_safe(18, bold=False)
    d1.text((64, hook_bottom + 24), f"Źródło: {source_name}  •  Foto: {credit_short}", font=rf_font, fill=(185, 185, 200, 225))

    p1 = "slajd_1_hook.png"
    s1.convert("RGB").save(p1, "PNG", optimize=True)
    output_paths.append(p1)

    # ==================== SLAJD 2: FAKTY (PEŁNIEJSZE, WIĘKSZE KARTY) ====================
    s2 = base_bg.copy().filter(ImageFilter.GaussianBlur(radius=16))
    dark_layer = Image.new("RGBA", (W, H), (10, 11, 18, 226))
    s2 = Image.alpha_composite(s2, dark_layer)
    d2 = ImageDraw.Draw(s2)

    _draw_header_and_dots(s2, d2, badge_rgb, slide_idx=1)

    d2.text((64, 152), "CO MUSISZ WIEDZIEĆ:", font=load_font_safe(26, bold=True), fill=(*badge_rgb, 255))
    d2.text((64, 190), "Najważniejsze fakty", font=load_font_safe(54, bold=True), fill=(255, 255, 255, 255))

    clean_facts = [strip_article_noise(f) for f in (facts_list or []) if strip_article_noise(f)][:3]
    while len(clean_facts) < 3:
        clean_facts.append("Szczegóły oraz pełna analiza sytuacji dostępne na portalu PITCHZONE.PL.")

    f_num = load_font_safe(32, bold=True)
    f_fact = load_font_safe(33, bold=False)
    card_y = 285

    for idx, fact in enumerate(clean_facts):
        wrapped_f = textwrap.wrap(fact, width=34)[:5]
        card_h = max(285, 76 + len(wrapped_f) * 45)
        d2.rounded_rectangle(
            [(64, card_y), (W - 64, card_y + card_h)],
            radius=26,
            fill=(18, 20, 32, 248),
            outline=(*badge_rgb, 230),
            width=3
        )
        d2.rounded_rectangle([(90, card_y + 32), (166, card_y + 100)], radius=16, fill=(*badge_rgb, 255))
        d2.text((108, card_y + 46), f"0{idx + 1}", font=f_num, fill=(255, 255, 255, 255))

        text_block_h = len(wrapped_f) * 45
        ty = card_y + max(32, (card_h - text_block_h) // 2)
        for line in wrapped_f:
            d2.text((192, ty), line, font=f_fact, fill=(255, 255, 255, 255))
            ty += 45

        card_y += card_h + 28

    d2.text((64, card_y + 6), f"PITCHZONE.PL  •  Na podstawie: {source_name}", font=load_font_safe(22, bold=True), fill=(175, 178, 198, 220))

    p2 = "slajd_2_fakty.png"
    s2.convert("RGB").save(p2, "PNG", optimize=True)
    output_paths.append(p2)

    # ==================== SLAJD 3: PYTANIE DO KIBICÓW (PEŁNIEJSZY UKŁAD) ====================
    s3 = base_bg.copy().filter(ImageFilter.GaussianBlur(radius=18))
    dark_layer3 = Image.new("RGBA", (W, H), (8, 9, 15, 232))
    s3 = Image.alpha_composite(s3, dark_layer3)
    d3 = ImageDraw.Draw(s3)

    _draw_header_and_dots(s3, d3, badge_rgb, slide_idx=2)

    box_top = 225
    box_bottom = 1135
    d3.rounded_rectangle(
        [(64, box_top), (W - 64, box_bottom)],
        radius=32,
        fill=(18, 20, 32, 248),
        outline=(*badge_rgb, 235),
        width=4
    )

    tag_txt = "TWOJA OPINIA"
    f_tag = load_font_safe(28, bold=True)
    tw = d3.textbbox((0, 0), tag_txt, font=f_tag)[2]
    d3.rounded_rectangle([((W - tw - 64) // 2, box_top + 52), ((W + tw + 64) // 2, box_top + 112)], radius=16, fill=(*badge_rgb, 255))
    d3.text(((W - tw) // 2, box_top + 66), tag_txt, font=f_tag, fill=(255, 255, 255, 255))

    q_clean = strip_article_noise(question_text) or "Co sądzicie o tej sytuacji? Dajcie znać w komentarzu!"
    f_q = load_font_safe(58, bold=True)
    wrapped_q = textwrap.wrap(q_clean, width=20)[:7]
    q_total_h = len(wrapped_q) * 74
    qy = box_top + 150 + max(0, (610 - q_total_h) // 2)

    for line in wrapped_q:
        lw = d3.textbbox((0, 0), line, font=f_q)[2]
        d3.text(((W - lw) // 2, qy), line, font=f_q, fill=(255, 255, 255, 255))
        qy += 74

    d3.line([(140, box_bottom - 125), (W - 140, box_bottom - 125)], fill=(255, 255, 255, 45), width=2)

    sub_q = "Napisz w komentarzu 👇  •  Zostaw follow po więcej!"
    f_subq = load_font_safe(29, bold=True)
    sqw = d3.textbbox((0, 0), sub_q, font=f_subq)[2]
    d3.text(((W - sqw) // 2, box_bottom - 92), sub_q, font=f_subq, fill=(230, 232, 245, 255))

    cta_top = 1175
    cta_bottom = 1365
    d3.rounded_rectangle([(64, cta_top), (W - 64, cta_bottom)], radius=26, fill=(*badge_rgb, 255))
    cta_main = "Pełny artykuł i tabele na PITCHZONE.PL"
    f_ctam = load_font_safe(34, bold=True)
    cmw = d3.textbbox((0, 0), cta_main, font=f_ctam)[2]
    d3.text(((W - cmw) // 2, cta_top + 38), cta_main, font=f_ctam, fill=(255, 255, 255, 255))

    cta_sub = "Link w bio • Codzienne newsy ze świata piłki"
    f_ctas = load_font_safe(26, bold=False)
    csw = d3.textbbox((0, 0), cta_sub, font=f_ctas)[2]
    d3.text(((W - csw) // 2, cta_top + 102), cta_sub, font=f_ctas, fill=(245, 245, 255, 255))

    p3 = "slajd_3_dyskusja.png"
    s3.convert("RGB").save(p3, "PNG", optimize=True)
    output_paths.append(p3)

    return output_paths

def _format_ass_timestamp(seconds):
    cs = int(round(max(0.0, seconds) * 100))
    hrs = cs // 360000
    cs %= 360000
    mins = cs // 6000
    cs %= 6000
    secs = cs // 100
    cs %= 100
    return f"{hrs}:{mins:02d}:{secs:02d}.{cs:02d}"

def _build_tiktok_ass_captions(script_text, total_duration, ass_path="napisy.ass"):
    """
    Tworzy napisy w stylu TikTok / CapCut (.ass):
    - Krótkie, dynamiczne 2-3 wyrazowe paczki słów
    - Duża, masywna czcionka DejaVu Sans Bold
    - Jaskrawy żółto-złoty kolor (#FFE600 -> &H0000E6FF w BGR) z grubym czarnym obrysem i cieniem
    - Umieszczone w dolnej strefie (MarginV=195 w rozdzielczości 1080x1920), idealnie pod kartami!
    """
    words = [w.strip() for w in script_text.split() if w.strip()]
    if not words:
        return None

    chunks = []
    curr = []
    for w in words:
        curr.append(w)
        if len(curr) >= 3 or (len(curr) >= 2 and w[-1] in ".!?,;:"):
            chunks.append(" ".join(curr).upper())
            curr = []
    if curr:
        chunks.append(" ".join(curr).upper())

    ass_header = (
        "[Script Info]\n"
        "ScriptType: v4.00+\n"
        "PlayResX: 1080\n"
        "PlayResY: 1920\n"
        "ScaledBorderAndShadow: yes\n\n"
        "[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding\n"
        "Style: TikTokPop,DejaVu Sans,78,&H0000E6FF,&H00FFFFFF,&H00000000,&H96000000,"
        "-1,0,0,0,100,100,1.5,0,1,7,4,2,70,70,195,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    total_chars = sum(len(c) for c in chunks) or 1
    usable_dur = max(2.0, total_duration - 0.25)
    curr_t = 0.04
    events = []

    for idx, chunk in enumerate(chunks, start=1):
        seg_dur = max(0.55, usable_dur * (len(chunk) / total_chars))
        end_t = min(total_duration, curr_t + seg_dur)
        if idx == len(chunks):
            end_t = max(end_t, total_duration - 0.04)

        wrapped = "\\N".join(textwrap.wrap(chunk, width=18)[:2])
        pop_tag = r"{\fscx92\fscy92\t(0,90,\fscx103\fscy103)\t(90,170,\fscx100\fscy100)}"
        events.append(
            f"Dialogue: 0,{_format_ass_timestamp(curr_t)},{_format_ass_timestamp(end_t)},TikTokPop,,0,0,0,,{pop_tag}{wrapped}"
        )
        curr_t = end_t

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events) + "\n")

    return ass_path

def _synthesize_elevenlabs_tts(script_text, audio_path="lektor.mp3"):
    if not ELEVENLABS_API_KEY:
        return False
    voice_id = "TX3LPaxmHKxFdv7VOQHJ"
    url = f"{BASE_PREFIX}api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": script_text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.42, "similarity_boost": 0.78, "style": 0.45}
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "xi-api-key": ELEVENLABS_API_KEY,
            "Content-Type": "application/json",
            "Accept": "audio/mpeg"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as res:
            with open(audio_path, "wb") as f:
                f.write(res.read())
        print("[TTS-ELEVENLABS] Wygenerowano ultrarealistyczny głos lektora!")
        return True
    except Exception as e:
        print(f"Błąd ElevenLabs (przełączam na głos Edge TTS): {e}")
        return False

async def _synthesize_polish_tts_async(script_text, audio_path="lektor.mp3"):
    communicate = edge_tts.Communicate(script_text, VOICE_NAME, rate=VOICE_RATE, pitch=VOICE_PITCH)
    await communicate.save(audio_path)

def generate_voiced_video(slide_paths, voiceover_script, cat_code="PL", output_video="pitchzone_lektor.mp4", audio_path="lektor.mp3"):
    """
    Generuje dynamiczne wideo 30 FPS z męskim lektorem + żółto-czarnymi napisami na dole.
    """
    if not slide_paths or len(slide_paths) < 3:
        return None

    clean_script = re.sub(r'[🚨👇🔊→•|#*`]', '', voiceover_script or "")
    clean_script = re.sub(r'https?://\S+', '', clean_script)
    clean_script = re.sub(r'\s+', ' ', clean_script).strip()
    if len(clean_script) < 25:
        clean_script = "Najnowsze informacje ze świata piłki nożnej. Sprawdź szczegóły na ekranie i daj znać w komentarzu, co o tym sądzisz!"

    if not _synthesize_elevenlabs_tts(clean_script, audio_path=audio_path):
        asyncio.run(_synthesize_polish_tts_async(clean_script, audio_path=audio_path))

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    probe = subprocess.run([ffmpeg_exe, "-i", audio_path], stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", probe.stderr or "")
    if m:
        audio_dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    else:
        audio_dur = 11.0

    total_dur = max(9.0, audio_dur + 0.45)
    fade_dur = 0.42

    d1 = max(3.0, total_dur * 0.28 + fade_dur)
    d3 = max(2.8, total_dur * 0.24 + fade_dur)
    d2 = max(3.6, total_dur - (d1 - fade_dur) - (d3 - fade_dur))

    fps = 30
    f1 = int(d1 * fps)
    f2 = int(d2 * fps)
    f3 = int(d3 * fps)

    ass_path = _build_tiktok_ass_captions(clean_script, total_dur, ass_path="napisy.ass")

    badge_rgb = CATEGORY_META.get(cat_code, CATEGORY_META["PL"])[2]
    hex_bar_color = f"0x{badge_rgb[0]:02x}{badge_rgb[1]:02x}{badge_rgb[2]:02x}"

    off1 = max(1.0, d1 - fade_dur)
    off2 = max(2.0, off1 + d2 - fade_dur)

    filter_parts = [
        f"[0:v]scale=2160:3840,zoompan=z='min(zoom+0.0015,1.16)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f1}:s=1080x1920:fps={fps},format=yuv420p[v0];",
        f"[1:v]scale=2160:3840,zoompan=z='min(zoom+0.0010,1.12)':x='iw/2-(iw/zoom/2)+sin(on/24)*16':y='ih/2-(ih/zoom/2)':d={f2}:s=1080x1920:fps={fps},format=yuv420p[v1];",
        f"[2:v]scale=2160:3840,zoompan=z='min(zoom+0.0016,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={f3}:s=1080x1920:fps={fps},format=yuv420p[v2];",
        f"[v0][v1]xfade=transition=smoothleft:duration={fade_dur:.2f}:offset={off1:.2f}[v01];",
        f"[v01][v2]xfade=transition=fade:duration={fade_dur:.2f}:offset={off2:.2f}[vbase];",
        f"[vbase]drawbox=x=0:y=0:w='iw*min(1,t/{total_dur:.2f})':h=16:color={hex_bar_color}:t=fill[vprog]"
    ]

    last_label = "vprog"
    if ass_path and os.path.exists(ass_path):
        ass_escaped = ass_path.replace("\\", "/").replace(":", "\\:")
        filter_parts.append(f";[{last_label}]ass='{ass_escaped}'[vout]")
        last_label = "vout"

    filter_complex = "".join(filter_parts)

    cmd = [
        ffmpeg_exe, "-y",
        "-loop", "1", "-t", f"{d1:.2f}", "-i", slide_paths[0],
        "-loop", "1", "-t", f"{d2:.2f}", "-i", slide_paths[1],
        "-loop", "1", "-t", f"{d3:.2f}", "-i", slide_paths[2],
        "-i", audio_path,
        "-filter_complex", filter_complex,
        "-map", f"[{last_label}]",
        "-map", "3:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        output_video
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[VIDEO-TIKTOK] Wygenerowano dynamiczne wideo ({total_dur:.1f}s): {output_video}")
    return output_video

def fetch_source_facts(url, fallback_summary):
    try:
        clean_u = sanitize_url(url)
        req = urllib.request.Request(clean_u, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=12) as res:
            page_html = res.read().decode('utf-8', errors='ignore')

        page_html = re.sub(r'<(script|style|nav|header|footer|button|aside)[^>]*>.*?</\1>', '', page_html, flags=re.DOTALL | re.IGNORECASE)
        raw_paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', page_html, flags=re.DOTALL | re.IGNORECASE)

        bad_ui_phrases = (
            "football f1", "cookie", "shareclose", "copy link",
            "share page", "read more", "sign up", "subscribe", "watch live",
            "min czytania", "komentarzy", "zaloguj się", "polityka prywatności"
        )
        paragraphs = []
        for p in raw_paragraphs:
            text = clean_html(p)
            if len(text) >= 85 and not any(bad in text.lower() for bad in bad_ui_phrases):
                if text not in paragraphs:
                    paragraphs.append(text)
            if len(paragraphs) >= 10:
                break

        if paragraphs:
            return "\n".join(paragraphs)
    except Exception as e:
        print(f"Nie udało się odczytać źródła {url}: {e}")
    return clean_html(fallback_summary)

def get_available_flash_models():
    fallback_models = ["gemini-flash-latest", "gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-2.5-pro"]
    if not GEMINI_API_KEY:
        print("UWAGA: Brak klucza GEMINI_API_KEY w zmiennych środowiskowych!")
        return []
    excluded_words = ("image", "tts", "audio", "vision", "embedding", "robotics", "computer-use", "exp")
    try:
        list_url = f"{BASE_PREFIX}generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
        req = urllib.request.Request(list_url)
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            found = []
            for m in data.get("models", []):
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                if (
                    "generateContent" in methods
                    and "gemini" in name
                    and not any(bad in name.lower() for bad in excluded_words)
                ):
                    found.append(name)
            if found:
                def model_priority(m_name):
                    if "flash-latest" in m_name:
                        return (0, m_name)
                    if "2.0-flash" in m_name and "lite" not in m_name:
                        return (1, m_name)
                    if "flash" in m_name:
                        return (2, m_name)
                    return (3, m_name)

                found.sort(key=model_priority)
                print(f"Dostępne modele tekstowe Gemini: {found[:6]}")
                return found[:6]
    except Exception as e:
        print(f"Nie udało się pobrać listy modeli Gemini: {e}")
    return fallback_models

def generate_smart_hashtags(pl_title, badge_text):
    tags = []
    league_tag = "#" + re.sub(r'[^a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]', '', badge_text or "PiłkaNożna")
    if league_tag and len(league_tag) > 2:
        tags.append(league_tag)

    club_tags_map = {
        "real madryt": "#RealMadryt", "real madrid": "#RealMadryt", "bernabeu": "#RealMadryt",
        "barcelona": "#FCBarcelona", "barca": "#FCBarcelona",
        "alaves": "#Alaves", "alavés": "#Alaves",
        "arsenal": "#Arsenal", "liverpool": "#Liverpool", "chelsea": "#Chelsea",
        "manchester united": "#ManUtd", "man utd": "#ManUtd",
        "manchester city": "#ManCity", "man city": "#ManCity",
        "bayern": "#FCBayern", "dortmund": "#BVB", "leverkusen": "#Bayer04",
        "juventus": "#Juventus", "inter": "#Inter", "milan": "#ACMilan", "napoli": "#Napoli",
        "legia": "#Legia", "lech": "#LechPoznań", "raków": "#Raków", "jagiellonia": "#Jagiellonia",
        "lewandowski": "#Lewandowski", "zieliński": "#Zieliński", "szczęsny": "#Szczęsny",
        "mourinho": "#Mourinho", "bellingham": "#Bellingham"
    }
    lower_t = (pl_title or "").lower()
    for key, tag in club_tags_map.items():
        if key in lower_t and tag not in tags:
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
            f"{clean_sum}\n\n"
            f"Co o tym sądzicie? Dajcie znać w komentarzach! 👇\n\n"
            f"{hashtags}"
        )
    return (
        f"🚨 {pl_title}\n\n"
        f"Pełne szczegóły wydarzenia znajdziecie w artykule na portalu. Co sądzicie o tej sytuacji? 👇\n\n"
        f"{hashtags}"
    )

def summarize_in_polish_with_gemini(orig_title, source_text, source_name, models_list):
    cleaned_source_text = strip_article_noise(source_text)
    if GEMINI_API_KEY and models_list:
        prompt = (
            f"Jesteś twórcą viralowych rolek piłkarskich PITCH ZONE na TikToka.\n"
            f"Na podstawie poniższego artykułu ze źródła ({source_name}) napisz konkretne podsumowanie faktów po polsku oraz scenariusz szybkiej, dynamicznej rolki z lektorem.\n\n"
            f"Wymagania:\n"
            f"1. Wyciągnij najważniejsze detale: nazwiska piłkarzy i trenerów, nazwy klubów, dokładny powód (np. jaka kontuzja, na ile wypada, jaki wynik, co dokładnie powiedział trener).\n"
            f"2. Całość MUSI być w 100% po polsku.\n"
            f"3. Zwróć odpowiedź WYŁĄCZNIE jako czysty obiekt JSON z dziesięcioma polami:\n"
            f'- "title": dynamiczny nagłówek na stronę po polsku (max 75 znaków)\n'
            f'- "summary": pełne 1-2 zdania po polsku z głównym faktem (max 150 znaków)\n'
            f'- "paragraphs": lista 3 konkretnych akapitów po polsku opisujących szczegóły wydarzenia\n'
            f'- "carousel_hook": krótki, mocny nagłówek na 1. ekran wideo (max 55 znaków — wzbudzający ciekawość)\n'
            f'- "carousel_facts": lista 3 krótkich, konkretnych punktów-faktów na 2. ekran wideo (każdy punkt max 110 znaków)\n'
            f'- "carousel_question": angażujące pytanie do kibiców na 3. ekran wideo (max 90 znaków)\n'
            f'- "voiceover_script": energetyczny tekst w stylu TikToka do przeczytania w 11-14 sekund (ok. 34-44 słowa, krótkie dynamiczne zdania bez hashtagów, emotikonów i skrótów, zakończone krótkim pytaniem pod komentarze)\n'
            f'- "social_post": gotowy wpis na X/TikTok po polsku (max 230 znaków) — 2 konkretne zdania + krótkie pytanie + 4 trafne hashtagi (zawsze dodaj #PitchZone)\n'
            f'- "people": lista do 3 pełnych imion i nazwisk głównych piłkarzy lub trenerów z artykułu w pisowni angielskiej\n'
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
                    with urllib.request.urlopen(req, timeout=30) as res:
                        data = json.loads(res.read().decode('utf-8'))
                        raw_reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                        raw_reply = re.sub(r'^```json\s*|\s*```$', '', raw_reply, flags=re.IGNORECASE).strip()
                        parsed = json.loads(raw_reply)

                        pl_title = strip_article_noise(parsed.get("title", ""))
                        pl_summary = strip_article_noise(parsed.get("summary", ""))
                        paragraphs = [strip_article_noise(p) for p in parsed.get("paragraphs", []) if strip_article_noise(p)]
                        carousel_hook = strip_article_noise(parsed.get("carousel_hook", "")) or pl_title
                        carousel_facts = [strip_article_noise(f) for f in parsed.get("carousel_facts", []) if strip_article_noise(f)]
                        carousel_question = strip_article_noise(parsed.get("carousel_question", ""))
                        voiceover_script = strip_article_noise(parsed.get("voiceover_script", ""))
                        social_post = (parsed.get("social_post") or "").strip()
                        people_list = parsed.get("people", [])
                        if isinstance(people_list, str):
                            people_list = [people_list] if people_list else []
                        topic_name = parsed.get("topic", "")

                        if pl_title and pl_summary and not looks_english(pl_title) and not looks_english(pl_summary):
                            html_body = "".join(f"<p>{p}</p>" for p in paragraphs) if paragraphs else f"<p>{pl_summary}</p>"
                            if len(carousel_facts) < 3:
                                carousel_facts = (paragraphs + [pl_summary])[:3]
                            if not voiceover_script:
                                voiceover_script = f"{carousel_hook}. {' '.join(carousel_facts[:2])} {carousel_question}"
                            print(f"SUKCES Gemini ({model_name}): {pl_title}")
                            return (
                                pl_title, pl_summary, html_body, social_post,
                                people_list, topic_name, carousel_hook, carousel_facts, carousel_question, voiceover_script
                            )
                except urllib.error.HTTPError as he:
                    print(f"Błąd HTTP Gemini ({model_name}): {he.code}")
                    if he.code in (429, 503) and attempt == 0:
                        time.sleep(6)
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

    pl_full = strip_article_noise(fallback_translate_to_pl(cleaned_source_text[:1400]))
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', pl_full) if len(s.strip()) > 20]
    pl_summary = fit_summary_cleanly(" ".join(sentences[:2]), max_chars=155) if sentences else fit_summary_cleanly(pl_full, max_chars=155)
    html_body = "".join(f"<p>{s}</p>" for s in sentences[:5]) or f"<p>{pl_full}</p>"
    fallback_facts = [fit_summary_cleanly(s, max_chars=110) for s in sentences[:3]]
    fallback_q = "Co sądzicie o tej sytuacji? Piszcie w komentarzach!"
    fallback_vo = f"{pl_title}. {pl_summary} {fallback_q}"

    entities = extract_english_entities(f"{orig_title} {pl_title}")
    guess_topic = entities[1] if len(entities) > 1 else (entities[0] if entities else "")
    return (
        pl_title, pl_summary, html_body, "",
        entities[:3], guess_topic, pl_title, fallback_facts, fallback_q, fallback_vo
    )

def send_to_discord_with_video(title, summary, portal_link, source, video_path, cover_slide_path=None, social_post=""):
    if not WEBHOOK_URL or "TUTAJ_WKLEJ" in WEBHOOK_URL:
        print("BŁĄD DISCORD: Brak poprawnego adresu DISCORD_WEBHOOK w Secrets!")
        return

    ready_social = (social_post or "").strip()
    if "#pitchzone" not in ready_social.lower():
        ready_social = f"{ready_social}\n\n#PitchZone #PiłkaNożna".strip()

    tiktok_social = re.sub(r'https?://\S+', '', ready_social).strip()
    tiktok_social = f"{tiktok_social}\n\n📲 Cały artykuł i tabele na PITCHZONE.PL (link w bio)"

    content_text = (
        f"🚨 **NOWY NEWS PIŁKARSKI Z LEKTOREM ({source})**\n\n"
        f"🔗 Link do artykułu: {portal_link}\n\n"
        f"🐦 **Gotowy wpis na X (z linkiem):**\n"
        f"```\n{ready_social}\n\n🔗 {portal_link}\n```\n"
        f"🎬 **Gotowy opis na TikTok / Reels / Shorts (bez linku — pod zasięgi):**\n"
        f"```\n{tiktok_social}\n```"
    )

    if len(content_text) > 1950:
        content_text = content_text[:1940] + "\n```"

    attachments = []
    if video_path and os.path.exists(video_path):
        with open(video_path, "rb") as f:
            attachments.append(("file1", "pitchzone_lektor.mp4", "video/mp4", f.read()))
    if cover_slide_path and os.path.exists(cover_slide_path):
        with open(cover_slide_path, "rb") as f:
            attachments.append(("file2", "pitchzone_okladka.png", "image/png", f.read()))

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
                print(f"SUKCES Discord (wideo z lektorem): HTTP {resp.status}")
                return
        except urllib.error.HTTPError as he:
            err_body = he.read().decode("utf-8", errors="ignore")
            print(f"Błąd HTTP wysyłki wideo na Discord ({he.code}): {err_body}")
        except Exception as e:
            print(f"Błąd wysyłki wideo na Discord: {e}")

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

    api_url = f"{BASE_PREFIX}[api.github.com/repos/](https://api.github.com/repos/){GITHUB_REPO}/contents/{GITHUB_FILE_PATH}"
    headers = {
        "Authorization": f"token {GH_TOKEN}",
        "Accept": "application/vnd.github.v3+json",
        "User-Agent": "PitchZone-Bot"
    }

    try:
        req = urllib.request.Request(api_url, headers=headers)
        with urllib.request.urlopen(req) as res:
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
        urllib.request.urlopen(put_req)
    except Exception as e:
        print(f"Błąd zapisu news.json na GitHub: {e}")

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

                    if link not in sent_links:
                        if not is_football_article(orig_title, rss_summary):
                            sent_links.add(link)
                            continue

                        if is_duplicate_topic(orig_title, known_titles):
                            print(f"[DUPLIKAT-WSTĘPNY] Pominięto powtórzony temat: {orig_title}")
                            sent_links.add(link)
                            continue

                        if new_sent_count > 0:
                            time.sleep(3)

                        source_context = fetch_source_facts(link, rss_summary)
                        (
                            pl_title, pl_summary, pl_html_body, social_post,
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

                        legal_img_url, legal_img_credit = get_legal_article_image(
                            people_list, topic_name, orig_title=orig_title, pl_title=pl_title, index=new_sent_count
                        )
                        cat_code, badge_text, badge_color = detect_category(
                            orig_title + " " + pl_title, pl_html_body, default_cat=default_cat
                        )

                        if not social_post or "min czytania" in social_post.lower():
                            social_post = build_clean_social_post(pl_title, pl_summary, badge_text)

                        slide_paths = []
                        video_path = None
                        try:
                            slide_paths = generate_vertical_slides(
                                legal_img_url, legal_img_credit, source, badge_text, cat_code,
                                carousel_hook, carousel_facts, carousel_question
                            )
                            video_path = generate_voiced_video(slide_paths, voiceover_script, cat_code=cat_code)
                        except Exception as ge:
                            print(f"Błąd generowania wideo z lektorem: {ge}")

                        portal_direct_link = f"{SITE_URL}/?news={create_article_slug(pl_title)}"
                        cover_path = slide_paths[0] if slide_paths else None
                        send_to_discord_with_video(
                            pl_title, pl_summary, portal_direct_link, source,
                            video_path=video_path, cover_slide_path=cover_path, social_post=social_post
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
                            "img": legal_img_url,
                            "imgCredit": legal_img_credit,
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
