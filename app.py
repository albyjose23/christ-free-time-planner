import os
import random
import sqlite3
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(page_title="CHRIST FreeTime Planner", page_icon="🎓", layout="wide")

TZ = ZoneInfo("Asia/Kolkata")
CAMPUS_LAT, CAMPUS_LON = 12.9342, 77.6050
DB_FILE = "freetime.db"

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
CAMPUS_DAYS = DAYS[:6]
DEPTS = ["MCA", "BCA", "BBA", "B.Com", "BA", "B.Sc", "MBA", "Other"]
YEARS = ["1st year", "2nd year", "3rd year", "4th year"]

# Theme colors
BG, SIDE, CARD, LINE = "#2B2B2E", "#222225", "#343439", "#47474E"
TEXT, MUTED = "#ECE8F1", "#A9A4B3"
PURPLE, LILAC, SOFT, GOLD = "#6B5B7B", "#A798C0", "#C9BFDA", "#E6C86E"
CATS = {
    "Academic": "#3987e5", "Sports": "#d95926", "Games": "#199e70",
    "Food & Social": "#c98500", "Creative": "#d55181", "Wellness": "#0ca30c"
}
INDOOR_C, OUTDOOR_C = "#9085e9", "#c98500"

LOCATIONS = {
    "Library": ("Indoor", "08:00", "21:00", "📚"),
    "Canteen": ("Indoor", "07:30", "18:30", "🍽️"),
    "Indoor Sports Arena": ("Indoor", "06:30", "19:00", "🏸"),
    "Computer Labs": ("Indoor", "08:30", "17:00", "💻"),
    "Music Rooms": ("Indoor", "09:00", "17:00", "🎵"),
    "Multipurpose Hall": ("Indoor", "09:00", "17:00", "💃"),
    "Basketball Court": ("Outdoor", "06:30", "18:30", "🏀"),
    "Football Ground": ("Outdoor", "06:30", "18:30", "⚽"),
    "Cricket Ground": ("Outdoor", "06:30", "18:30", "🏏"),
    "Volleyball Court": ("Outdoor", "06:30", "18:30", "🏐"),
    "Tennis Court": ("Outdoor", "06:30", "18:30", "🎾"),
    "Campus Green Spaces": ("Outdoor", "06:30", "19:00", "🌳"),
    "Gym / Fitness Centre": ("Indoor", "06:00", "21:00", "🏋️"),
}

ACTIVITIES = [
    ("Reading", "Library", "Academic", 20, 40, 90, 1, 0, "Quiet reading - journals, novels or class notes."),
    ("Studying", "Library", "Academic", 30, 60, 120, 2, 0, "Revise for CIA / exams with one clear target."),
    ("Research", "Library", "Academic", 30, 60, 120, 2, 0, "Use e-resources and journals for your project."),
    ("Eating", "Canteen", "Food & Social", 15, 30, 45, 1, 1, "Lunch or a quick snack - don't skip meals."),
    ("Socialising", "Canteen", "Food & Social", 15, 30, 60, 1, 1, "Catch up with friends over chai."),
    ("Badminton", "Indoor Sports Arena", "Sports", 30, 45, 60, 3, 1, "Fast, indoor and fun in any weather."),
    ("Chess", "Indoor Sports Arena", "Games", 20, 30, 60, 1, 1, "A quick match sharpens your focus."),
    ("Carrom", "Indoor Sports Arena", "Games", 20, 30, 45, 1, 1, "Relaxed game with a few friends."),
    ("Table Tennis", "Indoor Sports Arena", "Sports", 20, 30, 60, 2, 1, "Short rallies, big energy boost."),
    ("Coding", "Computer Labs", "Academic", 30, 60, 120, 2, 0, "Solve problems or add one feature to your project."),
    ("Programming", "Computer Labs", "Academic", 30, 60, 120, 2, 0, "Practice a new language or finish a lab program."),
    ("Singing", "Music Rooms", "Creative", 20, 30, 60, 2, 0, "Warm up your voice and sing for fun."),
    ("Music practice", "Music Rooms", "Creative", 20, 40, 90, 2, 0, "Practice an instrument or jam with friends."),
    ("Dance", "Multipurpose Hall", "Creative", 30, 45, 90, 3, 1, "Practice a routine - great stress buster."),
    ("Cultural practice", "Multipurpose Hall", "Creative", 30, 60, 90, 2, 1, "Rehearse for a fest or cultural event."),
    ("Basketball", "Basketball Court", "Sports", 30, 45, 90, 3, 1, "Shoot some hoops with friends."),
    ("Football", "Football Ground", "Sports", 40, 60, 90, 3, 1, "Join a quick match on the ground."),
    ("Cricket", "Cricket Ground", "Sports", 40, 60, 120, 3, 1, "A few overs between classes."),
    ("Volleyball", "Volleyball Court", "Sports", 30, 45, 75, 3, 1, "Team game - bring 5 friends."),
    ("Tennis", "Tennis Court", "Sports", 30, 45, 60, 3, 1, "Singles or doubles on the court."),
    ("Walking", "Campus Green Spaces", "Wellness", 10, 20, 40, 1, 0, "Fresh air resets your focus."),
    ("Relaxing", "Campus Green Spaces", "Wellness", 10, 20, 45, 1, 0, "Sit under a tree - no screens."),
    ("Workout", "Gym / Fitness Centre", "Sports", 30, 45, 75, 3, 0, "Strength or bodyweight circuit."),
    ("Fitness", "Gym / Fitness Centre", "Sports", 30, 45, 75, 3, 0, "Cardio and stretching session."),
]

SAMPLE_TT = [
    ("Monday", "07:30", "09:00", "PP (SY)", "812"), ("Monday", "09:45", "11:45", "DSA LAB", "Lab"),
    ("Monday", "11:45", "12:45", "OS (DVJ)", "812"),
    ("Tuesday", "07:30", "09:00", "OS (DVJ)", "812"), ("Tuesday", "09:45", "10:45", "LIBRARY", "Library"),
    ("Tuesday", "10:45", "11:45", "SE (Fr)", "812"), ("Tuesday", "11:45", "12:45", "RM (NGE)", "812"),
    ("Wednesday", "07:30", "09:00", "SE (Fr)", "812"), ("Wednesday", "09:45", "11:45", "PP LAB", "Lab"),
    ("Wednesday", "11:45", "12:45", "DSA (SRI)", "812"),
    ("Thursday", "07:30", "09:00", "RM (NGE)", "812"), ("Thursday", "09:45", "11:45", "DSA LAB", "Lab"),
    ("Thursday", "11:45", "13:45", "Statistics (Dr Dibu)", "812"),
    ("Friday", "07:30", "09:00", "DSA (SRI)", "812"), ("Friday", "09:45", "10:45", "PP (SY)", "812"),
    ("Friday", "10:45", "12:45", "CPCG", "812"),
    ("Saturday", "08:00", "10:00", "PP LAB", "Lab"), ("Saturday", "10:00", "11:00", "Statistics (Dr Dibu)", "812"),
    ("Saturday", "11:00", "12:00", "OS (DVJ)", "812"),
]

# ---------- CSS ----------
st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Anton&family=Inter:wght@400;500;600;700&display=swap');
:root {{ --bg:{BG}; --side:{SIDE}; --card:{CARD}; --line:{LINE}; --text:{TEXT}; --muted:{MUTED};
        --purple:{PURPLE}; --lilac:{LILAC}; --soft:{SOFT}; --gold:{GOLD}; }}
html, body, .stApp {{ font-family:'Inter',sans-serif; background:var(--bg); color:var(--text); }}
[data-testid="stHeader"] {{ background:transparent; }}
.block-container {{ padding-top:3rem; padding-bottom:4rem; max-width:1180px; }}
.stApp p, .stApp li, .stApp label, [data-testid="stWidgetLabel"] p {{ color:var(--text); }}
[data-testid="stCaptionContainer"] p {{ color:var(--muted); }}
.stApp h1, .stApp h2, .stApp h3 {{ font-family:'Anton','Impact',sans-serif !important; font-weight:400 !important;
   text-transform:uppercase; letter-spacing:.8px; color:var(--lilac); }}
.stApp h4, .stApp h5 {{ color:var(--soft); font-weight:700; }}
[data-testid="stSidebar"] {{ background:var(--side); border-right:1px solid var(--line); }}
[data-testid="stSidebar"] [role="radiogroup"] {{ gap:4px; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{ padding:10px 14px; border-radius:12px; width:100%; }}
[data-testid="stSidebar"] [data-testid="stRadioOption"] > div > div:first-child {{ display:none !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background:#2E2E33; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{ background:var(--purple); }}
[data-testid="stSidebar"] [role="radiogroup"] label p {{ font-weight:600; font-size:.95rem; color:var(--text); }}
.brand2 {{ padding:6px 8px 18px; }}
.brand2 b {{ font-family:'Anton',sans-serif; font-weight:400; font-size:2.1rem; color:var(--lilac); display:block; line-height:1.05; }}
.brand2 b span {{ color:var(--gold); }} .brand2 small {{ color:var(--muted); display:block; margin-top:4px; }}
.me {{ margin:18px 4px 8px; padding:14px 16px; border-radius:14px; background:#2A2A2F; border:1px solid var(--line); }}
.me b {{ color:var(--soft); }} .me span {{ color:var(--muted); font-size:.8rem; display:block; margin-top:2px; }}
.hero {{ display:flex; justify-content:space-between; align-items:center; gap:32px; flex-wrap:wrap; margin:4px 0 34px; }}
.hero .eyebrow {{ color:var(--gold); font-size:.78rem; font-weight:700; letter-spacing:2.4px; text-transform:uppercase; }}
.hero h1 {{ font-size:clamp(3.2rem,6vw,5.6rem) !important; line-height:.95 !important; margin:14px 0 18px !important; color:var(--lilac) !important; }}
.hero p {{ color:var(--muted); font-size:1.05rem; margin:0; }} .hero p b {{ color:var(--text); }}
.hero .hr {{ display:flex; align-items:center; gap:26px; flex-wrap:wrap; }}
.wx {{ position:relative; width:225px; background:var(--card); border:1px solid var(--line); border-radius:26px; padding:20px 22px; }}
.wx .live {{ position:absolute; top:16px; right:18px; font-size:.6rem; letter-spacing:1.4px; font-weight:700; color:var(--gold); }}
.wx .ic {{ font-size:1.7rem; }} .wx .tp {{ font-family:'Anton',sans-serif; font-size:2.7rem; color:var(--soft); line-height:1.1; }}
.wx .ds {{ font-weight:600; margin-top:2px; }} .wx .mt {{ color:var(--muted); font-size:.78rem; line-height:1.6; margin-top:8px; }}
.clock .ring {{ width:210px; height:210px; border-radius:50%; background:var(--purple); box-shadow:0 0 0 12px #1c1c1f; display:flex; align-items:center; justify-content:center; }}
.clock .face {{ width:150px; height:150px; border-radius:50%; background:#A798C0; display:flex; flex-direction:column; align-items:center; justify-content:center; color:#1d1d20; }}
.clock .tm {{ font-family:'Anton',sans-serif; font-size:1.5rem; }}
.clock .zn {{ font-size:.68rem; font-weight:700; letter-spacing:1.4px; margin-top:6px; }}
.sec {{ margin:40px 0 14px; }}
.sec h3 {{ margin:0 !important; font-size:2rem !important; }} .sec p {{ color:var(--muted); margin:4px 0 0; font-size:.95rem; }}
.kpi {{ background:var(--card); border:1px solid var(--line); border-radius:26px; padding:22px 24px; min-height:150px; }}
.kpi .k {{ color:var(--muted); font-size:.74rem; font-weight:700; letter-spacing:1.3px; text-transform:uppercase; }}
.kpi .v {{ font-family:'Anton',sans-serif; font-size:2.1rem; color:var(--soft); margin-top:8px; }}
.kpi .s {{ color:var(--muted); font-size:.83rem; margin-top:6px; }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:20px; padding:22px 24px; margin-bottom:16px; }}
.card .t {{ font-weight:700; font-size:1.1rem; color:var(--text); }}
.card .m {{ color:var(--muted); font-size:.86rem; margin:6px 0 12px; }}
.card .b {{ font-size:.9rem; line-height:1.55; margin-bottom:12px; }}
.card ul {{ margin:10px 0 0 18px; padding:0; font-size:.84rem; color:var(--muted); line-height:1.7; }}
.chip {{ display:inline-block; padding:3px 12px; border-radius:999px; font-size:.74rem; font-weight:600; margin:0 6px 6px 0;
   background:#2B2B2E; border:1px solid var(--line); color:var(--soft); }}
.chip.on {{ background:var(--purple); border-color:var(--purple); color:#fff; }}
.chip.gold {{ background:rgba(230,200,110,.14); border-color:rgba(230,200,110,.5); color:var(--gold); }}
.bar {{ height:8px; border-radius:99px; background:#44444B; overflow:hidden; margin:14px 0 6px; }}
.bar span {{ display:block; height:100%; background:linear-gradient(90deg,var(--purple),var(--gold)); border-radius:99px; }}
.status {{ border-radius:26px; padding:24px 30px; background:var(--c); color:var(--fg, #fff); }}
.status .l {{ font-size:.74rem; font-weight:700; letter-spacing:1.6px; text-transform:uppercase; opacity:.85; }}
.status .main {{ font-family:'Anton',sans-serif; font-size:2.1rem; margin-top:4px; }}
.status .sub {{ opacity:.85; margin-top:4px; }}
.note {{ background:var(--card); border-left:6px solid var(--gold); border-radius:12px; padding:14px 18px; margin:14px 0; }}
.row {{ display:flex; align-items:center; gap:16px; background:var(--card); border:1px solid var(--line); border-radius:16px; padding:14px 20px; margin-bottom:10px; }}
.row .tm {{ min-width:150px; font-weight:700; color:var(--soft); }} .row.done {{ opacity:.55; }}
.row .nm {{ font-weight:600; }} .row .lc {{ color:var(--muted); font-size:.84rem; }}
[data-baseweb="input"], [data-baseweb="base-input"], [data-baseweb="select"] > div, [data-baseweb="textarea"] {{
   background:#3A3A40 !important; border-color:var(--line) !important; border-radius:12px !important; }}
input, textarea {{ color:var(--text) !important; -webkit-text-fill-color:var(--text) !important; }}
[data-baseweb="popover"] ul, [data-baseweb="menu"] {{ background:#3A3A40 !important; }}
[data-baseweb="popover"] li, [data-baseweb="popover"] li * {{ color:var(--text) !important; }}
[data-baseweb="tag"] {{ background:var(--purple) !important; }} [data-baseweb="tag"] * {{ color:#fff !important; }}
[data-testid^="stBaseButton"] {{ border-radius:12px; font-weight:600; border:1px solid var(--lilac); background:transparent; color:var(--soft); }}
[data-testid="stBaseButton-primary"] {{ background:var(--purple) !important; color:#fff !important; border-color:var(--purple) !important; }}
</style>
""", unsafe_allow_html=True)


# ---------- Time & Database helpers ----------
def hm(s):
    h, m = s.split(":")
    return int(h) * 60 + int(m)

def to_min(t):
    return t.hour * 60 + t.minute

def fmt(m):
    h = int(m) // 60
    return f"{h % 12 or 12}:{int(m) % 60:02d} {'AM' if h < 12 else 'PM'}"

def fdur(m):
    m = int(m)
    if m < 60:
        return f"{m} min"
    if m % 60 == 0:
        return f"{m // 60} h"
    return f"{m // 60} h {m % 60} min"

def query_df(sql, params=()):
    with sqlite3.connect(DB_FILE) as con:
        return pd.read_sql_query(sql, con, params=params)

def run_sql(sql, params=(), many=False):
    with sqlite3.connect(DB_FILE) as con:
        if many:
            con.executemany(sql, params)
        else:
            con.execute(sql, params)
        con.commit()

def init_db():
    with sqlite3.connect(DB_FILE) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS students(id TEXT PRIMARY KEY, name TEXT, dept TEXT, year TEXT, favs TEXT,
            kind_pref TEXT, energy TEXT, campus_start INT, campus_end INT, min_gap INT);
        CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, day TEXT,
            start INT, end INT, subject TEXT, room TEXT);
        CREATE TABLE IF NOT EXISTS activities(id INTEGER PRIMARY KEY, name TEXT, location TEXT, kind TEXT,
            category TEXT, min_min INT, ideal_min INT, max_min INT, energy INT, grp INT,
            open_from INT, open_to INT, blurb TEXT);
        CREATE TABLE IF NOT EXISTS plan(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, date TEXT,
            start INT, end INT, activity_id INT, status TEXT, note TEXT);
        CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY AUTOINCREMENT, sid TEXT, title TEXT,
            subject TEXT, kind TEXT, due TEXT, est_min INT, priority TEXT, status TEXT);
        CREATE TABLE IF NOT EXISTS survey(id INTEGER PRIMARY KEY AUTOINCREMENT, dept TEXT, year TEXT,
            indoor TEXT, outdoor TEXT, free_hours REAL, common TEXT, duration INT);
        """)
        if con.execute("SELECT COUNT(*) FROM activities").fetchone()[0] == 0:
            for i, a in enumerate(ACTIVITIES, 1):
                kind, o, c, _ = LOCATIONS[a[1]]
                con.execute("INSERT INTO activities VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                            (i, a[0], a[1], kind, a[2], a[3], a[4], a[5], a[6], a[7], hm(o), hm(c), a[8]))
        if con.execute("SELECT COUNT(*) FROM survey").fetchone()[0] == 0:
            random.seed(7)
            indoor = [a[0] for a in ACTIVITIES if LOCATIONS[a[1]][0] == "Indoor"]
            outdoor = [a[0] for a in ACTIVITIES if LOCATIONS[a[1]][0] == "Outdoor"]
            rows = []
            for _ in range(80):
                ind = random.sample(indoor, 2)
                out = random.sample(outdoor, 1)
                rows.append((random.choice(DEPTS[:-1]), random.choice(YEARS), ", ".join(ind), ", ".join(out),
                             random.choice([1.0, 1.5, 2.0, 2.5, 3.0]), random.choice(ind + out),
                             random.choice([30, 45, 60])))
            con.executemany("INSERT INTO survey(dept,year,indoor,outdoor,free_hours,common,duration) VALUES (?,?,?,?,?,?,?)", rows)
        con.commit()

init_db()

def get_student(sid):
    df = query_df("SELECT * FROM students WHERE id=?", (sid,))
    if df.empty:
        run_sql("INSERT INTO students VALUES (?,?,?,?,?,?,?,?,?,?)",
                (sid, "Student", "MCA", "1st year", "Coding,Badminton,Walking", "Both", "Medium", 450, 990, 20))
        df = query_df("SELECT * FROM students WHERE id=?", (sid,))
    return df.iloc[0].to_dict()

def get_activities():
    return query_df("SELECT * FROM activities ORDER BY id")

def get_classes(sid, day):
    df = query_df("SELECT start, end, subject, room FROM classes WHERE sid=? AND day=? ORDER BY start", (sid, day))
    return df.values.tolist()

def get_plan(sid, d):
    return query_df("""SELECT p.id, p.start, p.end, p.status, p.note, a.name, a.location, a.kind, a.category
                       FROM plan p JOIN activities a ON a.id = p.activity_id
                       WHERE p.sid=? AND p.date=? ORDER BY p.start""", (sid, str(d)))

def get_free_slots(busy, start, end, min_gap, from_min=None):
    cur = max(start, from_min) if from_min is not None else start
    slots = []
    for s, e in sorted(busy):
        if e <= cur:
            continue
        if s > cur and min(s, end) - cur >= min_gap:
            slots.append((cur, min(s, end)))
        cur = max(cur, e)
        if cur >= end:
            break
    if cur < end and end - cur >= min_gap:
        slots.append((cur, end))
    return slots

def day_free(S, day, from_min=None):
    busy = [(c[0], c[1]) for c in get_classes(S["id"], day)]
    return get_free_slots(busy, S["campus_start"], S["campus_end"], S["min_gap"], from_min)


# ---------- Live Weather API (Open-Meteo) ----------
@st.cache_data(ttl=600)
def get_weather():
    codes = {
        0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"),
        3: ("Overcast", "☁️"), 45: ("Fog", "🌫️"), 51: ("Drizzle", "🌦️"),
        61: ("Light rain", "🌧️"), 63: ("Rain", "🌧️"), 80: ("Rain showers", "🌦️"),
        95: ("Thunderstorm", "⛈️")
    }
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=6, params={
            "latitude": CAMPUS_LAT, "longitude": CAMPUS_LON, "timezone": "Asia/Kolkata", "forecast_days": 1,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,weather_code,wind_speed_10m",
            "hourly": "precipitation_probability"
        })
        j = r.json()
        cur = j["current"]
        hour = int(cur["time"][11:13])
        probs = j["hourly"]["precipitation_probability"][hour:hour + 4]
        rain = 0
        for p in probs:
            if p is not None and p > rain:
                rain = p
        code = int(cur["weather_code"])
        desc, icon = codes.get(code, ("Partly cloudy", "⛅"))
        rainy = code >= 51 or cur["precipitation"] > 0.1
        return {"temp": cur["temperature_2m"], "feels": cur["apparent_temperature"],
                "hum": cur["relative_humidity_2m"], "wind": cur["wind_speed_10m"],
                "desc": desc, "icon": icon, "rain": int(rain), "rainy": rainy, "live": True}
    except Exception:
        return {"temp": 28.0, "feels": 30.0, "hum": 60, "wind": 10.0,
                "desc": "Offline estimate", "icon": "⛅", "rain": 10, "rainy": False, "live": False}


# ----- Gemini AI helper ----------
def ask_gemini(api_key, prompt):
    import time
    from google import genai
    client = genai.Client(api_key=api_key)
    models = ["gemini-3.5-flash-lite", "gemini-3.7-flash", "gemini-3.5-flash", "gemini-3.1-flash-lite"]
    last_error = None
    for name in models:
        for attempt in range(2):
            try:
                return client.models.generate_content(model=name, contents=prompt).text
            except Exception as e:
                last_error = e
                if "503" in str(e) or "429" in str(e):
                    time.sleep(2)
                else:
                    break
    raise last_error

# ----- Simple Recommendation Logic -------
def get_score(item):
    return item["score"]

def recommend(S, free_min, start_min, w, top=6, kind="All", exclude=()):
    favs = [x.strip() for x in str(S["favs"]).split(",") if x.strip()]
    energy_map = {"Low": 1, "Medium": 2, "High": 3}
    u_energy = energy_map.get(S["energy"], 2)
    acts = get_activities()
    results = []

    for _, a in acts.iterrows():
        if a["min_min"] > free_min or a["name"] in exclude:
            continue
        if kind != "All" and a["kind"] != kind:
            continue
        if start_min < a["open_from"] or start_min + a["min_min"] > a["open_to"]:
            continue

        dur = min(a["ideal_min"], free_min, a["max_min"])
        score = 20
        why = []

        if a["name"] in favs:
            score += 30
            why.append("One of your favourites")
        if S["kind_pref"] in ("Both", a["kind"]):
            score += 15

        bad_weather = w["rainy"] or w["rain"] >= 50 or w["temp"] >= 35
        if a["kind"] == "Indoor":
            if bad_weather:
                score += 25
                why.append("Indoor pick due to current weather")
            else:
                score += 20
        else:
            if bad_weather:
                score += 5
                why.append("Weather is not ideal for outdoors")
            else:
                score += 20
                why.append("Good weather for outdoors")

        diff = abs(a["energy"] - u_energy)
        if diff == 0:
            score += 15
        elif diff == 1:
            score += 8
        else:
            score += 2

        if not why:
            why.append(f"Fits your {fdur(free_min)} gap")

        results.append({
            "id": int(a["id"]), "name": a["name"], "location": a["location"],
            "kind": a["kind"], "category": a["category"], "minutes": int(dur),
            "score": min(100, score), "blurb": a["blurb"], "open_to": int(a["open_to"]), "why": why
        })

    results.sort(key=get_score, reverse=True)
    return results[:top]

def add_plan(S, d, start, name, minutes, note=""):
    acts = get_activities()
    a = acts[acts["name"] == name].iloc[0]
    end = start + int(minutes)
    day = DAYS[d.weekday()]
    if start < a["open_from"] or end > a["open_to"]:
        return False, f"{a['location']} is open {fmt(a['open_from'])} - {fmt(a['open_to'])}."
    for s_, e_, subj, _ in get_classes(S["id"], day):
        if start < e_ and end > s_:
            return False, f"Overlaps with class {subj}."
    for _, p in get_plan(S["id"], d).iterrows():
        if start < p["end"] and end > p["start"]:
            return False, f"Overlaps with {p['name']}."
    run_sql("INSERT INTO plan(sid,date,start,end,activity_id,status,note) VALUES (?,?,?,?,?,?,?)",
            (S["id"], str(d), int(start), int(end), int(a["id"]), "Pending", note))
    return True, f"Added {name} at {fmt(start)}."

# ---------- UI & Chart Helpers ----------
def section(title, sub=""):
    st.markdown(f'<div class="sec"><h3>{title}</h3><p>{sub}</p></div>', unsafe_allow_html=True)

def kpi(col, label, val, sub=""):
    col.markdown(f'<div class="kpi"><div class="k">{label}</div><div class="v">{val}</div><div class="s">{sub}</div></div>',
                 unsafe_allow_html=True)

def style_fig(fig, h=300, legend=False):
    fig.update_layout(height=h, margin=dict(l=4, r=4, t=10, b=4), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(family="Inter", color=TEXT, size=13),
                      showlegend=legend, legend=dict(orientation="h", y=-0.22))
    fig.update_xaxes(gridcolor="#3F3F46", color=MUTED)
    fig.update_yaxes(gridcolor="#3F3F46", color=MUTED)
    return fig

def show_timeline(S, d, now_min=None, with_plan=True):
    day = DAYS[d.weekday()]
    cl = get_classes(S["id"], day)
    pl = get_plan(S["id"], d) if with_plan else pd.DataFrame()

    busy = [(c[0], c[1]) for c in cl] + [(int(p["start"]), int(p["end"])) for _, p in pl.iterrows()]

    segs = []
    for c in cl:
        segs.append(("Classes", c[0], c[1], c[2][:20], LILAC, "#1d1d20"))
    for a, b in get_free_slots(busy, S["campus_start"], S["campus_end"], 10):
        segs.append(("Free time", a, b, fdur(b - a), GOLD, "#1d1d20"))
    for _, p in pl.iterrows():
        prefix = "✓ " if p["status"] == "Done" else ""
        lbl = prefix + (p["note"] or p["name"])[:22]
        segs.append(("Activities", int(p["start"]), int(p["end"]), lbl, CATS[p["category"]], "#FFFFFF"))

    fig = go.Figure()
    for lane, s, e, lbl, col, tcol in segs:
        fig.add_trace(go.Bar(base=[s], x=[e - s], y=[lane], orientation="h", showlegend=False,
                             marker=dict(color=col, line=dict(color=BG, width=2)), text=[lbl],
                             textposition="inside", textfont=dict(color=tcol, size=12),
                             hovertemplate=f"<b>{lbl}</b><br>{fmt(s)} - {fmt(e)}<extra></extra>"))
    ticks = list(range((S["campus_start"] // 60) * 60, S["campus_end"] + 61, 60))
    tick_labels = [fmt(t).replace(":00", "") for t in ticks]
    fig.update_xaxes(range=[S["campus_start"] - 15, S["campus_end"] + 15], tickvals=ticks, ticktext=tick_labels)
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(barmode="overlay", bargap=0.3)
    if now_min is not None and S["campus_start"] <= now_min <= S["campus_end"]:
        fig.add_shape(type="line", x0=now_min, x1=now_min, y0=0, y1=1, yref="paper",
                      line=dict(color=GOLD, width=2, dash="dot"))
    st.plotly_chart(style_fig(fig, 210), use_container_width=True, config={"displayModeBar": False})

def rec_card(r, key, S, d, start):
    why = "".join(f"<li>{x}</li>" for x in r["why"])
    st.markdown(f"""<div class="card"><div class="t">{r['name']}</div>
      <div class="m">📍 {r['location']} · ⏱ {r['minutes']} min · open till {fmt(r['open_to'])}</div>
      <div class="b">{r['blurb']}</div>
      <span class="chip on">{r['kind']}</span><span class="chip">{r['category']}</span>
      <div class="bar"><span style="width:{r['score']}%"></span></div>
      <div class="m" style="margin:0">Match score <b style="color:#E6C86E">{r['score']}/100</b></div>
      <ul>{why}</ul></div>""", unsafe_allow_html=True)
    if st.button("➕ Add to my plan", key=key):
        ok, msg = add_plan(S, d, start, r["name"], r["minutes"])
        if ok:
            st.success(msg)
        else:
            st.error(msg)

# ---------- Pages ----------
def page_dashboard(S, now, today, w):
    day = DAYS[today.weekday()]
    cl = get_classes(S["id"], day)
    pl = get_plan(S["id"], today)
    nowm = now.hour * 60 + now.minute
    slots_left = day_free(S, day, nowm)
    free_total = sum(b - a for a, b in slots_left)

    first = S["name"].split()[0].upper() if S["name"] != "Student" else "THERE"
    if slots_left:
        summary = f"You have <b>{fdur(free_total)}</b> of free time in <b>{len(slots_left)} slots</b> today."
    else:
        summary = "No free slots left today."

    st.markdown(f"""<div class="hero"><div><div class="eyebrow">{now:%a, %d %b %Y} · CHRIST Central Campus</div>
      <h1>HEY, {first}.</h1><p>{summary}</p></div>
      <div class="hr"><div class="wx"><span class="live">{'LIVE' if w['live'] else 'OFFLINE'}</span>
        <div class="ic">{w['icon']}</div><div class="tp">{w['temp']:.0f}°C</div><div class="ds">{w['desc']}</div>
        <div class="mt">Feels {w['feels']:.0f}° · Humidity {w['hum']}%<br>Wind {w['wind']:.0f} km/h · Rain {w['rain']}%</div></div>
      <div class="clock"><div class="ring"><div class="face"><div class="tm">{now:%I:%M %p}</div>
        <div class="zn">IST · LIVE</div></div></div></div></div></div>""", unsafe_allow_html=True)

    # Check if currently in a class or free slot
    cur_class = None
    for c in cl:
        if c[0] <= nowm < c[1]:
            cur_class = c
            break

    cur_free = None
    for s in slots_left:
        if s[0] <= nowm < s[1]:
            cur_free = s
            break

    if cur_class:
        c, fg, lab, main, sub = PURPLE, "#fff", "In class", cur_class[2], f"Room {cur_class[3] or '-'} · ends {fmt(cur_class[1])}"
    elif cur_free:
        c, fg, lab, main, sub = GOLD, "#1d1d20", "Free right now", f"{fdur(cur_free[1] - nowm)} free", f"Until {fmt(cur_free[1])}"
    else:
        c, fg, lab, main, sub = "#3B3B41", "#fff", "Campus status", "Outside class hours", "Plan your upcoming free time"

    st.markdown(f'<div class="status" style="--c:{c};--fg:{fg}"><div class="l">{lab} · {now:%I:%M %p}</div>'
                f'<div class="main">{main}</div><div class="sub">{sub}</div></div>', unsafe_allow_html=True)

    if not cl:
        st.markdown('<div class="note">👋 No classes saved yet. Go to <b>My Timetable</b> to add classes or load the sample timetable.</div>', unsafe_allow_html=True)

    st.write("")
    cols = st.columns(4, gap="large")
    kpi(cols[0], "Free time left", fdur(free_total), "between classes")
    kpi(cols[1], "Available slots", len(slots_left), "usable gaps today")
    kpi(cols[2], "Planned today", len(pl), "activities")
    kpi(cols[3], "Completed", int((pl["status"] == "Done").sum()) if len(pl) else 0, "keep it going")

    section("Today's timetable", f"{day} · classes, free time and planned activities")
    show_timeline(S, today, nowm)

    section("Recommended for you", "Top matches for your next free slot")
    if slots_left:
        s0, e0 = slots_left[0]
        recs = recommend(S, e0 - s0, max(s0, nowm), w, top=3)
        rcols = st.columns(3, gap="large")
        for i, r in enumerate(recs):
            with rcols[i]:
                rec_card(r, f"dash_{r['id']}", S, today, max(s0, nowm))
    else:
        st.info("No free slots left today. Check the Recommendations page for another day.")


def page_profile(S):
    section("Student Profile", "Recommendations adapt to your preferences")
    with st.form("profile"):
        a, b = st.columns(2, gap="large")
        name = a.text_input("Your name", S["name"])
        dept = b.selectbox("Department", DEPTS, index=DEPTS.index(S["dept"]) if S["dept"] in DEPTS else 0)
        year = a.selectbox("Year", YEARS, index=YEARS.index(S["year"]) if S["year"] in YEARS else 0)
        energy = b.selectbox("Usual energy level", ["Low", "Medium", "High"], index=["Low", "Medium", "High"].index(S["energy"]))
        act_names = list(get_activities()["name"])
        saved_favs = [x for x in str(S["favs"]).split(",") if x in act_names]
        favs = st.multiselect("Favourite activities", act_names, default=saved_favs)
        kind = st.radio("Preference", ["Both", "Indoor", "Outdoor"], index=["Both", "Indoor", "Outdoor"].index(S["kind_pref"]), horizontal=True)
        c1, c2, c3 = st.columns(3, gap="large")
        t1 = c1.time_input("Campus start", time(S["campus_start"] // 60, S["campus_start"] % 60))
        t2 = c2.time_input("Campus end", time(S["campus_end"] // 60, S["campus_end"] % 60))
        gap = c3.number_input("Min free gap (min)", 5, 60, int(S["min_gap"]), step=5)
        if st.form_submit_button("💾 Save profile", type="primary"):
            if to_min(t2) <= to_min(t1):
                st.error("End time must be after start time.")
            else:
                run_sql("UPDATE students SET name=?,dept=?,year=?,favs=?,kind_pref=?,energy=?,campus_start=?,campus_end=?,min_gap=? WHERE id=?",
                        (name.strip() or "Student", dept, year, ",".join(favs), kind, energy, to_min(t1), to_min(t2), int(gap), S["id"]))
                st.success("Profile saved!")
                st.rerun()


def page_timetable(S):
    section("My Timetable", "Add your classes once to find free time automatically")
    cl = query_df("SELECT id, day, start, end, subject, room FROM classes WHERE sid=?", (S["id"],))
    if cl.empty:
        st.info("No classes yet. Add one below or load the sample timetable.")
    else:
        cl["ord"] = cl["day"].map(DAYS.index)
        cl = cl.sort_values(["ord", "start"])
        times = [f"{fmt(r['start'])} - {fmt(r['end'])}" for _, r in cl.iterrows()]
        disp = pd.DataFrame({"Day": cl["day"], "Time": times, "Subject": cl["subject"], "Room": cl["room"]})
        st.dataframe(disp, use_container_width=True, hide_index=True)

    t1, t2, t3 = st.tabs(["➕ Add Class", "📂 Import / Sample", "🗑️ Delete"])
    with t1:
        with st.form("add_class", clear_on_submit=True):
            a, b, c = st.columns(3)
            day = a.selectbox("Day", CAMPUS_DAYS)
            s_t = b.time_input("Starts", time(9, 0))
            e_t = c.time_input("Ends", time(10, 0))
            subj = a.text_input("Subject")
            room = b.text_input("Room")
            if st.form_submit_button("Add class", type="primary"):
                if not subj.strip() or to_min(e_t) <= to_min(s_t):
                    st.error("Enter a subject and valid start/end times.")
                else:
                    run_sql("INSERT INTO classes(sid,day,start,end,subject,room) VALUES (?,?,?,?,?,?)",
                            (S["id"], day, to_min(s_t), to_min(e_t), subj.strip(), room.strip()))
                    st.rerun()
    with t2:
        if st.button("Load sample timetable (II MCA)", type="primary"):
            run_sql("DELETE FROM classes WHERE sid=?", (S["id"],))
            rows = [(S["id"], d, hm(s), hm(e), sj, r) for d, s, e, sj, r in SAMPLE_TT]
            run_sql("INSERT INTO classes(sid,day,start,end,subject,room) VALUES (?,?,?,?,?,?)", rows, many=True)
            st.rerun()
        up = st.file_uploader("Or upload CSV (columns: Day, Start, End, Subject, Room)", type="csv")
        if up and st.button("Import CSV"):
            df = pd.read_csv(up)
            df.columns = [c.strip().lower() for c in df.columns]
            rows = [(S["id"], r["day"], hm(str(r["start"])), hm(str(r["end"])), str(r["subject"]), str(r.get("room", ""))) for _, r in df.iterrows()]
            run_sql("INSERT INTO classes(sid,day,start,end,subject,room) VALUES (?,?,?,?,?,?)", rows, many=True)
            st.success(f"Imported {len(rows)} classes.")
            st.rerun()
    with t3:
        if not cl.empty:
            labels = [f"{r['day']} · {fmt(r['start'])} · {r['subject']}" for _, r in cl.iterrows()]
            ids = [int(i) for i in cl["id"]]
            picked = st.selectbox("Select class to delete", labels)
            if st.button("Delete selected"):
                del_id = ids[labels.index(picked)]
                run_sql("DELETE FROM classes WHERE id=?", (del_id,))
                st.rerun()
        if st.button("Clear all classes"):
            run_sql("DELETE FROM classes WHERE sid=?", (S["id"],))
            st.rerun()


def page_finder(S, today, w):
    section("Free-Time Finder", "All free gaps between your classes")
    day = st.radio("Choose a day", CAMPUS_DAYS, index=today.weekday() if today.weekday() < 6 else 0, horizontal=True)
    sl = day_free(S, day)
    d = today + timedelta(days=(DAYS.index(day) - today.weekday()) % 7)

    longest = max((b - a for a, b in sl), default=0)

    cols = st.columns(3, gap="large")
    kpi(cols[0], "Free time", fdur(sum(b - a for a, b in sl)), day)
    kpi(cols[1], "Free slots", len(sl), f"gaps of {S['min_gap']}+ min")
    kpi(cols[2], "Longest gap", fdur(longest), "best for focus or sports")
    st.write("")
    show_timeline(S, d, with_plan=False)

    section("Your free slots")
    for a, b in sl:
        top = recommend(S, b - a, a, w, top=1)
        if top:
            tip = f"Best pick: <b>{top[0]['name']}</b> ({top[0]['location']})"
        else:
            tip = "No facility open"
        st.markdown(f'<div class="row"><div class="tm">{fmt(a)} - {fmt(b)}</div>'
                    f'<div style="flex:1"><div class="nm">{fdur(b - a)} free</div></div>'
                    f'<div class="lc">{tip}</div></div>', unsafe_allow_html=True)

    section("Free hours per day")
    hrs = [round(sum(b - a for a, b in day_free(S, dy)) / 60, 1) for dy in CAMPUS_DAYS]
    fig = go.Figure(go.Bar(x=[dy[:3] for dy in CAMPUS_DAYS], y=hrs, marker_color=GOLD, text=hrs, textposition="outside"))
    st.plotly_chart(style_fig(fig, 280), use_container_width=True, config={"displayModeBar": False})


def page_activities(now):
    section("Campus Activities", "Indoor and outdoor facilities at CHRIST Central Campus")
    acts = get_activities()
    nowm = now.hour * 60 + now.minute
    t1, t2, t3 = st.tabs(["🏠 Indoor", "🌳 Outdoor", "🗺️ Campus Map"])
    for tab, kind in [(t1, "Indoor"), (t2, "Outdoor")]:
        with tab:
            locs = [l for l, v in LOCATIONS.items() if v[0] == kind]
            cols = st.columns(2, gap="large")
            for i, loc in enumerate(locs):
                sub = acts[acts["location"] == loc]
                o, c_ = hm(LOCATIONS[loc][1]), hm(LOCATIONS[loc][2])
                is_open = o <= nowm < c_ and now.weekday() < 6
                chips = "".join(f'<span class="chip on">{n}</span>' for n in sub["name"])
                with cols[i % 2]:
                    st.markdown(f"""<div class="card"><div class="t">{LOCATIONS[loc][3]} {loc}</div>
                      <div class="m">🕘 {fmt(o)} - {fmt(c_)} · <span style="color:{'#7ed9a0' if is_open else '#e8836b'}">{'Open now' if is_open else 'Closed'}</span></div>
                      <div>{chips}</div></div>""", unsafe_allow_html=True)
    with t3:
        st.map(pd.DataFrame({"lat": [CAMPUS_LAT], "lon": [CAMPUS_LON]}), zoom=15)
        st.link_button("Open CHRIST Central Campus in Google Maps",
                       f"https://www.google.com/maps/search/?api=1&query={CAMPUS_LAT},{CAMPUS_LON}")


def page_reco(S, now, today, w):
    section("Recommendations", "Suggestions based on your free slot, interests and live weather")
    a, b, c = st.columns([1, 1.5, 1])
    day = a.selectbox("Day", CAMPUS_DAYS, index=today.weekday() if today.weekday() < 6 else 0)
    d = today + timedelta(days=(DAYS.index(day) - today.weekday()) % 7)
    slots = day_free(S, day, (now.hour * 60 + now.minute) if d == today else None)

    opts = [f"{fmt(s)} - {fmt(e)} ({fdur(e - s)})" for s, e in slots] + ["Custom length"]

    pick = b.selectbox("Free slot", opts)
    kind = c.radio("Type", ["All", "Indoor", "Outdoor"], horizontal=True)

    if pick == "Custom length" or not slots:
        mins = st.number_input("Minutes available", 15, 180, 45, step=5)
        start = now.hour * 60 + now.minute if d == today else 12 * 60
    else:
        start, end = slots[opts.index(pick)]
        mins = end - start

    recs = recommend(S, mins, start, w, top=6, kind=kind)
    if not recs:
        st.warning("No activities match this slot.")
    cols = st.columns(2, gap="large")
    for i, r in enumerate(recs):
        with cols[i % 2]:
            rec_card(r, f"rec_{r['id']}_{i}", S, d, start)


def page_planner(S, now, today, w):
    section("Daily Planner", "Build your schedule and tick off completed activities")
    d = st.date_input("Plan for", today)
    day = DAYS[d.weekday()]
    pl = get_plan(S["id"], d)

    busy = [(c[0], c[1]) for c in get_classes(S["id"], day)] + [(int(p["start"]), int(p["end"])) for _, p in pl.iterrows()]

    from_m = (now.hour * 60 + now.minute) if d == today else None
    left = get_free_slots(busy, S["campus_start"], S["campus_end"], 15, from_m)

    cols = st.columns(4, gap="large")
    kpi(cols[0], "Free time left", fdur(sum(b - a for a, b in left)), day)
    kpi(cols[1], "Planned", len(pl), "activities")
    kpi(cols[2], "Completed", int((pl["status"] == "Done").sum()) if len(pl) else 0, "")
    kpi(cols[3], "Pending", int((pl["status"] == "Pending").sum()) if len(pl) else 0, "")
    st.write("")
    show_timeline(S, d, from_m)

    section("Add an activity")
    if left:
        a, b = st.columns(2)
        slot_labels = [f"{fmt(s)} - {fmt(e)}" for s, e in left]
        picked_slot = a.selectbox("Free slot", slot_labels)
        s0, e0 = left[slot_labels.index(picked_slot)]

        recs = recommend(S, e0 - s0, s0, w, top=20)
        if recs:
            rec_labels = [f"{item['name']} ({item['location']})" for item in recs]
            picked_rec = b.selectbox("Activity", rec_labels)
            r = recs[rec_labels.index(picked_rec)]

            dur = st.number_input("Duration (min)", 15, max(15, e0 - s0), min(r["minutes"], e0 - s0), step=5)
            if st.button("➕ Add to my day", type="primary"):
                ok, msg = add_plan(S, d, s0, r["name"], dur)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    b1, b2, _ = st.columns([1.2, 1, 3])
    if b1.button("✨ Auto-fill day"):
        used = set(pl["name"]) if len(pl) else set()
        for s0, e0 in left:
            recs = recommend(S, e0 - s0, s0, w, top=1, exclude=used)
            if recs:
                add_plan(S, d, s0, recs[0]["name"], min(recs[0]["minutes"], e0 - s0))
                used.add(recs[0]["name"])
        st.rerun()
    if b2.button("Clear day") and len(pl):
        run_sql("DELETE FROM plan WHERE sid=? AND date=?", (S["id"], str(d)))
        st.rerun()

    section("My schedule")
    for _, p in pl.iterrows():
        done = p["status"] == "Done"
        c1, c2, c3 = st.columns([6, 1.3, 0.7], vertical_alignment="center")
        c1.markdown(f'<div class="row {"done" if done else ""}"><div class="tm">{fmt(p["start"])} - {fmt(p["end"])}</div>'
                    f'<div style="flex:1"><div class="nm">{"✅ " if done else ""}{p["note"] or p["name"]}</div>'
                    f'<div class="lc">📍 {p["location"]} · {fdur(p["end"] - p["start"])}</div></div>'
                    f'<span class="chip">{p["category"]}</span></div>', unsafe_allow_html=True)
        if c2.button("Undo" if done else "✓ Done", key=f"d{p['id']}"):
            new_status = "Pending" if done else "Done"
            run_sql("UPDATE plan SET status=? WHERE id=?", (new_status, int(p["id"])))
            st.rerun()
        if c3.button("🗑", key=f"x{p['id']}"):
            run_sql("DELETE FROM plan WHERE id=?", (int(p["id"]),))
            st.rerun()


def page_coach(S, now, today, w, ai_key):
    section("Gemini AI Coach", "Study and free-time plans tailored to your timetable, tasks and live weather")
    if not ai_key:
        st.markdown('<div class="note">Paste your Gemini API key</div>', unsafe_allow_html=True)

    tasks = query_df("SELECT * FROM tasks WHERE sid=? AND status='Pending' ORDER BY due", (S["id"],))
    slots = day_free(S, DAYS[today.weekday()], now.hour * 60 + now.minute)
    slot_text = ", ".join(f"{fmt(a)}-{fmt(b)}" for a, b in slots) or "None left today"

    task_lines = [f"- {r['title']} ({r['kind']}, due {r['due']}, {r['priority']} priority)" for _, r in tasks.iterrows()]
    task_text = "\n".join(task_lines) if task_lines else "None"

    context = (f"Student: {S['name']}, {S['dept']} {S['year']}. Favourites: {S['favs']}.\n"
               f"Today ({DAYS[today.weekday()]}) free slots: {slot_text}.\n"
               f"Weather: {w['desc']}, {w['temp']:.0f}C, rain {w['rain']}%.\nPending tasks:\n{task_text}")

    t1, t2, t3 = st.tabs(["✨ Plan my free time", "💬 Chat with coach", "📝 My Tasks & CIAs"])
    with t1:
        goal = st.text_input("What do you want to focus on?", placeholder="e.g. Prepare for Statistics CIA and take a short break")
        mood = st.radio("Mood", ["Stressed", "Tired", "Neutral", "Motivated"], index=2, horizontal=True)
        if st.button("✨ Generate plan", type="primary", disabled=not ai_key):
            prompt = (f"You are a student coach at CHRIST University. Give a short, practical schedule for today's free slots.\n"
                      f"{context}\nMood: {mood}. Goal: {goal or 'Balance study and relaxation'}.\n"
                      "Use bullet points with exact times, campus places (Library, Canteen, Computer Labs, Sports Arena, etc.) and 2 quick tips.")
            try:
                with st.spinner("Gemini is creating your plan..."):
                    st.session_state["ai_plan"] = ask_gemini(ai_key, prompt)
            except Exception as e:
                st.error(f"Gemini error: {e}")
        if st.session_state.get("ai_plan"):
            st.markdown(st.session_state["ai_plan"])

    with t2:
        hist = st.session_state.setdefault("chat", [])
        for m in hist:
            with st.chat_message(m["role"]):
                st.markdown(m["text"])
        msg = st.chat_input("Ask your coach...", disabled=not ai_key)
        if msg:
            hist.append({"role": "user", "text": msg})
            try:
                with st.spinner("Thinking..."):
                    reply = ask_gemini(ai_key, f"You are a helpful student coach at CHRIST University. Keep replies short.\n{context}\nStudent asks: {msg}")
                hist.append({"role": "assistant", "text": reply})
            except Exception as e:
                hist.append({"role": "assistant", "text": f"Error: {e}"})
            st.rerun()

    with t3:
        with st.form("add_task", clear_on_submit=True):
            a, b, c = st.columns(3)
            title = a.text_input("Task title", placeholder="CIA 3 - Python")
            subj = b.text_input("Subject")
            kind = c.selectbox("Type", ["CIA", "Assignment", "Lab record", "Project", "Exam"])
            due = a.date_input("Due date", today + timedelta(days=3), min_value=today)
            est = b.number_input("Minutes needed", 15, 600, 90, step=15)
            pri = c.selectbox("Priority", ["High", "Medium", "Low"], index=1)
            if st.form_submit_button("➕ Add task", type="primary") and title.strip():
                run_sql("INSERT INTO tasks(sid,title,subject,kind,due,est_min,priority,status) VALUES (?,?,?,?,?,?,?,'Pending')",
                        (S["id"], title.strip(), subj.strip(), kind, str(due), int(est), pri))
                st.rerun()
        for _, r in tasks.iterrows():
            c1, c2, c3 = st.columns([6, 1.2, 0.7], vertical_alignment="center")
            c1.markdown(f'<div class="row"><div class="tm">Due {r["due"]}</div><div style="flex:1">'
                        f'<div class="nm">{r["title"]}</div><div class="lc">{r["kind"]} · {r["subject"]} · {r["est_min"]} min</div></div>'
                        f'<span class="chip gold">{r["priority"]}</span></div>', unsafe_allow_html=True)
            if c2.button("✓ Done", key=f"td{r['id']}"):
                run_sql("UPDATE tasks SET status='Done' WHERE id=?", (int(r["id"]),))
                st.rerun()
            if c3.button("🗑", key=f"tx{r['id']}"):
                run_sql("DELETE FROM tasks WHERE id=?", (int(r["id"]),))
                st.rerun()


def page_analytics(S, today):
    section("Analytics & Report", "Your activity statistics and sample survey insights")
    t1, t2 = st.tabs(["📊 My Weekly Report", "🔬 Sample Survey Data"])

    with t1:
        log = query_df("""SELECT p.date, p.start, p.end, p.status, a.name, a.kind, a.category
                          FROM plan p JOIN activities a ON a.id = p.activity_id WHERE p.sid=?""", (S["id"],))
        log["minutes"] = log["end"] - log["start"] if len(log) else 0
        dn = log[log["status"] == "Done"]
        rate = round(100 * len(dn) / len(log)) if len(log) else 0

        cols = st.columns(4, gap="large")
        kpi(cols[0], "Activities done", len(dn), "total completed")
        kpi(cols[1], "Time spent", fdur(int(dn["minutes"].sum())) if len(dn) else "0 min", "on activities")
        kpi(cols[2], "Completion rate", f"{rate}%", "done vs planned")
        kpi(cols[3], "Top category", dn["category"].mode()[0] if len(dn) else "-", "")
        st.write("")

        if dn.empty:
            st.info("Mark activities as Done in the Daily Planner to see your charts.")
        else:
            a, b = st.columns(2, gap="large")
            with a:
                st.markdown("##### Minutes by category")
                g = dn.groupby("category")["minutes"].sum().sort_values()
                bar_colors = [CATS[k] for k in g.index]
                fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color=bar_colors))
                st.plotly_chart(style_fig(fig, 300), use_container_width=True, config={"displayModeBar": False})
            with b:
                st.markdown("##### Indoor vs outdoor")
                g = dn.groupby("kind")["minutes"].sum()
                pie_colors = [INDOOR_C if k == "Indoor" else OUTDOOR_C for k in g.index]
                fig = go.Figure(go.Pie(labels=g.index, values=g.values, hole=0.6, marker=dict(colors=pie_colors)))
                st.plotly_chart(style_fig(fig, 300), use_container_width=True, config={"displayModeBar": False})
            st.download_button("⬇️ Download activity report (CSV)", log.to_csv(index=False), "activity_report.csv", "text/csv")

    with t2:
        s = query_df("SELECT * FROM survey")
        st.caption("⚠️ Simulated sample data (randomly generated) used to demonstrate the analytics - not real survey responses.")
        cols = st.columns(3, gap="large")
        kpi(cols[0], "Sample responses", len(s), "simulated data")
        kpi(cols[1], "Avg free time / day", f"{s['free_hours'].mean():.1f} h", "per student")
        kpi(cols[2], "Most common activity", s["common"].mode()[0] if len(s) else "-", "")
        st.write("")
        a, b = st.columns(2, gap="large")
        with a:
            st.markdown("##### Popular activities")
            g = s["common"].value_counts().head(8)[::-1]
            fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color=LILAC))
            st.plotly_chart(style_fig(fig, 300), use_container_width=True, config={"displayModeBar": False})
        with b:
            st.markdown("##### Average free hours by department")
            g = s.groupby("dept")["free_hours"].mean().round(1).sort_values()
            fig = go.Figure(go.Bar(x=g.values, y=g.index, orientation="h", marker_color=GOLD))
            st.plotly_chart(style_fig(fig, 300), use_container_width=True, config={"displayModeBar": False})


# ---------- Sidebar & Navigation ----------
now = datetime.now(TZ)
today = now.date()
w = get_weather()

PAGES = {
    "Dashboard": "", "Student Profile": "", "My Timetable": "",
    "Free-Time Finder": "", "Campus Activities": "", "Recommendations": "",
        "AI Coach": "", "Daily Planner": "", "Analytics & Report": ""
}

with st.sidebar:
    st.markdown('<div class="brand2"><b>FREE<span>TIME</span> PLANNER</b><small>CHRIST University · Central Campus</small></div>',
                unsafe_allow_html=True)
    sid = st.text_input("Student ID", value="2647107", max_chars=24).strip() or "guest"
    S = get_student(sid)
    page = st.radio("Menu", list(PAGES), format_func=lambda p: f"{PAGES[p]}   {p}", label_visibility="collapsed")
    st.markdown(f'<div class="me"><b>{S["name"]}</b><span>{S["dept"]} · {S["year"]}</span></div>', unsafe_allow_html=True)
    with st.expander("✨ Gemini AI Key"):
        typed_key = st.text_input("Gemini API key", type="password")
        ai_key = typed_key.strip() or os.environ.get("GEMINI_API_KEY", "").strip()
        st.caption("Get a free key from aistudio.google.com/apikey")

if page == "Dashboard":
    page_dashboard(S, now, today, w)
elif page == "Student Profile":
    page_profile(S)
elif page == "My Timetable":
    page_timetable(S)
elif page == "Free-Time Finder":
    page_finder(S, today, w)
elif page == "Campus Activities":
    page_activities(now)
elif page == "Recommendations":
    page_reco(S, now, today, w)
elif page == "AI Coach":
    page_coach(S, now, today, w, ai_key)
elif page == "Daily Planner":
    page_planner(S, now, today, w)
elif page == "Analytics & Report":
    page_analytics(S, today)
