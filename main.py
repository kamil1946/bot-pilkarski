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
from datetime import datetime
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PROTO = "https" + "://"
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK", "").strip()
HISTORY_FILE = "sent_news.txt"

GITHUB_REPO = "kamil1946/strona-bot-pilkarski"
GITHUB_FILE_PATH = "news.json"
SITE_URL = "[https://pitchzone.pl](https://pitchzone.pl)"
LOGO_PATH = "logo-bramkarz.png"
GH_TOKEN = os.environ.get("GH_TOKEN", "").strip()
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()

RSS_SOURCES = [
    ("Weszło", PROTO + "[weszlo.com/feed/](https://weszlo.com/feed/)", "EKS", 2),
    ("Football Italia", PROTO + "football-italia.net/feed/", "SA", 3),
    ("Bulinews", PROTO + "[bulinews.com/rss.xml](https://bulinews.com/rss.xml)", "BL", 3),
    ("Football España", PROTO + "www.football-espana.net/feed", "LL", 3),
    ("BBC Sport", PROTO + "feeds.bbci.co.uk/sport/football/rss.xml", "PL", 2),
    ("Sky Sports", PROTO + "[www.skysports.com/rss/11095](https://www.skysports.com/rss/11095)", "PL", 2),
]

FALLBACK_IMAGES = [
    PROTO + "[images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1200&q=80](https://images.unsplash.com/photo-1522778119026-d647f0596c20?auto=format&fit=crop&w=1200&q=80)",
    PROTO + "[images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&q=80](https://images.unsplash.com/photo-1574629810360-7efbbe195018?auto=format&fit=crop&w=1200&q=80)",
    PROTO + "[images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&q=80](https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=1200&q=80)",
    PROTO + "[images.unsplash.com/photo-1431324155629-1a6deb1dec8d?auto=format&fit=crop&w=1200&q=80](https://images.unsplash.com/photo-1431324155629-1a6deb1dec8d?auto=format&fit=crop&w=1200&q=80)",
]

# Polacy w ligach zagranicznych (odmiany podstawowe i rdzenie nazwisk)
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

# Mapa klubów -> dokładne nazwy stadionów/obiektów na Wikipedii
CLUB_STADIUM_MAP = {
    # Premier League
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
    # La Liga
    "real madrid": "Santiago Bernabéu Stadium",
    "real madryt": "Santiago Bernabéu Stadium",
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
    # Serie A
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
    # Bundesliga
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
    # Ekstraklasa & Polska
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
    # Inne top kluby europejskie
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

# ================= DEDUPLIKACJA TEMATÓW MIĘDZY ŹRÓDŁAMI =================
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
    api_url = PROTO + f"[api.github.com/repos/](https://api.github.com/repos/){GITHUB_REPO}/contents/{GITHUB_FILE_PATH}"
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
    try:
        params = urllib.parse.urlencode({
            "client": "gtx",
            "sl": "auto",
            "tl": "pl",
            "dt": "t",
            "q": text.strip()[:900]
        })
        url = f"{PROTO}[translate.googleapis.com/translate_a/single](https://translate.googleapis.com/translate_a/single)?{params}"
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
        if len(current) + len(s) + 1 <= 750:
            current = (current + " " + s).strip()
        else:
            if current:
                chunks.append(current)
            current = s[:750]
    if current:
        chunks.append(current)

    translated_parts = []
    for ch in chunks:
        translated_parts.append(translate_chunk_to_pl(ch))
        time.sleep(0.3)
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
        "whatsapp", "subscribe to", "click here"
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
        "getafe", "rayo vallecano"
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
    return text.strip()

def is_valid_photo_url(url):
    if not url:
        return False
    lower = url.lower()
    if any(bad in lower for bad in ["flag", "logo", "crest", "kit_", "icon", "map", "diagram", "signature", "trophy", ".svg", ".gif"]):
        return False
    return any(ext in lower for ext in [".jpg", ".jpeg", ".png"])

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
        "pithumbsize": "1000",
        "pilicense": "free"
    })
    url = f"{PROTO}{lang}.wikipedia.org/w/api.php?{params}"
    headers = {"User-Agent": "PitchZoneBot/1.0 ([https://pitchzone.pl](https://pitchzone.pl); contact@pitchzone.pl)"}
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

def fetch_wikimedia_commons_image(query_term):
    if not query_term or len(query_term.strip()) < 3:
        return None, None
    params = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": query_term.strip(),
        "gsrnamespace": "6",
        "gsrlimit": "8",
        "prop": "imageinfo",
        "iiprop": "url|extmetadata",
        "iiurlwidth": "1000"
    })
    url = f"{PROTO}commons.wikimedia.org/w/api.php?{params}"
    headers = {"User-Agent": "PitchZoneBot/1.0 ([https://pitchzone.pl](https://pitchzone.pl); contact@pitchzone.pl)"}
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=8) as res:
            data = json.loads(res.read().decode("utf-8"))
            pages = data.get("query", {}).get("pages", {})
            sorted_pages = sorted(pages.values(), key=lambda x: x.get("index", 99))
            for page in sorted_pages:
                info = page.get("imageinfo", [{}])[0]
                thumb_url = info.get("thumburl") or info.get("url")
                width = info.get("thumbwidth") or info.get("width") or 0
                if not is_valid_photo_url(thumb_url) or (width and width < 400):
                    continue
                meta = info.get("extmetadata", {})
                license_name = meta.get("LicenseShortName", {}).get("value", "CC BY-SA")
                artist_raw = meta.get("Artist", {}).get("value", "Wikimedia Commons")
                artist_clean = clean_html(artist_raw)[:40].strip() or "Wikimedia Commons"
                return thumb_url, f"Fot. {artist_clean} ({license_name})"
    except Exception:
        pass
    return None, None

def get_legal_article_image(people_list, club_or_topic, orig_title="", pl_title="", index=0):
    person_candidates = []
    for p in (people_list or []):
        if p and len(p.strip()) > 2:
            person_candidates.append(p.strip())

    for entity in extract_english_entities(orig_title):
        if entity not in person_candidates:
            person_candidates.append(entity)

    seen_persons = set()
    for person in person_candidates:
        key = person.lower()
        if key in seen_persons:
            continue
        seen_persons.add(key)

        for q in (person, f"{person} footballer", f"{person} football manager"):
            img, credit = fetch_wikipedia_main_image(q, lang="en", require_football_context=True)
            if img:
                print(f"[FOTO-OSOBA] Znaleziono zdjęcie piłkarskie dla: {person}")
                return img, credit

        img, credit = fetch_wikimedia_commons_image(f"{person} football")
        if img:
            print(f"[FOTO-COMMONS] Znaleziono zdjęcie dla: {person}")
            return img, credit

    stadium_name = find_club_stadium_from_text(f"{orig_title} {pl_title} {club_or_topic}")
    if stadium_name:
        img, credit = fetch_wikipedia_main_image(stadium_name, lang="en", require_football_context=False)
        if img:
            print(f"[FOTO-STADION] Dopasowano stadion klubu: {stadium_name}")
            return img, credit
        img, credit = fetch_wikimedia_commons_image(stadium_name)
        if img:
            print(f"[FOTO-STADION-COMMONS] Dopasowano stadion: {stadium_name}")
            return img, credit

    if club_or_topic and len(club_or_topic.strip()) > 2:
        img, credit = fetch_wikipedia_main_image(club_or_topic.strip(), lang="en", require_football_context=False)
        if img:
            print(f"[FOTO-TEMAT] Znaleziono dla tematu: {club_or_topic}")
            return img, credit
        img, credit = fetch_wikimedia_commons_image(club_or_topic.strip())
        if img:
            return img, credit

    fallback_url = FALLBACK_IMAGES[index % len(FALLBACK_IMAGES)]
    return fallback_url, "Unsplash (CC0)"

# ================= GENERATOR KART GRAFICZNYCH SOCIAL MEDIA (1080x1350) =================
def load_font_safe(size, bold=True):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()

def load_white_logo(target_height=48):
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
    headers = {
        "User-Agent": "PitchZoneBot/1.0 ([https://pitchzone.pl](https://pitchzone.pl); contact@pitchzone.pl) Python-urllib"
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as res:
        return Image.open(io.BytesIO(res.read())).convert("RGBA")

def should_highlight_title_word(word):
    clean = re.sub(r'[^\wąćęłńóśźżĄĆĘŁŃÓŚŹŻ-]', '', word)
    if len(clean) < 4:
        return False
    hot_words = {
        "oficjalnie", "pilne", "sensacja", "hit", "transfer", "kontuzja",
        "wygrana", "porażka", "bramka", "gol", "hat-trick", "finał", "derby"
    }
    if clean.lower() in hot_words:
        return True
    if clean[0].isupper() and clean.lower() not in {"polski", "polska", "polsce", "nowy", "nowa", "wielki"}:
        return True
    return False

def draw_highlighted_title_line(draw, x, y, line_text, font, default_color=(255, 255, 255, 255), accent_color=(192, 132, 252, 255)):
    words = line_text.split(" ")
    curr_x = x
    space_w = draw.textbbox((0, 0), " ", font=font)[2]
    for idx, w in enumerate(words):
        color = accent_color if (idx > 0 and should_highlight_title_word(w)) else default_color
        draw.text((curr_x, y), w, font=font, fill=color)
        w_width = draw.textbbox((0, 0), w, font=font)[2]
        curr_x += w_width + space_w

def generate_social_card(img_url, img_credit, source_name, badge_text, cat_code, title, summary, output_path="social_card.png"):
    W, H = 1080, 1350
    canvas = Image.new("RGBA", (W, H), (7, 7, 11, 255))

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
        target_ratio = W / (H * 0.74)
        bg_ratio = bg.width / max(1, bg.height)
        if bg_ratio > target_ratio:
            new_h = int(H * 0.74)
            new_w = int(new_h * bg_ratio)
        else:
            new_w = W
            new_h = int(new_w / bg_ratio)

        bg = bg.resize((new_w, new_h), Image.Resampling.LANCZOS)
        left = max(0, (new_w - W) // 2)
        bg = bg.crop((left, 0, left + W, min(new_h, int(H * 0.74))))
        canvas.paste(bg, (0, 0))

    # Warstwa gradientów + fioletowej poświaty (glow)
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_ov = ImageDraw.Draw(overlay)

    # Górny cień pod logo
    for y in range(230):
        alpha = int(225 * (1 - y / 230))
        draw_ov.line([(0, y), (W, y)], fill=(5, 5, 9, alpha))

    # Dolne przejście w głęboki ciemny fiolet/czerń
    grad_start = 410
    grad_end = 940
    for y in range(grad_start, H):
        if y < grad_end:
            ratio = (y - grad_start) / (grad_end - grad_start)
            alpha = int(255 * (ratio ** 1.35))
        else:
            alpha = 255
        draw_ov.line([(0, y), (W, y)], fill=(8, 8, 13, alpha))

    canvas = Image.alpha_composite(canvas, overlay)

    # Subtelna fioletowa poświata w lewym dolnym narożniku
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_glow = ImageDraw.Draw(glow_layer)
    draw_glow.ellipse([(-180, 680), (540, 1280)], fill=(126, 34, 206, 48))
    glow_layer = glow_layer.filter(ImageFilter.GaussianBlur(radius=95))
    canvas = Image.alpha_composite(canvas, glow_layer)

    draw = ImageDraw.Draw(canvas)

    # Górny pasek: logo PITCH ZONE po lewej + źródło w pigułce po prawej
    text_start_x = 64
    logo_img = load_white_logo(target_height=48)
    if logo_img:
        canvas.paste(logo_img, (64, 54), logo_img)
        text_start_x = 64 + logo_img.width + 18

    font_brand = load_font_safe(40, bold=True)
    font_sub = load_font_safe(14, bold=True)
    draw.text((text_start_x, 50), "PITCH", font=font_brand, fill=(255, 255, 255, 255))
    pitch_w = draw.textbbox((0, 0), "PITCH", font=font_brand)[2]
    draw.text((text_start_x + pitch_w + 12, 50), "ZONE", font=font_brand, fill=(168, 85, 247, 255))
    draw.text((text_start_x, 96), "SERWIS PIŁKARSKI", font=font_sub, fill=(185, 185, 205, 255))

    # Pigułka źródła w prawym górnym rogu
    src_pill_text = f"ŹRÓDŁO: {source_name.upper()}"
    font_src_pill = load_font_safe(16, bold=True)
    sp_box = draw.textbbox((0, 0), src_pill_text, font=font_src_pill)
    sp_w = (sp_box[2] - sp_box[0]) + 32
    draw.rounded_rectangle(
        [(W - 64 - sp_w, 58), (W - 64, 96)],
        radius=19,
        fill=(15, 15, 24, 215),
        outline=(168, 85, 247, 130),
        width=2
    )
    draw.text((W - 64 - sp_w + 16, 68), src_pill_text, font=font_src_pill, fill=(230, 230, 245, 255))

    # Odznaka kategorii
    badge_rgb = CATEGORY_META.get(cat_code, CATEGORY_META["PL"])[2]
    badge_label = badge_text.upper()
    font_badge = load_font_safe(22, bold=True)
    b_box = draw.textbbox((0, 0), badge_label, font=font_badge)
    b_w = (b_box[2] - b_box[0]) + 44
    badge_y = 735
    draw.rounded_rectangle([(64, badge_y), (64 + b_w, badge_y + 46)], radius=23, fill=(*badge_rgb, 255))
    draw.text((86, badge_y + 10), badge_label, font=font_badge, fill=(255, 255, 255, 255))

    # Nagłówek z wyróżnieniem kluczowych nazwisk i klubów
    font_title = load_font_safe(50, bold=True)
    wrapped_title = textwrap.wrap(title, width=29)[:4]
    curr_y = badge_y + 66
    for line in wrapped_title:
        draw_highlighted_title_line(draw, 64, curr_y, line, font_title)
        curr_y += 62

    # Zajawka pod tytułem
    curr_y += 14
    font_summary = load_font_safe(25, bold=False)
    max_summary_y = H - 150
    available_lines = max(1, (max_summary_y - curr_y) // 35)

    clean_sum = (summary or "").strip()
    wrapped_sum = textwrap.wrap(clean_sum, width=55)
    if len(wrapped_sum) > available_lines:
        sentences = re.split(r'(?<=[.!?])\s+', clean_sum)
        chosen = ""
        for s in sentences:
            candidate = (chosen + " " + s).strip() if chosen else s
            if len(textwrap.wrap(candidate, width=55)) <= available_lines:
                chosen = candidate
            else:
                break
        if chosen:
            wrapped_sum = textwrap.wrap(chosen, width=55)
        else:
            wrapped_sum = textwrap.wrap(clean_sum, width=55)[:available_lines]
            wrapped_sum[-1] = wrapped_sum[-1].rstrip(" ,;:-") + "..."

    for line in wrapped_sum[:available_lines]:
        draw.text((64, curr_y), line, font=font_summary, fill=(200, 200, 215, 255))
        curr_y += 35

    # Dolna sekcja z wyraźnym CTA i notą licencyjną
    draw.line([(64, H - 122), (W - 64, H - 122)], fill=(50, 50, 68, 255), width=2)
    draw.rectangle([(64, H - 96), (71, H - 46)], fill=(168, 85, 247, 255))
    draw.text((86, H - 97), "PEŁNY ARTYKUŁ NA PITCHZONE.PL", font=load_font_safe(20, bold=True), fill=(245, 245, 255, 255))
    credit_label = actual_credit[:52]
    draw.text((86, H - 66), f"Foto: {credit_label} | Opracowanie (art. 25 pr. aut.)", font=load_font_safe(15, bold=False), fill=(145, 145, 165, 255))

    # Pigułka CTA w prawym dolnym rogu
    cta_text = "CZYTAJ WIĘCEJ  →"
    font_cta = load_font_safe(17, bold=True)
    cta_box = draw.textbbox((0, 0), cta_text, font=font_cta)
    cta_w = (cta_box[2] - cta_box[0]) + 32
    draw.rounded_rectangle(
        [(W - 64 - cta_w, H - 94), (W - 64, H - 50)],
        radius=22,
        fill=(147, 51, 234, 255)
    )
    draw.text((W - 64 - cta_w + 16, H - 82), cta_text, font=font_cta, fill=(255, 255, 255, 255))

    # Subtelna ramka zewnętrzna całej karty
    draw.rectangle([(0, 0), (W - 1, H - 1)], outline=(168, 85, 247, 75), width=3)

    canvas.convert("RGB").save(output_path, "PNG", optimize=True)
    return output_path

def fetch_source_facts(url, fallback_summary):
    try:
        req = urllib.request.Request(url, headers={
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        with urllib.request.urlopen(req, timeout=12) as res:
            page_html = res.read().decode('utf-8', errors='ignore')

        page_html = re.sub(r'<(script|style|nav|header|footer|button|aside)[^>]*>.*?</\1>', '', page_html, flags=re.DOTALL | re.IGNORECASE)
        raw_paragraphs = re.findall(r'<p[^>]*>(.*?)</p>', page_html, flags=re.DOTALL | re.IGNORECASE)

        bad_ui_phrases = (
            "football f1", "cookie", "shareclose", "copy link",
            "share page", "read more", "sign up", "subscribe", "watch live"
        )
        paragraphs = []
        for p in raw_paragraphs:
            text = clean_html(p)
            if len(text) >= 90 and not any(bad in text.lower() for bad in bad_ui_phrases):
                if text not in paragraphs:
                    paragraphs.append(text)
            if len(paragraphs) >= 10:
                break

        if paragraphs:
            return "\n".join(paragraphs)
    except Exception as e:
        print(f"Nie udało się odczytać źródła {url}: {e}")
    return fallback_summary

def get_available_flash_models():
    fallback_models = ["gemini-2.5-flash", "gemini-2.5-flash-lite", "gemini-flash-latest", "gemini-2.0-flash"]
    if not GEMINI_API_KEY:
        print("UWAGA: Brak klucza GEMINI_API_KEY w zmiennych środowiskowych!")
        return []
    try:
        list_url = PROTO + f"[generativelanguage.googleapis.com/v1beta/models?key=](https://generativelanguage.googleapis.com/v1beta/models?key=){GEMINI_API_KEY}"
        req = urllib.request.Request(list_url)
        with urllib.request.urlopen(req, timeout=10) as res:
            data = json.loads(res.read().decode('utf-8'))
            found = []
            for m in data.get("models", []):
                name = m.get("name", "").replace("models/", "")
                methods = m.get("supportedGenerationMethods", [])
                if "generateContent" in methods and "flash" in name and "thinking" not in name:
                    found.append(name)
            if found:
                found.sort(key=lambda x: (0 if "2.5-flash" in x else 1, x))
                return found[:4]
    except Exception as e:
        print(f"Nie udało się pobrać listy modeli Gemini: {e}")
    return fallback_models

def build_fallback_social_post(pl_title, pl_summary, badge_text):
    clean_tag = re.sub(r'[^a-zA-Z0-9ąćęłńóśźżĄĆĘŁŃÓŚŹŻ]', '', badge_text or "PiłkaNożna")
    return (
        f"🚨 {pl_title}\n\n"
        f"{pl_summary}\n\n"
        f"Co o tym sądzicie? Dajcie znać w komentarzach! 👇\n\n"
        f"#{clean_tag} #PiłkaNożna #Football #PitchZone"
    )

def summarize_in_polish_with_gemini(orig_title, source_text, source_name, models_list):
    if GEMINI_API_KEY and models_list:
        prompt = (
            f"Jesteś redaktorem polskiego portalu piłkarskiego PITCH ZONE.\n"
            f"Na podstawie poniższego artykułu ze źródła ({source_name}) napisz konkretne, autorskie podsumowanie faktów po polsku własnymi słowami oraz gotowy post na media społecznościowe (X / Instagram / TikTok).\n\n"
            f"Wymagania:\n"
            f"1. Wyciągnij najważniejsze detale: nazwiska piłkarzy i trenerów, nazwy klubów, dokładny powód (np. jaka kontuzja, na ile wypada, jaki wynik, co dokładnie powiedział trener).\n"
            f"2. Całość (title, summary, paragraphs, social_post) MUSI być w 100% po polsku.\n"
            f"3. Zwróć odpowiedź WYŁĄCZNIE jako czysty obiekt JSON z sześcioma polami:\n"
            f'- "title": dynamiczny nagłówek po polsku (max 85 znaków)\n'
            f'- "summary": zajawka 1-2 zdania po polsku z głównym faktem (max 190 znaków)\n'
            f'- "paragraphs": lista 3 konkretnych akapitów po polsku opisujących szczegóły wydarzenia\n'
            f'- "social_post": gotowy, angażujący wpis na X/Instagram (max 230 znaków) z 1-2 emotkami, krótkim pytaniem angażującym kibiców na końcu oraz 3-4 trafnymi hashtagami (zawsze dodaj #PitchZone)\n'
            f'- "people": lista do 3 pełnych imion i nazwisk głównych piłkarzy lub trenerów z artykułu w pisowni angielskiej (np. ["Mohamed Salah", "Arne Slot"])\n'
            f'- "topic": dokładna angielska nazwa głównego klubu lub stadionu z artykułu (np. "Liverpool F.C.", "Real Madrid CF", "Arsenal F.C.")\n\n'
            f"Oryginalny tytuł: {orig_title}\n"
            f"Treść artykułu źródłowego:\n{source_text[:3500]}"
        )

        payload = json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 0.45}
        }).encode('utf-8')

        for model_name in models_list:
            api_url = PROTO + f"[generativelanguage.googleapis.com/v1beta/models/](https://generativelanguage.googleapis.com/v1beta/models/){model_name}:generateContent?key={GEMINI_API_KEY}"
            for attempt in range(2):
                try:
                    req = urllib.request.Request(api_url, data=payload, headers={'Content-Type': 'application/json'})
                    with urllib.request.urlopen(req, timeout=30) as res:
                        data = json.loads(res.read().decode('utf-8'))
                        raw_reply = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                        raw_reply = re.sub(r'^```json\s*|\s*```$', '', raw_reply, flags=re.IGNORECASE).strip()
                        parsed = json.loads(raw_reply)

                        pl_title = parsed.get("title", "").strip()
                        pl_summary = parsed.get("summary", "").strip()
                        paragraphs = parsed.get("paragraphs", [])
                        social_post = parsed.get("social_post", "").strip()
                        people_list = parsed.get("people", [])
                        if isinstance(people_list, str):
                            people_list = [people_list] if people_list else []
                        topic_name = parsed.get("topic", "")

                        if pl_title and pl_summary and not looks_english(pl_title) and not looks_english(pl_summary):
                            html_body = "".join(f"<p>{p}</p>" for p in paragraphs) if paragraphs else f"<p>{pl_summary}</p>"
                            print(f"SUKCES Gemini ({model_name}): {pl_title}")
                            return pl_title, pl_summary, html_body, social_post, people_list, topic_name
                except urllib.error.HTTPError as he:
                    print(f"Błąd HTTP Gemini ({model_name}): {he.code}")
                    if he.code in (429, 503) and attempt == 0:
                        time.sleep(8)
                        continue
                    break
                except Exception as e:
                    print(f"Błąd Gemini ({model_name}): {e}")
                    break

    print(f"Używam awaryjnego tłumaczenia PL dla: {orig_title}")
    pl_title = translate_chunk_to_pl(orig_title)
    if looks_english(pl_title):
        time.sleep(1)
        pl_title = translate_chunk_to_pl(orig_title)

    pl_full = fallback_translate_to_pl(source_text[:1400])
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', pl_full) if s.strip()]
    pl_summary = " ".join(sentences[:2])[:210] if sentences else pl_full[:200]
    html_body = "".join(f"<p>{s}</p>" for s in sentences[:5]) or f"<p>{pl_full}</p>"

    entities = extract_english_entities(orig_title)
    guess_topic = entities[1] if len(entities) > 1 else (entities[0] if entities else "")
    return pl_title, pl_summary, html_body, "", entities[:3], guess_topic

def send_to_discord_with_card(title, summary, portal_link, source, card_path, social_post=""):
    if not WEBHOOK_URL or "TUTAJ_WKLEJ" in WEBHOOK_URL:
        return

    ready_social = (social_post or "").strip()
    if "#pitchzone" not in ready_social.lower():
        ready_social = f"{ready_social}\n\n#PitchZone #PiłkaNożna".strip()

    content_text = (
        f"🚨 **NOWY NEWS PIŁKARSKI ({source})**\n\n"
        f"**{title}**\n"
        f"{summary}\n\n"
        f"🔗 Czytaj na portalu: {portal_link}\n\n"
        f"📲 **Gotowy wpis na X / Instagram / TikTok (kliknij, aby skopiować):**\n"
        f"```\n{ready_social}\n\n🔗 {portal_link}\n```"
    )

    if card_path and os.path.exists(card_path):
        boundary = "----PitchZoneBoundary7MA4YWxkTrZu0gW"
        with open(card_path, "rb") as f:
            img_bytes = f.read()

        payload_json = json.dumps({"content": content_text[:1950]})
        body = (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="payload_json"\r\n'
            f"Content-Type: application/json\r\n\r\n"
            f"{payload_json}\r\n"
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="file"; filename="pitchzone_card.png"\r\n'
            f"Content-Type: image/png\r\n\r\n"
        ).encode("utf-8") + img_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

        req = urllib.request.Request(
            WEBHOOK_URL,
            data=body,
            headers={
                "Content-Type": f"multipart/form-data; boundary={boundary}",
                "User-Agent": "PitchZoneBot/1.0"
            }
        )
        try:
            urllib.request.urlopen(req, timeout=15)
            return
        except Exception as e:
            print(f"Błąd wysyłki grafiki na Discord: {e}")

    req = urllib.request.Request(
        WEBHOOK_URL,
        data=json.dumps({"content": content_text[:1950]}).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'}
    )
    try:
        urllib.request.urlopen(req)
    except Exception:
        pass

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

    api_url = PROTO + f"[api.github.com/repos/](https://api.github.com/repos/){GITHUB_REPO}/contents/{GITHUB_FILE_PATH}"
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

    for source, url, default_cat, limit_per_run in RSS_SOURCES:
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
                    link = link_elem.text.strip()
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
                        pl_title, pl_summary, pl_html_body, social_post, people_list, topic_name = summarize_in_polish_with_gemini(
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

                        if not social_post:
                            social_post = build_fallback_social_post(pl_title, pl_summary, badge_text)

                        card_path = None
                        try:
                            card_path = generate_social_card(
                                legal_img_url, legal_img_credit, source, badge_text, cat_code, pl_title, pl_summary
                            )
                        except Exception as ge:
                            print(f"Błąd generowania karty graficznej: {ge}")

                        portal_direct_link = f"{SITE_URL}/?news={create_article_slug(pl_title)}"
                        send_to_discord_with_card(
                            pl_title, pl_summary, portal_direct_link, source, card_path, social_post=social_post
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
