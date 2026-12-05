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
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance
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
PEXELS_API_KEY = os.environ.get("PEXELS_API_KEY", "").strip()

VOICE_NAME = "pl-PL-MarekNeural"
VOICE_RATE = "+15%"
VOICE_PITCH = "+6Hz"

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

def get_github_contents_api_url():
    clean_repo = sanitize_url(GITHUB_REPO)
    clean_repo = re.sub(r'^https?://(api\.)?github\.com/(repos/)?', '', clean_repo).strip("/")
    clean_path = GITHUB_FILE_PATH.strip("/")
    return f"https://api.github.com/repos/{clean_repo}/contents/{clean_path}"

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

# ================= SILNIK ZDJĘĆ (OG:IMAGE Z ARTYKUŁU DO TIKTOKA + WIKIMEDIA NA WWW) =================
def is_valid_photo_url(url):
    if not url:
        return False
    lower = url.lower()
    bad_tokens = [
        "flag", "logo", "crest", "kit_", "icon", "map", "diagram",
        "signature", "trophy", "cartoon", "caricature", "drawing",
        "stadium_plan", "lineup", "formation", ".svg", ".gif",
        "award", "medal", "jersey", "shirt", "boots", "ball_only",
        "cropped", "headshot", "passport", "mugshot", "coat_of_arms"
    ]
    if any(bad in lower for bad in bad_tokens):
        return False
    return any(ext in lower for ext in [".jpg", ".jpeg", ".png", ".webp"])

def _score_commons_candidate(title, meta_date, width, height, club_hint=""):
    score = 0
    combined = f"{title} {meta_date}".lower()

    if "2026" in combined:
        score += 140
    elif "2025" in combined:
        score += 120
    elif "2024" in combined:
        score += 95
    elif "2023" in combined:
        score += 30

    if OLD_YEARS_PATTERN.search(combined):
        score -= 120

    action_words = ["vs", "match", "playing", "goal", "celebrat", "action", "stadium", "arena", "champions", "league", "cup", "final"]
    if any(aw in combined for aw in action_words):
        score += 55

    boring_words = ["press_conference", "interview", "signing", "presentation", "training", "bench", "portrait"]
    if any(bw in combined for bw in boring_words):
        score -= 35

    if club_hint and len(club_hint.strip()) > 2:
        club_words = [w.lower() for w in club_hint.split() if len(w) > 3]
        if any(cw in combined for cw in club_words):
            score += 55

    if width and width >= 1100:
        score += 30
    elif width and width < 750:
        score -= 40

    if height and width:
        ratio = height / max(1, width)
        if ratio >= 1.1:
            score += 45
        elif ratio >= 0.75:
            score += 20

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
        "gsrlimit": "20",
        "prop": "imageinfo",
        "iiprop": "url|size|extmetadata",
        "iiurlwidth": "1400"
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
                if width and width < 650:
                    continue

                meta = info.get("extmetadata", {})
                date_val = clean_html(meta.get("DateTimeOriginal", {}).get("value", ""))
                score = _score_commons_candidate(page_title, date_val, width, height, club_hint=club_hint)

                license_name = meta.get("LicenseShortName", {}).get("value", "CC BY-SA")
                artist_raw = meta.get("Artist", {}).get("value", "Wikimedia Commons")
                artist_clean = clean_html(artist_raw)[:38].strip() or "Wikimedia Commons"
                candidates.append((score, thumb_url, f"Fot. {artist_clean} ({license_name})"))

            if candidates:
                candidates.sort(key=lambda x: x[0], reverse=True)
                best_score, best_url, best_credit = candidates[0]
                if not prefer_recent or best_score >= 30:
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
        "pithumbsize": "1400",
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
                print(f"[FOTO-WWW-AKTUALNE] Znaleziono świeże zdjęcie ({rq})")
                return img, credit

        img, credit = fetch_wikimedia_commons_image(f"{person} football match", club_hint=club_clean, prefer_recent=False)
        if img:
            print(f"[FOTO-WWW-MECZOWE] Znaleziono zdjęcie dla: {person}")
            return img, credit

        for q in (f"{person} footballer", f"{person} football manager", person):
            img, credit = fetch_wikipedia_main_image(q, lang="en", require_football_context=True)
            if img:
                print(f"[FOTO-WWW-WIKI] Znaleziono zdjęcie piłkarskie dla: {person}")
                return img, credit

    stadium_name = find_club_stadium_from_text(f"{orig_title} {pl_title} {club_clean}")
    if stadium_name:
        img, credit = fetch_wikimedia_commons_image(f"{stadium_name} match", prefer_recent=False)
        if img:
            print(f"[FOTO-WWW-STADION] Dopasowano stadion: {stadium_name}")
            return img, credit

    fallback_url = FALLBACK_IMAGES[index % len(FALLBACK_IMAGES)]
    return fallback_url, "Unsplash (CC0)"

# ================= GENERATOR VIRALOWEGO WIDEO 5-SCENOWEGO TIKTOK + LEKTOR =================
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
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8",
    }
    req = urllib.request.Request(clean_u, headers=headers)
    with urllib.request.urlopen(req, timeout=14) as res:
        img = Image.open(io.BytesIO(res.read())).convert("RGBA")
        if img.width < 420 or img.height < 260:
            raise ValueError(f"Zbyt mała rozdzielczość obrazu ({img.width}x{img.height})")
        return img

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
    rgb = ImageEnhance.Contrast(rgb).enhance(1.13)
    rgb = ImageEnhance.Color(rgb).enhance(1.15)
    rgb = ImageEnhance.Sharpness(rgb).enhance(1.20)
    return rgb.convert("RGBA")

def _prepare_base_photo(img_url, img_credit, backup_url=None, backup_credit="Unsplash (CC0)", W=1080, H=1920):
    bg = None
    actual_credit = img_credit or "Unsplash (CC0)"
    attempts = [(img_url, actual_credit)]
    if backup_url and backup_url != img_url:
        attempts.append((backup_url, backup_credit))
    attempts.append((FALLBACK_IMAGES[0], "Unsplash (CC0)"))

    for candidate_url, candidate_credit in attempts:
        if not candidate_url:
            continue
        try:
            bg = download_image_rgba(candidate_url)
            actual_credit = candidate_credit
            break
        except Exception as e:
            print(f"Próba pobrania tła ({candidate_url}) nieudana: {e}")

    if not bg:
        return Image.new("RGBA", (W, H), (14, 16, 28, 255)), actual_credit

    bg = _enhance_sports_photo(bg)
    bg_ratio = bg.width / max(1, bg.height)

    if bg_ratio > 1.22:
        fill_h = H
        fill_w = int(fill_h * bg_ratio)
        blurred_bg = bg.resize((fill_w, fill_h), Image.Resampling.LANCZOS)
        left_b = max(0, (fill_w - W) // 2)
        blurred_bg = blurred_bg.crop((left_b, 0, left_b + W, H)).filter(ImageFilter.GaussianBlur(radius=24))
        blurred_bg = Image.alpha_composite(blurred_bg, Image.new("RGBA", (W, H), (8, 10, 18, 135)))

        fg_w = W
        fg_h = int(fg_w / bg_ratio)
        fg = bg.resize((fg_w, fg_h), Image.Resampling.LANCZOS)

        paste_y = 148
        blurred_bg.paste(fg, (0, paste_y))

        fade_mask = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d_mask = ImageDraw.Draw(fade_mask)
        for dy in range(55):
            alpha = int(215 * (1 - dy / 55))
            d_mask.line([(0, paste_y + dy), (W, paste_y + dy)], fill=(8, 10, 18, alpha))
        bottom_edge = paste_y + fg_h
        for dy in range(115):
            alpha = int(248 * (dy / 115))
            if bottom_edge - 115 + dy < H:
                d_mask.line([(0, bottom_edge - 115 + dy), (W, bottom_edge - 115 + dy)], fill=(8, 10, 18, alpha))

        final_canvas = Image.alpha_composite(blurred_bg, fade_mask)
        return final_canvas, actual_credit

    target_ratio = W / H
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
    return bg, actual_credit

def _draw_header_and_dots(canvas, draw, badge_rgb, slide_idx, total_slides=5):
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

    dot_r = 7
    gap = 12
    total_w = total_slides * (dot_r * 2) + (total_slides - 1) * gap
    start_x = W - 64 - total_w
    cy = 82
    for i in range(total_slides):
        cx = start_x + i * (dot_r * 2 + gap) + dot_r
        color = (*badge_rgb, 255) if i == slide_idx else (255, 255, 255, 95)
        draw.ellipse([(cx - dot_r, cy - dot_r), (cx + dot_r, cy + dot_r)], fill=color)

def generate_vertical_slides(img_url, img_credit, source_name, badge_text, cat_code, hook_title, facts_list, question_text, backup_url=None, backup_credit="Unsplash (CC0)"):
    W, H = 1080, 1920
    badge_rgb = CATEGORY_META.get(cat_code, CATEGORY_META["PL"])[2]
    badge_label = (badge_text or "NEWS").upper()
    base_bg, actual_credit = _prepare_base_photo(
        img_url, img_credit, backup_url=backup_url, backup_credit=backup_credit, W=W, H=H
    )

    output_paths = []

    # ==================== SLAJD 1: VIRAL HOOK ====================
    s1 = base_bg.copy()
    ov1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d_ov1 = ImageDraw.Draw(ov1)
    for y in range(280):
        d_ov1.line([(0, y), (W, y)], fill=(6, 6, 10, int(215 * (1 - y / 280))))
    for y in range(620, H):
        ratio = min(1.0, (y - 620) / 760)
        d_ov1.line([(0, y), (W, y)], fill=(8, 8, 12, int(252 * (ratio ** 1.2))))
    s1 = Image.alpha_composite(s1, ov1)
    d1 = ImageDraw.Draw(s1)

    _draw_header_and_dots(s1, d1, badge_rgb, slide_idx=0, total_slides=5)

    font_hook = load_font_safe(70, bold=True)
    wrapped_hook = textwrap.wrap(hook_title.upper(), width=19)[:4]
    hook_h = len(wrapped_hook) * 86
    hook_bottom = H - 510
    hook_top = hook_bottom - hook_h
    badge_top = hook_top - 84

    font_badge = load_font_safe(26, bold=True)
    pilne_txt = "⚡ PILNE"
    p_box = d1.textbbox((0, 0), pilne_txt, font=font_badge)
    p_w = (p_box[2] - p_box[0]) + 40
    d1.rounded_rectangle([(64, badge_top), (64 + p_w, badge_top + 54)], radius=14, fill=(220, 38, 38, 255))
    d1.text((84, badge_top + 12), pilne_txt, font=font_badge, fill=(255, 255, 255, 255))

    b_box = d1.textbbox((0, 0), badge_label, font=font_badge)
    b_w = (b_box[2] - b_box[0]) + 42
    d1.rounded_rectangle([(64 + p_w + 16, badge_top), (64 + p_w + 16 + b_w, badge_top + 54)], radius=14, fill=(*badge_rgb, 255))
    d1.text((85 + p_w + 16, badge_top + 12), badge_label, font=font_badge, fill=(255, 255, 255, 255))

    d1.rectangle([(64, hook_top + 8), (76, hook_top + hook_h - 8)], fill=(255, 230, 0, 255))
    curr_y = hook_top
    for line in wrapped_hook:
        d1.text((100, curr_y + 4), line, font=font_hook, fill=(0, 0, 0, 220))
        d1.text((98, curr_y), line, font=font_hook, fill=(255, 255, 255, 255))
        curr_y += 86

    credit_short = (actual_credit or source_name)[:36]
    rf_font = load_font_safe(18, bold=False)
    d1.text((64, hook_bottom + 24), f"Źródło: {source_name}  •  Foto: {credit_short}", font=rf_font, fill=(185, 185, 200, 225))

    p1 = "slajd_1_hook.png"
    s1.convert("RGB").save(p1, "PNG", optimize=True)
    output_paths.append(p1)

    # ==================== SLAJDY 2, 3, 4: POJEDYNCZE KARTY FAKTÓW ====================
    clean_facts = [strip_article_noise(f) for f in (facts_list or []) if strip_article_noise(f)][:3]
    while len(clean_facts) < 3:
        clean_facts.append("Pełne kulisy oraz statystyki znajdziesz bezpośrednio na portalu PITCHZONE.PL.")

    fact_labels = ["KLUCZOWY FAKT", "SZCZEGÓŁY SPRAWY", "CO DALEJ?"]

    for idx, fact_text in enumerate(clean_facts):
        sf = base_bg.copy().filter(ImageFilter.GaussianBlur(radius=14 + idx * 2))
        dark_ov = Image.new("RGBA", (W, H), (10, 11, 18, 218))
        sf = Image.alpha_composite(sf, dark_ov)
        df = ImageDraw.Draw(sf)

        _draw_header_and_dots(sf, df, badge_rgb, slide_idx=idx + 1, total_slides=5)

        card_top = 240
        card_bottom = 1260
        df.rounded_rectangle(
            [(64, card_top), (W - 64, card_bottom)],
            radius=34,
            fill=(18, 20, 32, 248),
            outline=(*badge_rgb, 240),
            width=4
        )

        step_txt = f"0{idx + 1} / 03"
        f_step = load_font_safe(30, bold=True)
        sw = df.textbbox((0, 0), step_txt, font=f_step)[2]
        df.rounded_rectangle([(104, card_top + 48), (104 + sw + 48, card_top + 108)], radius=16, fill=(*badge_rgb, 255))
        df.text((128, card_top + 61), step_txt, font=f_step, fill=(255, 255, 255, 255))

        df.text((104 + sw + 70, card_top + 64), fact_labels[idx], font=load_font_safe(26, bold=True), fill=(255, 230, 0, 255))

        f_big = load_font_safe(52, bold=True)
        wrapped_big = textwrap.wrap(fact_text, width=23)[:8]
        block_h = len(wrapped_big) * 68
        ty = card_top + 155 + max(0, (720 - block_h) // 2)

        for line in wrapped_big:
            df.text((104, ty), line, font=f_big, fill=(255, 255, 255, 255))
            ty += 68

        df.line([(104, card_bottom - 95), (W - 104, card_bottom - 95)], fill=(255, 255, 255, 40), width=2)
        df.text((104, card_bottom - 68), f"PITCHZONE.PL  •  {badge_label}", font=load_font_safe(24, bold=True), fill=(180, 185, 205, 235))

        pf = f"slajd_{idx + 2}_fakt.png"
        sf.convert("RGB").save(pf, "PNG", optimize=True)
        output_paths.append(pf)

    # ==================== SLAJD 5: PYTANIE DO KIBICÓW + CTA ====================
    s5 = base_bg.copy().filter(ImageFilter.GaussianBlur(radius=18))
    dark_layer5 = Image.new("RGBA", (W, H), (8, 9, 15, 234))
    s5 = Image.alpha_composite(s5, dark_layer5)
    d5 = ImageDraw.Draw(s5)

    _draw_header_and_dots(s5, d5, badge_rgb, slide_idx=4, total_slides=5)

    box_top = 215
    box_bottom = 1090
    d5.rounded_rectangle(
        [(64, box_top), (W - 64, box_bottom)],
        radius=34,
        fill=(18, 20, 32, 248),
        outline=(255, 230, 0, 240),
        width=4
    )

    tag_txt = "🔥 WERDYKT KIBICÓW"
    f_tag = load_font_safe(28, bold=True)
    tw = d5.textbbox((0, 0), tag_txt, font=f_tag)[2]
    d5.rounded_rectangle([((W - tw - 64) // 2, box_top + 48), ((W + tw + 64) // 2, box_top + 108)], radius=16, fill=(220, 38, 38, 255))
    d5.text(((W - tw) // 2, box_top + 62), tag_txt, font=f_tag, fill=(255, 255, 255, 255))

    q_clean = strip_article_noise(question_text) or "Kto ma tu rację? Napisz swoje zdanie w komentarzu!"
    f_q = load_font_safe(58, bold=True)
    wrapped_q = textwrap.wrap(q_clean, width=20)[:6]
    q_total_h = len(wrapped_q) * 74
    qy = box_top + 145 + max(0, (560 - q_total_h) // 2)

    for line in wrapped_q:
        lw = d5.textbbox((0, 0), line, font=f_q)[2]
        d5.text(((W - lw) // 2, qy), line, font=f_q, fill=(255, 255, 255, 255))
        qy += 74

    d5.line([(130, box_bottom - 115), (W - 130, box_bottom - 115)], fill=(255, 255, 255, 45), width=2)
    sub_q = "Napisz w komentarzu 👇  •  Obserwuj po więcej!"
    f_subq = load_font_safe(28, bold=True)
    sqw = d5.textbbox((0, 0), sub_q, font=f_subq)[2]
    d5.text(((W - sqw) // 2, box_bottom - 84), sub_q, font=f_subq, fill=(255, 230, 0, 255))

    cta_top = 1130
    cta_bottom = 1310
    d5.rounded_rectangle([(64, cta_top), (W - 64, cta_bottom)], radius=26, fill=(*badge_rgb, 255))
    cta_main = "Pełny artykuł i tabele na PITCHZONE.PL"
    f_ctam = load_font_safe(34, bold=True)
    cmw = d5.textbbox((0, 0), cta_main, font=f_ctam)[2]
    d5.text(((W - cmw) // 2, cta_top + 36), cta_main, font=f_ctam, fill=(255, 255, 255, 255))

    cta_sub = "Link w bio • Najświeższe newsy ze świata piłki"
    f_ctas = load_font_safe(25, bold=False)
    csw = d5.textbbox((0, 0), cta_sub, font=f_ctas)[2]
    d5.text(((W - csw) // 2, cta_top + 96), cta_sub, font=f_ctas, fill=(245, 245, 255, 255))

    p5 = "slajd_5_dyskusja.png"
    s5.convert("RGB").save(p5, "PNG", optimize=True)
    output_paths.append(p5)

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
    words = [w.strip() for w in script_text.split() if w.strip()]
    if not words:
        return None

    chunks = []
    curr = []
    for w in words:
        curr.append(w)
        if len(curr) >= 3 or (len(curr) >= 2 and w[-1] in ".!?,;:"):
            chunks.append(curr)
            curr = []
    if curr:
        chunks.append(curr)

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
        "Style: TikTokPop,DejaVu Sans,80,&H0000E6FF,&H00FFFFFF,&H00000000,&H96000000,"
        "-1,0,0,0,100,100,1.5,0,1,8,4,2,70,70,290,1\n\n"
        "[Events]\n"
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    total_chars = sum(len(" ".join(c)) for c in chunks) or 1
    usable_dur = max(2.0, total_duration - 0.25)
    curr_t = 0.04
    events = []

    for idx, word_list in enumerate(chunks, start=1):
        raw_str = " ".join(word_list).upper()
        seg_dur = max(0.50, usable_dur * (len(raw_str) / total_chars))
        end_t = min(total_duration, curr_t + seg_dur)
        if idx == len(chunks):
            end_t = max(end_t, total_duration - 0.04)

        upper_words = [w.upper() for w in word_list]
        if len(upper_words) >= 2:
            styled_text = " ".join(upper_words[:-1]) + r" {\c&H00FFFFFF&}" + upper_words[-1] + r"{\c&H0000E6FF&}"
        else:
            styled_text = upper_words[0]

        pop_tag = r"{\fscx90\fscy90\t(0,85,\fscx104\fscy104)\t(85,160,\fscx100\fscy100)}"
        events.append(
            f"Dialogue: 0,{_format_ass_timestamp(curr_t)},{_format_ass_timestamp(end_t)},TikTokPop,,0,0,0,,{pop_tag}{styled_text}"
        )
        curr_t = end_t

    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header + "\n".join(events) + "\n")

    return ass_path

def _prepare_tts_pronunciation(text):
    """Poprawia wymowę angielskich słów i skrótów przez polskiego lektora TTS."""
    s = re.sub(r'[🚨👇🔊→•|#*`⚡🔥]', '', text or "")
    s = re.sub(r'https?://\S+', '', s)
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

def _synthesize_elevenlabs_tts(script_text, audio_path="lektor.mp3"):
    if not ELEVENLABS_API_KEY:
        return False
    voice_id = "TX3LPaxmHKxFdv7VOQHJ"
    url = f"{BASE_PREFIX}api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    payload = json.dumps({
        "text": script_text,
        "model_id": "eleven_multilingual_v2",
        "voice_settings": {"stability": 0.40, "similarity_boost": 0.78, "style": 0.50}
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
    if not slide_paths or len(slide_paths) < 5:
        return None

    display_script = re.sub(r'[🚨👇🔊→•|#*`⚡🔥]', '', voiceover_script or "")
    display_script = re.sub(r'https?://\S+', '', display_script)
    display_script = re.sub(r'\s+', ' ', display_script).strip()
    if len(display_script) < 25:
        display_script = "W piłkarskim świecie znów zawrzało! Zobacz szczegóły tej sytuacji i napisz w komentarzu, kto ma tu rację!"

    spoken_script = _prepare_tts_pronunciation(display_script)

    if not _synthesize_elevenlabs_tts(spoken_script, audio_path=audio_path):
        asyncio.run(_synthesize_polish_tts_async(spoken_script, audio_path=audio_path))

    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

    probe = subprocess.run([ffmpeg_exe, "-i", audio_path], stderr=subprocess.PIPE, text=True)
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+\.\d+)", probe.stderr or "")
    if m:
        audio_dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    else:
        audio_dur = 11.5

    total_dur = max(9.5, audio_dur + 0.40)
    fade_dur = 0.28

    weights = [0.22, 0.19, 0.19, 0.19, 0.21]
    durations = [max(1.9, total_dur * w + fade_dur) for w in weights]

    fps = 30
    frames = [int(d * fps) for d in durations]

    ass_path = _build_tiktok_ass_captions(display_script, total_dur, ass_path="napisy.ass")

    badge_rgb = CATEGORY_META.get(cat_code, CATEGORY_META["PL"])[2]
    hex_bar_color = f"0x{badge_rgb[0]:02x}{badge_rgb[1]:02x}{badge_rgb[2]:02x}"

    zoom_exprs = [
        f"[0:v]scale=2160:3840,zoompan=z='min(zoom+0.0024,1.20)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames[0]}:s=1080x1920:fps={fps},format=yuv420p[v0];",
        f"[1:v]scale=2160:3840,zoompan=z='min(zoom+0.0014,1.12)':x='iw/2-(iw/zoom/2)+sin(on/18)*18':y='ih/2-(ih/zoom/2)':d={frames[1]}:s=1080x1920:fps={fps},format=yuv420p[v1];",
        f"[2:v]scale=2160:3840,zoompan=z='min(zoom+0.0014,1.12)':x='iw/2-(iw/zoom/2)-sin(on/18)*18':y='ih/2-(ih/zoom/2)':d={frames[2]}:s=1080x1920:fps={fps},format=yuv420p[v2];",
        f"[3:v]scale=2160:3840,zoompan=z='min(zoom+0.0014,1.12)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)+sin(on/18)*14':d={frames[3]}:s=1080x1920:fps={fps},format=yuv420p[v3];",
        f"[4:v]scale=2160:3840,zoompan=z='min(zoom+0.0020,1.18)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames[4]}:s=1080x1920:fps={fps},format=yuv420p[v4];",
    ]

    off1 = max(0.8, durations[0] - fade_dur)
    off2 = max(1.6, off1 + durations[1] - fade_dur)
    off3 = max(2.4, off2 + durations[2] - fade_dur)
    off4 = max(3.2, off3 + durations[3] - fade_dur)

    transitions = [
        f"[v0][v1]xfade=transition=smoothleft:duration={fade_dur:.2f}:offset={off1:.2f}[vt1];",
        f"[vt1][v2]xfade=transition=wiperight:duration={fade_dur:.2f}:offset={off2:.2f}[vt2];",
        f"[vt2][v3]xfade=transition=smoothleft:duration={fade_dur:.2f}:offset={off3:.2f}[vt3];",
        f"[vt3][v4]xfade=transition=slideup:duration={fade_dur:.2f}:offset={off4:.2f}[vbase];",
        f"[vbase]drawbox=x=0:y=0:w='iw*min(1,t/{total_dur:.2f})':h=16:color={hex_bar_color}:t=fill[vprog]"
    ]

    filter_parts = zoom_exprs + transitions
    last_label = "vprog"

    if ass_path and os.path.exists(ass_path):
        ass_escaped = ass_path.replace("\\", "/").replace(":", "\\:")
        filter_parts.append(f";[{last_label}]ass='{ass_escaped}'[vout]")
        last_label = "vout"

    has_bg_music = os.path.exists(BG_MUSIC_PATH)
    if has_bg_music:
        filter_parts.append(";[5:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[6:a]volume=0.12[bgm];[voice][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]")
        audio_map = "[aout]"
    else:
        filter_parts.append(";[5:a]loudnorm=I=-16:TP=-1.5:LRA=11[aout]")
        audio_map = "[aout]"

    filter_complex = "".join(filter_parts)

    cmd = [
        ffmpeg_exe, "-y",
        "-loop", "1", "-t", f"{durations[0]:.2f}", "-i", slide_paths[0],
        "-loop", "1", "-t", f"{durations[1]:.2f}", "-i", slide_paths[1],
        "-loop", "1", "-t", f"{durations[2]:.2f}", "-i", slide_paths[2],
        "-loop", "1", "-t", f"{durations[3]:.2f}", "-i", slide_paths[3],
        "-loop", "1", "-t", f"{durations[4]:.2f}", "-i", slide_paths[4],
        "-i", audio_path,
    ]
    if has_bg_music:
        cmd.extend(["-stream_loop", "-1", "-i", BG_MUSIC_PATH])

    cmd.extend([
        "-filter_complex", filter_complex,
        "-map", f"[{last_label}]",
        "-map", audio_map,
        "-c:v", "libx264", "-preset", "fast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        output_video
    ])

    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[VIDEO-VIRAL-5SCEN] Wygenerowano dynamiczne wideo ({total_dur:.1f}s): {output_video}")
    return output_video

def fetch_source_facts_and_og_image(url, fallback_summary):
    og_img = None
    try:
        clean_u = sanitize_url(url)
        req = urllib.request.Request(clean_u, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36'
        })
        with urllib.request.urlopen(req, timeout=12) as res:
            page_html = res.read().decode('utf-8', errors='ignore')

        og_patterns = [
            r'<meta[^>]+(?:property|name)=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']og:image["\']',
            r'<meta[^>]+(?:property|name)=["\']twitter:image["\'][^>]+content=["\']([^"\']+)["\']',
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property|name)=["\']twitter:image["\']',
        ]
        for pat in og_patterns:
            m = re.search(pat, page_html, flags=re.IGNORECASE)
            if m:
                candidate = sanitize_url(html.unescape(m.group(1)))
                bad_og = ("logo", "default", "placeholder", "icon", "avatar", "brand", "bbc_sport", "site-icon")
                if candidate.startswith("http") and not any(b in candidate.lower() for b in bad_og):
                    og_img = candidate
                    print(f"[FOTO-NEWS-OG] Znaleziono oryginalne zdjęcie artykułu: {og_img[:75]}...")
                    break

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
            return "\n".join(paragraphs), og_img
    except Exception as e:
        print(f"Nie udało się odczytać źródła {url}: {e}")
    return clean_html(fallback_summary), og_img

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
            f"Jesteś topowym polskim twórcą rolek piłkarskich na TikToka (styl kanałów z milionowymi zasięgami — żywy, mówiony, emocjonalny, bez redakcyjnego drętwego języka).\n"
            f"Na podstawie artykułu ze źródła ({source_name}) przygotuj materiały na portal oraz scenariusz dla lektora.\n\n"
            f"JAK MA BRZMIEĆ 'voiceover_script' (KLUCZOWE!):\n"
            f"- Pisz dokładnie tak, jak mówi charyzmatyczny prowadzący na TikToku — krótkimi, mocnymi zdaniami, z naturalnymi pauzami (przecinki, kropki, wykrzykniki).\n"
            f"- ZAKAZ drętwych zwrotów typu: 'Jak informują media', 'Według doniesień', 'W dniu dzisiejszym', 'Warto zaznaczyć'.\n"
            f"- Struktura 4 kroków (łącznie 36–46 słów, ok. 12–14 sekund mówienia):\n"
            f"  1) HOOK (max 6 słów — uderzenie od 1. sekundy!): np. 'W szatni aż kipi po tym meczu!' lub 'Nikt nie spodziewał się takiego ruchu!'\n"
            f"  2) KONKRET (2 krótkie zdania z nazwiskami, liczbami i faktem z artykułu).\n"
            f"  3) STAWKA (1 krótkie zdanie, co to zmienia w tabeli, transferze lub szatni).\n"
            f"  4) PROWOKACJA (bezpośrednie pytanie do widza na koniec, które wymusza komentarz): np. 'Dobra decyzja czy totalny strzał w kolano? Daj znać w komentarzu!'\n\n"
            f"PRZYKŁAD IDEALNEGO 'voiceover_script':\n"
            f"\"To może całkowicie wywrócić walkę o tytuł! Trener podjął szokującą decyzję i odstawił największą gwiazdę tuż przed hitem kolejki. W klubie wrze, a kibice są podzieleni na dwa obozy. Słuszny ruch czy ogromny błąd? Napisz w komentarzu!\"\n\n"
            f"Zwróć odpowiedź WYŁĄCZNIE jako czysty obiekt JSON z jedenastoma polami:\n"
            f'- "title": konkretny nagłówek na stronę www po polsku (max 75 znaków)\n'
            f'- "summary": pełne 1-2 zdania po polsku z głównym faktem (max 150 znaków)\n'
            f'- "paragraphs": lista 3 konkretnych akapitów po polsku opisujących szczegóły wydarzenia\n'
            f'- "carousel_hook": mocny, emocjonalny hook na 1. ekran wideo (max 42 znaki!)\n'
            f'- "carousel_facts": lista 3 krótkich, konkretnych punktów na ekrany 2, 3 i 4 (każdy max 85 znaków)\n'
            f'- "carousel_question": polaryzujące pytanie do kibiców na 5. ekran (max 75 znaków)\n'
            f'- "voiceover_script": żywy, mówiony tekst lektora wg powyższej struktury 4 kroków (36-46 słów, zero hashtagów i emotikonów)\n'
            f'- "tiktok_caption": angażujący opis pod TikToka/Reels (320-460 znaków): 1. linijka to mocny hook z emoji, potem 2-3 konkretne zdania z kulisami/liczbami pod wyszukiwarkę TikToka, potem pytanie A czy B, na końcu 5 trafnych hashtagów (zawsze #PiłkaNożna #PitchZone)\n'
            f'- "x_post": ostry wpis newsowy na X/Twitter (max 230 znaków): zaczyna się od 🚨, potem 2 krótkie myślniki ▪️ z faktami + krótkie pytanie + 3 hashtagi (bez linku)\n'
            f'- "people": lista do 3 pełnych imion i nazwisk głównych piłkarzy lub trenerów z artykułu w pisowni angielskiej\n'
            f'- "topic": dokładna angielska nazwa głównego klubu lub stadionu z artykułu\n\n'
            f"Oryginalny tytuł: {orig_title}\n"
            f"Treść artykułu źródłowego:\n{cleaned_source_text[:3500]}"
        )

        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.78}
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
                    voiceover_script = strip_article_noise(parsed.get("voiceover_script", ""))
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
                            voiceover_script = f"{carousel_hook}! {' '.join(carousel_facts[:2])} {carousel_question}"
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

    pl_full = strip_article_noise(fallback_translate_to_pl(cleaned_source_text[:1400]))
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', pl_full) if len(s.strip()) > 20]
    pl_summary = fit_summary_cleanly(" ".join(sentences[:2]), max_chars=155) if sentences else fit_summary_cleanly(pl_full, max_chars=155)
    html_body = "".join(f"<p>{s}</p>" for s in sentences[:5]) or f"<p>{pl_full}</p>"
    fallback_facts = [fit_summary_cleanly(s, max_chars=85) for s in sentences[:3]]
    fallback_q = "Dobra decyzja czy wielki błąd? Napisz w komentarzu!"
    fallback_vo = f"Nikt się tego nie spodziewał! {pl_title}. {pl_summary} Co o tym myślisz? Napisz w komentarzu!"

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

                        source_context, article_og_img = fetch_source_facts_and_og_image(link, rss_summary)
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

                        legal_img_url, legal_img_credit = get_legal_article_image(
                            people_list, topic_name, orig_title=orig_title, pl_title=pl_title, index=new_sent_count
                        )
                        cat_code, badge_text, badge_color = detect_category(
                            orig_title + " " + pl_title, pl_html_body, default_cat=default_cat
                        )

                        video_img_url = article_og_img or legal_img_url
                        video_img_credit = source if article_og_img else legal_img_credit

                        slide_paths = []
                        video_path = None
                        try:
                            slide_paths = generate_vertical_slides(
                                video_img_url, video_img_credit, source, badge_text, cat_code,
                                carousel_hook, carousel_facts, carousel_question,
                                backup_url=legal_img_url, backup_credit=legal_img_credit
                            )
                            video_path = generate_voiced_video(slide_paths, voiceover_script, cat_code=cat_code)
                        except Exception as ge:
                            print(f"Błąd generowania wideo z lektorem: {ge}")

                        portal_direct_link = f"{SITE_URL}/?news={create_article_slug(pl_title)}"
                        cover_path = slide_paths[0] if slide_paths else None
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
