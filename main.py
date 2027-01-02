"""fromis_9 팬봇 (Iris 버전)

실행: python main.py <IRIS_URL>
예:  python main.py 127.0.0.1:3000
"""

import sys
import os
import json
import threading
import random
import math
import re
import time
from datetime import datetime, timezone, timedelta

try:
    from iris import Bot, ChatContext
except ImportError:
    raise SystemExit("irispy-client가 필요합니다: pip install irispy-client")

IRIS_URL = (sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1:3000").replace("localhost", "127.0.0.1")
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "data.json")

ADMIN_USER_IDS = ["874728"]

# ---- 입퇴장 문구 (MessengerBot R과 동일) ----
JOIN_LEAVE_VERBS = [
    "채팅방을 나갔습니다", "방을 나갔습니다", "초대되었습니다",
    "강퇴되었습니다", "추방되었습니다", "참여했습니다",
    "입장했습니다", "퇴장했습니다", "들어왔습니다", "나갔습니다",
]
JOIN_VERBS = {"초대되었습니다", "참여했습니다", "입장했습니다", "들어왔습니다"}

# ---- 월간 TOP3 / 자동 백업 ----
MONTHLY_BADGE = "월간TOP3"
AUTO_BACKUP_INTERVAL_SEC = 3600
BACKUP_REMINDER_COUNT = 100
CACHE_TTL_SEC = 30 * 24 * 60 * 60
NAME_MAX = 20
MESSAGE_COOLDOWN_SEC = 1.0

# ---- 퀴즈 은행 ----
QUIZ_QUESTIONS = [
    ("fromis_9 데뷔일은? (YYYY-MM-DD)", "2018-01-24"),
    ("fromis_9 멤버 수는?", "9"),
    ("fromis_9 팬덤 이름은?", "플로버"),
]

MEMBERS = [
    "이새롬", "송하영", "장규리", "박지원", "노지선",
    "이서연", "이채영", "이나경", "백지헌",
]

SONGS = [
    ("유리구두 (Glass Shoes)", "유리구두 · 2017-11-30"),
    ("나에게로 오는 길 (Intro.)", "To. Heart · 2018"),
    ("To Heart", "To. Heart · 2018"),
    ("환상속의 그대 (Miracle)", "To. Heart · 2018"),
    ("피노키오 (Pinocchio)", "To. Heart · 2018"),
    ("Be With You", "To. Heart · 2018"),
    ("유리구두 (MAMA Ver.)", "To. Heart · 2018"),
    ("다가가고 싶어 (Close To You)", "To. Day · 2018"),
    ("너를 따라, 너에게 (Think of You)", "To. Day · 2018"),
    ("두근두근 (DKDK)", "To. Day · 2018"),
    ("22세기 소녀 (22Century Girl)", "To. Day · 2018"),
    ("CLOVER", "To. Day · 2018"),
    ("FIRST LOVE", "To. Day · 2018"),
    ("LOVE BOMB", "From.9 · 2018"),
    ("DANCING QUEEN", "From.9 · 2018"),
    ("물들어 (Coloring)", "From.9 · 2018"),
    ("두근두근 (From.9 Ver.)", "From.9 · 2018"),
    ("22세기 소녀 (From.9 Ver.)", "From.9 · 2018"),
    ("FUN!", "FUN FACTORY · 2019"),
    ("LOVE RUMPUMPUM", "FUN FACTORY · 2019"),
    ("FLY HIGH", "FUN FACTORY · 2019"),
    ("Feel Good (SECRET CODE)", "My Little Society · 2020"),
    ("Weather", "My Little Society · 2020"),
    ("별의 밤 (Starry Night)", "My Little Society · 2020"),
    ("Somebody to love", "My Little Society · 2020"),
    ("물고기 (Mulgogi)", "My Little Society · 2020"),
    ("Airplane Mode", "9 WAY TICKET · 2021"),
    ("WE GO", "9 WAY TICKET · 2021"),
    ("Promise", "9 WAY TICKET · 2021"),
    ("Talk & Talk", "Talk & Talk · 2021"),
    ("Escape Room", "Midnight Guest · 2022"),
    ("DM", "Midnight Guest · 2022"),
    ("Love is Around", "Midnight Guest · 2022"),
    ("Hush Hush", "Midnight Guest · 2022"),
    ("0g", "Midnight Guest · 2022"),
    ("Up And", "from our Memento Box · 2022"),
    ("Stay This Way", "from our Memento Box · 2022"),
    ("Blind Letter", "from our Memento Box · 2022"),
    ("Cheese", "from our Memento Box · 2022"),
    ("Rewind", "from our Memento Box · 2022"),
    ("Attitude", "Unlock My World · 2023"),
    ("#menow", "Unlock My World · 2023"),
    ("Wishlist", "Unlock My World · 2023"),
    ("In the Mirror", "Unlock My World · 2023"),
    ("Don't Care", "Unlock My World · 2023"),
    ("Prom Night", "Unlock My World · 2023"),
    ("Bring It On", "Unlock My World · 2023"),
    ("What I Want", "Unlock My World · 2023"),
    ("My Night Routine", "Unlock My World · 2023"),
    ("눈맞춤 (Eye Contact)", "Unlock My World · 2023"),
    ("Supersonic", "Supersonic · 2024"),
    ("Beat the Heat", "Supersonic · 2024"),
    ("Take A Chance", "Supersonic · 2024"),
    ("from", "from · 2024"),
    ("LIKE YOU BETTER", "From Our 20's · 2025"),
    ("REBELUTIONAL", "From Our 20's · 2025"),
    ("Love=Disaster", "From Our 20's · 2025"),
    ("Strawberry Mimosa", "From Our 20's · 2025"),
    ("Twisted Love", "From Our 20's · 2025"),
    ("Merry Go Round", "From Our 20's · 2025"),
    ("하얀 그리움 (White Memories)", "하얀 그리움 · 2025"),
    ("LIKE YOU BETTER (Japanese ver.)", "Japan 1st EP · 2026-04-01"),
    ("Love=Disaster (Japanese ver.)", "Japan 1st EP · 2026-04-01"),
    ("Sky Runner", "Japan 1st EP · 2026-04-01"),
    ("ETERNAL", "Glow ME · 2026"),
    ("Vitamin ME", "Glow ME · 2026"),
    ("Pocket Treat", "Glow ME · 2026"),
    ("Blue Heart", "Glow ME · 2026"),
    ("Screen Time", "Glow ME · 2026"),
    ("Teacher", "Glow ME · 2026"),
    ("Cold Blood", "Glow ME · 2026"),
    ("Why do I cry?", "Glow ME · 2026"),
    ("DAY1", "Glow ME · 2026"),
    ("Wonderland", "Glow ME · 2026"),
    ("별 (Star)", "Cyworld BGM · 2021"),
    ("Stay Alive", "크레이지 러브 OST · 2022"),
    ("달빛바다 (Sea of Moonlight)", "여름방학 프로젝트 · 2022"),
    ("Love Me Back", "Operation: True Love OST · 2023"),
    ("Touchdown", "The Winning Try OST · 2025"),
    ("Swipe It Out", "월간남친 OST · 2026"),
]

# ---- 시공표 (정확한 시·분에만 적중, 칸당 하루 1회 +100 EXP) ----
# (시, 분, 코드)
TIMETABLE = [
    (1, 7, "새롬시"), (1, 22, "서연시"), (1, 24, "데뷔시"),
    (2, 22, "222"), (3, 20, "지원시"), (3, 33, "333"),
    (4, 17, "지헌시"), (4, 44, "444"), (5, 14, "채영시"),
    (5, 55, "555"), (6, 1, "나경시"), (9, 29, "하영시"),
    (1, 11, "111"), (11, 11, "1111"), (11, 23, "지선시"),
    (12, 27, "규리시"), (0, 0, "0000"), (21, 0, "약속시"),
]

# ---- 생일 (MM-DD -> 멤버) ----
BIRTHDAYS = {
    "01-07": "이새롬", "01-22": "이서연", "03-20": "박지원",
    "04-17": "백지헌", "05-14": "이채영", "06-01": "이나경",
    "09-29": "송하영", "11-23": "노지선", "12-27": "장규리",
}

# ---- 포지션 ----
POSITIONS = {
    '이새롬': '팀장, 리드댄서, 보컬, 래퍼, 비주얼',
    '송하영': '부리더, 리드보컬, 메인댄서',
    '장규리': '리드보컬',
    '박지원': '메인보컬',
    '노지선': '리드댄서, 서브보컬',
    '이서연': '메인래퍼, 보컬',
    '이채영': '메인댄서, 리드래퍼, 서브보컬',
    '이나경': '리드댄서, 서브보컬, 비주얼',
    '백지헌': '서브보컬, 막내',
}

# ---- 역사 (월/일 -> 사건) ----
HISTORY = [
    {"month": 11, "day": 30, "text": "유리구두 발매일 (2017)"},
    {"month": 1, "day": 24, "text": "fromis_9 데뷔 (To. Heart, 2018)"},
    {"month": 10, "day": 10, "text": "LOVE BOMB 발매 (From.9, 2018)"},
    {"month": 4, "day": 1, "text": "fromis_9 일본 데뷔 (2026)"},
]

# ---- 상수 ----
SPAM_WINDOW_SEC = 10
SPAM_MAX_MSG = 5

ALL_COMMANDS = [
    '가입', '회원가입', '연동', '정보', '내정보', '최애', '최애순위', '최애등록',
    '입덕', '입덕등록', '이름변경', '추천곡', '노래퀴즈', '퀴즈', '앨범퀴즈',
    '연도퀴즈', '멤버퀴즈', '초성퀴즈', '노래퀴즈2', '멤버퀴즈순위',
    '초성퀴즈순위', '힌트', '포기', '퀴즈순위', '오답노트', '오답퀴즈', '레벨',
    '관리자', '관리자확인', '시공표', '시간확인', '입퇴장', '입퇴장미집계',
    '입퇴장미집계초기화', '무력화', '프로필', '멤버', '오늘의역사', '역사',
    '방통계', '데이터정보', '백업', '복원', '백업정보', '상한', '출석',
    '강퇴', '밴해제', '밴목록', '사용법', '도움말', '명령어', 'help',
    '일일퀴즈', '일일퀴즈순위',
]


def kst_now():
    return datetime.now(timezone.utc) + timedelta(hours=9)


def kst_day():
    return kst_now().date().isoformat()


def current_week_key():
    d = kst_now().date()
    jan1 = d.replace(month=1, day=1)
    days = (d - jan1).days
    jan1_sun = (jan1.weekday() + 1) % 7
    week = (days + jan1_sun) // 7
    return "%d-W%d" % (d.year, week)


def prev_month_key():
    first = kst_now().replace(day=1)
    return (first - timedelta(days=1)).strftime("%Y-%m")


# ---- DB ----
def _default_db():
    return {
        "version": 5,
        "users": {},
        "links": {},
        "banned": {},
        "joinLog": {},
        "memberQuizScores": {},
        "chosungQuizScores": {},
        "songQuizScores": {},
        "songQuizRooms": {},
        "wrongQuizRooms": {},
        "unmatchedJoinLeave": [],
        "roomExp": {},
        "settings": {"expDailyCap": 0, "expRoomCap": 0},
        "timeBypassActive": False,
        "messageCount": 0,
        "dailyQuizRooms": {},
        "dailyQuizScores": {},
        "timetableReminded": {},
        "birthdayAnnouncedDate": None,
        "quizWrong": {},
        "streakDays": {},
        "lastStreakDate": {},
        "msgWindowStart": {},
        "msgWindowCount": {},
        "monthlyScores": {},
        "lastChatAt": {},
        "hintSteps": {},
        "lastMonthAnnounced": None,
        "adminAlerts": [],
        "joinLeaveDedupe": {},
        "backup": None,
        "backupAt": None,
    }


def load_db():
    default = _default_db()
    if os.path.exists(DB_PATH):
        try:
            with open(DB_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                for k, v in default.items():
                    loaded.setdefault(k, v)
                if not isinstance(loaded.get("settings"), dict):
                    loaded["settings"] = default["settings"]
                if not isinstance(loaded.get("adminAlerts"), list):
                    loaded["adminAlerts"] = []
                if isinstance(loaded.get("unmatchedJoinLeave"), dict):
                    loaded["unmatchedJoinLeave"] = []
                return loaded
        except Exception:
            pass
    return default


def save_db(db):
    with open(DB_PATH, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


db = load_db()
db_lock = threading.Lock()

try:
    bot = Bot(IRIS_URL)
except ValueError as e:
    raise SystemExit("IRIS_URL은 IP:PORT 형식이어야 합니다 (예: 127.0.0.1:3000).\n" + str(e))


# ---- 안전 접근 헬퍼 ----
def safe_uid(chat):
    try:
        return str(chat.sender.id)
    except Exception:
        return ""


def safe_name(chat):
    try:
        n = chat.sender.name
        return n if n else ""
    except Exception:
        return ""


def safe_text(chat):
    try:
        m = chat.message.msg
        return (m or "").strip() if isinstance(m, str) else str(m or "").strip()
    except Exception:
        return ""


def safe_room_id(chat):
    try:
        return str(chat.room.id)
    except Exception:
        return ""


def resolve_uid(uid):
    link = db.get("links", {}).get(uid)
    if link and link in db.get("users", {}):
        return link
    return uid


def is_admin(user_id):
    return str(user_id) in ADMIN_USER_IDS


def chat_is_admin(chat):
    return is_admin(resolve_uid(safe_uid(chat)))


def level_of(exp):
    return int(math.floor(math.sqrt(max(0, exp) / 100.0))) + 1


def exp_for_level(level):
    step = max(1, level) - 1
    return 100 * step * step


def add_admin_alert(text):
    alerts = db.setdefault("adminAlerts", [])
    if not isinstance(alerts, list):
        alerts = []
        db["adminAlerts"] = alerts
    alerts.append(str(text))
    if len(alerts) > 20:
        db["adminAlerts"] = alerts[-20:]


# ---- 사용자 ----
def get_user(uid):
    return db.setdefault("users", {}).get(uid)


def ensure_user(uid, name):
    if uid not in db.setdefault("users", {}):
        db["users"][uid] = {"name": name, "exp": 0, "level": 1}
    else:
        if name:
            db["users"][uid]["name"] = name
    u = db["users"][uid]
    u.setdefault("badges", [])
    u.setdefault("quizWrong", [])
    u.setdefault("streakDays", 0)
    u.setdefault("lastStreakDate", None)
    u.setdefault("msgWindowStart", None)
    u.setdefault("msgWindowCount", 0)
    u.setdefault("fav", "")
    u.setdefault("since", "")
    u.setdefault("timeSlots", {})
    u.setdefault("expDate", "")
    u.setdefault("expToday", 0)
    u.setdefault("dailyQuizDate", "")
    db.setdefault("links", {}).setdefault(uid, uid)


# ---- 스팸 방지 (롤링 윈도우) ----
def spam_blocked(uid):
    now = time.time()
    user = db.get("users", {}).get(uid)
    if user is not None:
        start = user.get("msgWindowStart")
        count = user.get("msgWindowCount", 0)
        if start is None or now - start > SPAM_WINDOW_SEC:
            user["msgWindowStart"] = now
            user["msgWindowCount"] = 1
            return False
        if count + 1 > SPAM_MAX_MSG:
            user["msgWindowCount"] = count + 1
            return True
        user["msgWindowCount"] = count + 1
        return False
    start = db.setdefault("msgWindowStart", {}).get(uid)
    count = db.setdefault("msgWindowCount", {}).get(uid, 0)
    if start is None or now - start > SPAM_WINDOW_SEC:
        db["msgWindowStart"][uid] = now
        db["msgWindowCount"][uid] = 1
        return False
    if count + 1 > SPAM_MAX_MSG:
        db["msgWindowCount"][uid] = count + 1
        return True
    db["msgWindowCount"][uid] = count + 1
    return False


# ---- 출석 스트릭 ----
def update_streak(uid):
    today = kst_day()
    streaks = db.setdefault("streakDays", {})
    last_dates = db.setdefault("lastStreakDate", {})
    if last_dates.get(uid) == today:
        streak = streaks.get(uid, 0)
    else:
        try:
            prev = datetime.fromisoformat(last_dates[uid]).date() if last_dates.get(uid) else None
            if prev and (kst_now().date() - prev).days == 1:
                streaks[uid] = streaks.get(uid, 0) + 1
            else:
                streaks[uid] = 1
        except Exception:
            streaks[uid] = 1
        last_dates[uid] = today
        streak = streaks[uid]
    user = db.get("users", {}).get(uid)
    if user is not None:
        user["streakDays"] = streak
        user["lastStreakDate"] = today
    return streak


# ---- 정리 (30일 캐시 삭제) ----
def prune_caches():
    now = time.time()
    cutoff = now - CACHE_TTL_SEC
    unmatched = db.get("unmatchedJoinLeave", [])
    if isinstance(unmatched, list):
        kept = []
        for e in unmatched:
            at = e.get("at", now) if isinstance(e, dict) else now
            if at == 0 or at >= cutoff:
                kept.append(e)
        db["unmatchedJoinLeave"] = kept

    def prune_notes(notes):
        kept_q = []
        for w in notes:
            wat = w.get("at", now) if isinstance(w, dict) else now
            if wat >= cutoff:
                kept_q.append(w)
        return kept_q

    for uid, u in db.get("users", {}).items():
        if not isinstance(u, dict):
            continue
        notes = u.get("quizWrong")
        if isinstance(notes, list):
            u["quizWrong"] = prune_notes(notes)
    legacy = db.get("quizWrong", {})
    if isinstance(legacy, dict):
        for uid in list(legacy.keys()):
            if isinstance(legacy[uid], list):
                legacy[uid] = prune_notes(legacy[uid])
    dedupe = db.get("joinLeaveDedupe", {})
    if isinstance(dedupe, dict):
        for key in list(dedupe.keys()):
            if now - (dedupe.get(key) or 0) > 60:
                del dedupe[key]
    reminded = db.get("timetableReminded", {})
    if isinstance(reminded, dict):
        today = kst_day()
        for key in list(reminded.keys()):
            if key.startswith("remind:") and (":%s:" % today) not in key:
                del reminded[key]


# ---- 이벤트 ----
@bot.on_event("message")
def on_message(chat: ChatContext):
    with db_lock:
        text = safe_text(chat)
        if not text:
            return

        raw_uid = safe_uid(chat)
        uid = resolve_uid(raw_uid)
        room = safe_room_id(chat)

        # 입퇴장 문구 파싱 (안내 메시지)
        jl = parse_join_leave(text)
        is_cmd = text.startswith("!") or text.startswith("！")
        slot = find_slot(text)

        if raw_uid in db.get("banned", {}) or uid in db.get("banned", {}):
            # 차단 사용자의 입퇴장은 무시하되 횟수는 집계
            if jl:
                handle_join_leave(chat, jl["names"], jl["kind"], room, uid)
                save_db(db)
            return

        if jl:
            handle_join_leave(chat, jl["names"], jl["kind"], room, uid)
            save_db(db)
            return

        # 스팸 방지 (명령어·시공표 코드는 막지 않는다)
        if not is_cmd and not slot and spam_blocked(uid):
            return

        # 생일·월간 TOP3, 캐시 정리
        prune_caches()
        try_birthday_announce(chat)
        check_monthly_top3()

        if looks_like_join_leave(text):
            record_unmatched_join_leave(text)

        admin = is_admin(uid) or is_admin(raw_uid)
        if db.get("timeBypassActive") and not admin:
            save_db(db)
            return

        check_timetable_reminder(chat)

        # 메시지 카운트 + 자동 백업 리마인더
        db["messageCount"] = db.get("messageCount", 0) + 1
        if db["messageCount"] >= BACKUP_REMINDER_COUNT:
            db["messageCount"] = 0
            chat.reply("💾 메시지가 100개 쌓였어요. !백업 으로 데이터를 백업해 두세요.")

        # 가입 여부와 무관하게 시공표 코드 입력 처리
        if slot:
            claim_slot(chat, uid, slot, admin)
            save_db(db)
            return

        # 출석 스트릭 갱신 (가입된 사용자)
        if uid in db.get("users", {}):
            update_streak(uid)

        if is_cmd:
            handle_command(chat, text, uid)
        else:
            dq = db.setdefault("dailyQuizRooms", {}).get(room)
            if dq and dq.get("date") == kst_day():
                if handle_daily_quiz_answer(chat, text, dq, uid):
                    save_db(db)
                    return
            active = db.setdefault("songQuizRooms", {}).get(room)
            if active and handle_song_quiz_answer(chat, text, uid):
                save_db(db)
                return
            wq = db.setdefault("wrongQuizRooms", {}).get(room)
            if wq:
                if handle_wrong_quiz_answer(chat, text, wq, room, uid):
                    save_db(db)
                    return
            if handle_easter_egg(chat, text):
                record_activity(uid, room)
                save_db(db)
                return
            record_activity(uid, room)

        save_db(db)


def add_monthly_score(uid, amount):
    if not uid:
        return
    month = kst_now().strftime("%Y-%m")
    scores = db.setdefault("monthlyScores", {}).setdefault(month, {})
    scores[uid] = scores.get(uid, 0) + amount


def add_exp(uid, amount):
    user = db.get("users", {}).get(uid)
    if not user:
        return
    user["exp"] = max(0, user.get("exp", 0) + amount)
    user["level"] = level_of(user["exp"])
    add_monthly_score(uid, amount)


def record_activity(uid, room=None):
    user = db.get("users", {}).get(uid)
    if not user:
        return
    now = time.time()
    last = db.setdefault("lastChatAt", {}).get(uid)
    if last is not None and now - last < MESSAGE_COOLDOWN_SEC:
        return

    settings = db.setdefault("settings", {"expDailyCap": 0, "expRoomCap": 0})
    cap = settings.get("expDailyCap", 0) if isinstance(settings.get("expDailyCap"), (int, float)) else 0
    room_cap = settings.get("expRoomCap", 0) if isinstance(settings.get("expRoomCap"), (int, float)) else 0
    day = kst_day()

    if cap > 0:
        if user.get("expDate") != day:
            user["expDate"] = day
            user["expToday"] = 0
        if (user.get("expToday", 0) or 0) + 2 > cap:
            return

    if room_cap > 0 and room:
        room_exp = db.setdefault("roomExp", {})
        rec = room_exp.get(room)
        if not isinstance(rec, dict) or rec.get("date") != day:
            rec = {"date": day, "amount": 0}
            room_exp[room] = rec
        if rec.get("amount", 0) + 2 > room_cap:
            return
        rec["amount"] = rec.get("amount", 0) + 2

    db["lastChatAt"][uid] = now
    user["exp"] = user.get("exp", 0) + 2
    user["level"] = level_of(user["exp"])
    add_monthly_score(uid, 2)
    if cap > 0:
        user["expToday"] = (user.get("expToday", 0) or 0) + 2


# ---- 명령어 ----
def handle_command(chat, text, uid):
    body = text.lstrip("!！").strip()
    if not body:
        return
    parts = body.split()
    cmd = parts[0]
    args = parts[1:]

    if cmd in ("가입", "회원가입"):
        handle_signup(chat, uid)
    elif cmd == "연동":
        handle_link(chat, uid, args)
    elif cmd in ("정보", "내정보"):
        handle_info(chat, uid)
    elif cmd == "최애":
        handle_fav(chat, uid)
    elif cmd == "최애등록":
        handle_set_fav(chat, uid, args)
    elif cmd == "최애순위":
        handle_fav_ranking(chat)
    elif cmd == "입덕":
        handle_since(chat, uid)
    elif cmd == "입덕등록":
        handle_set_since(chat, uid, args)
    elif cmd == "이름변경":
        handle_rename(chat, uid, args)
    elif cmd == "추천곡":
        handle_recommend(chat)
    elif cmd in ("퀴즈", "노래퀴즈", "노래퀴즈2"):
        handle_song_quiz(chat, uid, "song", args[0] if args else "")
    elif cmd == "앨범퀴즈":
        handle_song_quiz(chat, uid, "album", args[0] if args else "")
    elif cmd == "연도퀴즈":
        handle_song_quiz(chat, uid, "year", args[0] if args else "")
    elif cmd == "멤버퀴즈":
        handle_song_quiz(chat, uid, "member", args[0] if args else "")
    elif cmd == "초성퀴즈":
        handle_song_quiz(chat, uid, "chosung", args[0] if args else "")
    elif cmd == "힌트":
        handle_song_quiz_hint(chat)
    elif cmd == "포기":
        handle_song_quiz_give_up(chat)
    elif cmd == "퀴즈순위":
        handle_quiz_ranking(chat, "songQuizScores", "노래 퀴즈")
    elif cmd == "멤버퀴즈순위":
        handle_quiz_ranking(chat, "memberQuizScores", "멤버 퀴즈")
    elif cmd == "초성퀴즈순위":
        handle_quiz_ranking(chat, "chosungQuizScores", "초성 퀴즈")
    elif cmd == "일일퀴즈":
        handle_daily_quiz(chat, uid)
    elif cmd == "일일퀴즈순위":
        handle_daily_quiz_ranking(chat)
    elif cmd == "오답노트":
        handle_wrong_notes(chat, uid)
    elif cmd == "오답퀴즈":
        handle_wrong_quiz(chat, uid)
    elif cmd == "레벨":
        handle_level(chat, uid, args)
    elif cmd in ("관리자", "관리자확인"):
        handle_admin_check(chat, uid)
    elif cmd == "시공표":
        handle_timetable(chat)
    elif cmd == "시간확인":
        handle_time_check(chat, uid)
    elif cmd == "입퇴장":
        handle_join_leave_stats(chat, args[0] if args else "")
    elif cmd == "입퇴장미집계":
        handle_unmatched_join_leave(chat)
    elif cmd == "입퇴장미집계초기화":
        handle_unmatched_join_leave_clear(chat)
    elif cmd == "무력화":
        handle_time_bypass(chat, uid)
    elif cmd == "프로필":
        handle_profile(chat, " ".join(args))
    elif cmd == "멤버":
        handle_members(chat)
    elif cmd in ("역사", "오늘의역사"):
        handle_history(chat)
    elif cmd == "방통계":
        handle_room_stats(chat)
    elif cmd == "데이터정보":
        handle_data_info(chat)
    elif cmd == "백업":
        handle_backup(chat)
    elif cmd == "복원":
        handle_restore(chat)
    elif cmd == "백업정보":
        handle_backup_info(chat)
    elif cmd == "상한":
        handle_cap(chat, args)
    elif cmd == "출석":
        handle_attendance(chat, uid)
    elif cmd == "사용법" or cmd in ("도움말", "명령어", "help"):
        handle_help(chat)
    elif cmd == "강퇴":
        handle_kick(chat, args[0] if args else "")
    elif cmd == "밴해제":
        handle_unban(chat, args[0] if args else "")
    elif cmd == "밴목록":
        handle_banlist(chat)
    else:
        sugg = suggest_commands(cmd)
        msg = "알 수 없는 명령어예요: " + cmd
        if sugg:
            msg += "\n혹시 " + ", ".join("!" + c for c in sugg) + " 를 의미하셨나요?"
        msg += '\n"!사용법" 을 확인해 주세요.'
        chat.reply(msg)


# ---- 가입/연동/정보 ----
def handle_signup(chat, uid):
    name = safe_name(chat)
    if uid in db.get("users", {}):
        chat.reply("이미 가입되어 있어요.")
        return
    if not name:
        chat.reply("닉네임을 읽을 수 없어요.")
        return
    if len(name) > NAME_MAX:
        name = name[:NAME_MAX]
    ensure_user(uid, name)
    # 정확히 3줄로 응답
    chat.reply(
        "🎉 회원가입 완료 🍀\n"
        "👤 이름 : " + name + "\n"
        "🆔 회원번호 : " + str(uid) + " · !사용법으로 명령어 확인"
    )


def handle_link(chat, uid, args):
    code = re.sub(r"[^0-9]", "", str(args[0] if args else ""))
    if not code:
        chat.reply("사용법: !연동 회원번호")
        return
    user = db.setdefault("users", {}).get(code)
    if not user:
        chat.reply("해당 회원번호를 찾을 수 없어요.")
        return
    links = db.setdefault("links", {})
    linked = links.get(uid)
    if linked and linked != code and linked in db.get("users", {}):
        chat.reply("이미 다른 회원번호로 연결되어 있어요.")
        return
    links[uid] = code
    save_db(db)
    chat.reply("🔗 연동 완료 🍀\n👤 이름 : " + str(user.get("name")) + "\n🆔 회원번호 : " + code)


def handle_info(chat, uid):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.\n\"!가입\" 을 먼저 보내 주세요.")
        return
    exp = user.get("exp", 0)
    lv = level_of(exp)
    next_exp = exp_for_level(lv + 1)
    chat.reply(
        "👤 내 정보\n"
        "👤 이름 : " + str(user.get("name")) + "\n"
        "🆔 회원번호 : " + str(uid) + "\n"
        "💖 최애 : " + (user.get("fav") or "없음") + "\n"
        "🗓️ 입덕 : " + (user.get("since") or "없음") + "\n"
        "📈 레벨 : Lv." + str(lv) + "\n"
        "📈 EXP : " + str(exp) + "\n"
        "⬆️ 다음 레벨까지 " + str(max(0, next_exp - exp)) + " EXP\n"
        "🔥 연속 출석 " + str(user.get("streakDays", 0)) + "일\n"
        "🏅 뱃지: " + (", ".join(user.get("badges", [])) or "없음")
    )


def handle_fav(chat, uid):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.")
        return
    if user.get("fav"):
        chat.reply("💖 내 최애 : " + user["fav"])
    else:
        chat.reply("아직 최애를 등록하지 않았어요.\n!최애등록 멤버")


def match_member(text):
    raw = re.sub(r"\s", "", str(text or "")).lower()
    if not raw:
        return None
    exact = None
    partial = []
    for m in MEMBERS:
        flat = re.sub(r"\s", "", m).lower()
        if flat == raw:
            exact = m
        elif raw in flat:
            partial.append(m)
    if exact:
        return exact
    if len(partial) == 1:
        return partial[0]
    return None


def handle_set_fav(chat, uid, args):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.")
        return
    member = match_member(" ".join(args))
    if not member:
        chat.reply("멤버를 찾을 수 없어요.\n" + ", ".join(MEMBERS))
        return
    user["fav"] = member
    save_db(db)
    chat.reply("😍 최애를 " + member + " 님으로 등록했어요!")


def handle_fav_ranking(chat):
    counts = {}
    for u in db.get("users", {}).values():
        fav = u.get("fav") if isinstance(u, dict) else None
        if fav:
            counts[fav] = counts.get(fav, 0) + 1
    if not counts:
        chat.reply("아직 최애를 등록한 회원이 없어요.")
        return
    rows = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    lines = ["[ 최애 순위 ]"]
    for i, (name, n) in enumerate(rows, 1):
        lines.append("%d위. %s — %d명" % (i, name, n))
    chat.reply("\n".join(lines))


def parse_date_input(text):
    raw = re.sub(r"\s", "", str(text or ""))
    m = re.match(r"^(\d{4})[-./]?(\d{1,2})[-./]?(\d{1,2})$", raw)
    if not m:
        return None
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    try:
        datetime(y, mo, d)
    except ValueError:
        return None
    return "%04d-%02d-%02d" % (y, mo, d)


def handle_since(chat, uid):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.")
        return
    if user.get("since"):
        chat.reply("🗓️ 입덕일 : " + user["since"])
    else:
        chat.reply("아직 입덕일을 등록하지 않았어요.")


def handle_set_since(chat, uid, args):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.")
        return
    day = parse_date_input(" ".join(args))
    if not day:
        chat.reply("사용법: !입덕등록 2021-05-04")
        return
    user["since"] = day
    save_db(db)
    chat.reply("🗓️ 입덕일을 " + day + " 로 저장했어요!")


def handle_rename(chat, uid, args):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.")
        return
    name = " ".join(args).strip()
    if not name:
        chat.reply("사용법: !이름변경 이름")
        return
    if len(name) > NAME_MAX:
        chat.reply("이름은 " + str(NAME_MAX) + "자 이내로 정해 주세요.")
        return
    before = user.get("name")
    user["name"] = name
    save_db(db)
    chat.reply("🆔 이름을 " + str(before) + " → " + name + " 으로 바꿨어요!")


def handle_recommend(chat):
    if not SONGS:
        chat.reply("추천곡 목록이 비어 있어요.")
        return
    title, album = random.choice(SONGS)
    chat.reply("🎵 오늘의 추천곡\n" + title + " — fromis_9\n💿 " + album)


# ---- 레벨 ----
def handle_level(chat, uid, args=None):
    args = args or []
    given = str(args[0] if args else "")
    code = re.sub(r"[^0-9]", "", given)
    if given and not code:
        chat.reply("회원번호는 숫자로 입력해 주세요.")
        return
    target = code if code else uid
    user = get_user(target)
    if not user:
        chat.reply("사용법: !레벨 회원번호" if not code else "회원번호를 찾을 수 없어요.")
        return
    exp = user.get("exp", 0)
    lv = level_of(exp)
    user["level"] = lv
    chat.reply(
        "🎚️ 레벨 조회 · " + str(target) + "\n"
        "👤 이름 : " + str(user.get("name")) + "\n"
        "📈 Lv." + str(lv) + " · " + str(exp) + " EXP\n"
        "⬆️ 다음 레벨까지 " + str(max(0, exp_for_level(lv + 1) - exp)) + " EXP"
    )


# ---- 퀴즈 도우미 ----
def normalize_song_answer(value):
    s = str(value or "").lower()
    s = re.sub(r"\([^)]*\)", "", s)
    s = re.sub(r"[\s\-_.!?,:;~'\"`#=＋+＆&]", "", s)
    return re.sub(r"[^가-힣a-z0-9]", "", s)


def song_answer_matches(answer, title):
    raw = str(answer or "").lower().strip()
    variants = [title]
    variants.extend(re.sub(r"[()]", "", p) for p in re.findall(r"\([^)]+\)", title))
    normalized = normalize_song_answer(raw)
    if not normalized:
        return False
    for v in variants:
        c = normalize_song_answer(v)
        if c and normalized == c:
            return True
    return False


def get_album_info(song):
    raw = str(song[1] if isinstance(song, tuple) else song.get("album", "")).strip()
    name, year = raw, ""
    sep = raw.rfind(" · ")
    if sep >= 0:
        name = raw[:sep].strip()
        year = raw[sep + 3:].strip()
    return {"name": name, "year": year if re.match(r"^\d{4}$", year) else "", "full": raw}


def get_song_title(song):
    return song[0] if isinstance(song, tuple) else song.get("title", "")


def get_related_album_songs(song):
    album = song[1] if isinstance(song, tuple) else song.get("album", "")
    title = get_song_title(song)
    related = []
    for s in SONGS:
        if s[1] != album or s[0] == title or s[0] in related:
            continue
        related.append(s[0])
    return related


def get_song_title_profile(song):
    title = re.sub(r"\([^)]*\)", "", get_song_title(song)).strip()
    words = title.split() if title else []
    details = ["공백 기준 %d개 단어" % len(words)]
    if re.search(r"[가-힣]", title) and re.search(r"[a-z]", title, re.I):
        details.append("한글과 영문이 함께 사용된 제목")
    elif re.search(r"[가-힣]", title):
        details.append("한글로 표기된 제목")
    elif re.search(r"[a-z]", title, re.I):
        details.append("영문으로 표기된 제목")
    if re.search(r"\d", title):
        details.append("숫자가 포함된 제목")
    if re.search(r"[#=]", title):
        details.append("특수기호가 포함된 제목")
    return ", ".join(details)


def get_song_opening_hint(song):
    album = get_album_info(song)
    title = get_song_title(song)
    lines = ["[ 첫 번째 정보 힌트 ]"]
    if normalize_song_answer(album["name"]) == normalize_song_answer(title):
        lines.append("발매 연도: " + (album["year"] or "연도 정보 없음"))
        lines.append("앨범명과 곡명이 같은 이름인 작품입니다.")
    else:
        lines.append("수록 앨범: " + album["name"])
        if album["year"]:
            lines.append("발매 연도: " + album["year"])
    return "\n".join(lines)


def get_song_hint(song, stage):
    album = get_album_info(song)
    related = get_related_album_songs(song)
    if stage == 1:
        if related:
            return "같은 앨범에 수록된 다른 곡: " + ", ".join(related[:3])
        return "앨범 정보: " + album["full"] + "\n이 앨범에 수록된 곡을 떠올려 보세요."
    if stage == 2:
        return "곡 제목 구성 힌트: " + get_song_title_profile(song)
    return "더 이상 제공할 정보 힌트가 없어요.\n정답을 입력하거나 !포기로 정답을 확인해 주세요."


def quiz_answer(song, mode):
    album = get_album_info(song)
    if mode == "album":
        return album["name"]
    if mode == "year":
        return album["year"]
    return get_song_title(song)


def quiz_question(song, mode):
    album = get_album_info(song)
    related = get_related_album_songs(song)
    if mode == "album":
        picks = related[:4] or [get_song_title(song)]
        return (
            "[ 앨범 맞히기 ]\n"
            "다음 수록곡이 들어 있는 앨범의 이름을 맞혀 보세요!\n"
            "수록곡: " + ", ".join(picks) + "\n"
            "정답은 앨범명만 입력하면 돼요.\n!힌트 / !포기"
        )
    if mode == "year":
        return (
            "[ 발매 연도 맞히기 ]\n"
            "다음 앨범이 발매된 연도를 숫자로 입력해 보세요!\n"
            "앨범: " + album["name"] + "\n"
            "정답 예시: 2021\n!힌트 / !포기"
        )
    return (
        "[ fromis_9 노래 퀴즈 ]\n"
        "다음 정보를 보고 노래 제목을 맞혀 보세요!\n"
        + get_song_opening_hint(song) + "\n"
        "정답은 채팅으로 노래 제목을 입력하면 돼요.\n"
        "!힌트 — 추가 정보 공개 / !포기 — 정답 공개"
    )


def shuffle_string(s):
    arr = list(str(s or ""))
    random.shuffle(arr)
    return "".join(arr)


def chosung_of(text):
    initials = ['ㄱ', 'ㄲ', 'ㄴ', 'ㄷ', 'ㄸ', 'ㄹ', 'ㅁ', 'ㅂ', 'ㅃ', 'ㅅ',
                'ㅆ', 'ㅇ', 'ㅈ', 'ㅉ', 'ㅊ', 'ㅋ', 'ㅌ', 'ㅍ', 'ㅎ']
    out = ""
    for ch in str(text or ""):
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            out += initials[(code - 0xAC00) // 588]
        else:
            out += ch
    return out


def normalize_difficulty(value):
    v = str(value or "").strip()
    if v in ("쉬움", "easy"):
        return "easy"
    if v in ("어려움", "hard"):
        return "hard"
    return "normal"


def difficulty_label(difficulty):
    if difficulty == "easy":
        return "쉬움 (+5 EXP)"
    if difficulty == "hard":
        return "어려움 (+20 EXP)"
    return "보통 (+10 EXP)"


def quiz_reward(difficulty):
    if difficulty == "easy":
        return 5
    if difficulty == "hard":
        return 20
    return 10


def get_quiz_question_from_quiz(quiz):
    if quiz.get("kind") == "member":
        return (
            "[ 멤버 맞히기 ]\n"
            "다음 글자들을 재배열해 멤버 이름을 맞혀 보세요!\n"
            + quiz.get("shuffled", "") + "\n"
            "정답은 채팅으로 멤버 이름을 입력하면 돼요.\n"
            "!힌트 — 추가 정보 공개 / !포기 — 정답 공개"
        )
    song = SONGS[quiz["songIndex"]]
    mode = quiz.get("mode") or "song"
    if mode == "chosung":
        return (
            "[ 초성 맞히기 ]\n"
            "다음 초성을 보고 노래 제목을 맞혀 보세요!\n"
            + chosung_of(get_song_title(song)) + "\n"
            "정답은 채팅으로 노래 제목을 입력하면 돼요.\n"
            "!힌트 — 추가 정보 공개 / !포기 — 정답 공개"
        )
    return quiz_question(song, mode)


def get_quiz_answer_from_quiz(quiz):
    if quiz.get("kind") == "member":
        return MEMBERS[quiz["memberIndex"]]
    song = SONGS[quiz["songIndex"]]
    mode = quiz.get("mode") or "song"
    if mode == "chosung":
        return get_song_title(song)
    return quiz_answer(song, mode)


def handle_song_quiz(chat, uid, mode="song", difficulty=""):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.\n\"!가입\" 을 먼저 보내 주세요.")
        return
    mode = mode or "song"
    difficulty = normalize_difficulty(difficulty)
    rooms = db.setdefault("songQuizRooms", {})
    room = safe_room_id(chat)
    if rooms.get(room):
        chat.reply("이 방에는 이미 진행 중인 퀴즈가 있어요.\n!힌트 또는 !포기로 진행해 주세요.")
        return
    if mode == "member":
        idx = random.randrange(len(MEMBERS))
        name = MEMBERS[idx]
        quiz = {
            "kind": "member", "memberIndex": idx, "mode": "song",
            "shuffled": shuffle_string(re.sub(r"\s+", "", name)),
            "difficulty": difficulty, "hintStage": 0, "startedAt": time.time(),
        }
    else:
        idx = random.randrange(len(SONGS))
        quiz = {
            "kind": "song", "songIndex": idx, "mode": mode,
            "difficulty": difficulty, "hintStage": 0, "startedAt": time.time(),
        }
    quiz["question"] = get_quiz_question_from_quiz(quiz)
    rooms[room] = quiz
    save_db(db)
    chat.reply(quiz["question"] + "\n난이도: " + difficulty_label(difficulty))


def handle_song_quiz_hint(chat):
    room = safe_room_id(chat)
    quiz = db.setdefault("songQuizRooms", {}).get(room)
    if not quiz:
        dq = db.setdefault("dailyQuizRooms", {}).get(room)
        if dq and dq.get("date") == kst_day() and "songIndex" in dq:
            dq["hintStage"] = min((dq.get("hintStage", 0) or 0) + 1, 3)
            save_db(db)
            song = SONGS[dq["songIndex"]]
            chat.reply("[ 추가 힌트 %d ]\n%s" % (dq["hintStage"], get_song_hint(song, dq["hintStage"])))
            return
        chat.reply("현재 진행 중인 퀴즈가 없어요.\n!노래퀴즈, !앨범퀴즈, !연도퀴즈, !멤버퀴즈 또는 !초성퀴즈로 시작해 주세요.")
        return
    quiz["hintStage"] = min((quiz.get("hintStage", 0) or 0) + 1, 3)
    save_db(db)
    stage = quiz["hintStage"]
    if quiz.get("kind") == "member":
        name = MEMBERS[quiz["memberIndex"]]
        if stage == 1:
            hint = "이름 길이: %d글자" % len(name)
        elif stage == 2:
            hint = "첫 글자: " + name[:1]
        else:
            hint = "fromis_9 멤버 중 한 명이에요."
        chat.reply("[ 추가 힌트 %d ]\n%s" % (stage, hint))
        return
    song = SONGS[quiz["songIndex"]]
    mode = quiz.get("mode") or "song"
    if mode == "chosung":
        if stage == 1:
            hint = "앨범명: " + get_album_info(song)["name"]
        elif stage == 2:
            hint = "제목 길이: %d글자" % len(get_song_title(song))
        else:
            hint = "fromis_9의 노래 제목이에요."
        chat.reply("[ 추가 힌트 %d ]\n%s" % (stage, hint))
        return
    album = get_album_info(song)
    if mode == "album":
        if stage == 1:
            hint = "발매 연도: " + (album["year"] or "정보 없음")
        elif stage == 2:
            hint = "앨범에 수록된 곡 중 하나는 " + get_song_title(song) + " 입니다."
        else:
            hint = "앨범명은 %d글자(공백 포함)입니다." % len(album["name"])
    elif mode == "year":
        if stage == 1:
            hint = "앨범명: " + album["name"]
        elif stage == 2:
            hint = "fromis_9의 활동 시기와 앨범 발매 흐름을 떠올려 보세요."
        else:
            hint = "정답은 네 자리 숫자입니다."
    else:
        hint = get_song_hint(song, stage)
    chat.reply("[ 추가 힌트 %d ]\n%s" % (stage, hint))


def handle_song_quiz_give_up(chat):
    room = safe_room_id(chat)
    quiz = db.setdefault("songQuizRooms", {}).get(room)
    if not quiz:
        dq = db.setdefault("dailyQuizRooms", {}).get(room)
        if dq and dq.get("date") == kst_day() and "songIndex" in dq:
            answer = get_song_title(SONGS[dq["songIndex"]])
            del db["dailyQuizRooms"][room]
            save_db(db)
            chat.reply("퀴즈 종료! 정답은 " + answer + " 입니다.")
            return
        chat.reply("현재 진행 중인 퀴즈가 없어요.")
        return
    answer = get_quiz_answer_from_quiz(quiz)
    del db["songQuizRooms"][room]
    save_db(db)
    chat.reply("퀴즈 종료! 정답은 " + answer + " 입니다.\n다음 퀴즈: !노래퀴즈 / !앨범퀴즈 / !연도퀴즈 / !멤버퀴즈 / !초성퀴즈")


def add_score(score_key, uid):
    scores = db.setdefault(score_key, {})
    entry = scores.get(uid)
    if isinstance(entry, dict):
        entry["correct"] = entry.get("correct", 0) + 1
    else:
        scores[uid] = {"correct": (int(entry) if isinstance(entry, (int, float)) else 0) + 1}


def handle_song_quiz_answer(chat, text, uid):
    room = safe_room_id(chat)
    quiz = db.setdefault("songQuizRooms", {}).get(room)
    if not quiz:
        return False
    user = get_user(uid)
    if not user:
        chat.reply("정답 기록을 남기려면 먼저 !가입을 해 주세요.")
        return True
    mode = quiz.get("mode") or "song"
    expected = get_quiz_answer_from_quiz(quiz)
    if quiz.get("kind") == "member" or mode == "chosung":
        correct = normalize_song_answer(text) == normalize_song_answer(expected)
    elif mode == "song":
        correct = song_answer_matches(text, get_song_title(SONGS[quiz["songIndex"]]))
    else:
        correct = normalize_song_answer(text) == normalize_song_answer(expected)
    if correct:
        score_key = "songQuizScores"
        if quiz.get("kind") == "member":
            score_key = "memberQuizScores"
        elif mode == "chosung":
            score_key = "chosungQuizScores"
        add_score(score_key, uid)
        reward = quiz_reward(quiz.get("difficulty") or "normal")
        add_exp(uid, reward)
        del db["songQuizRooms"][room]
        save_db(db)
        chat.reply(
            "정답입니다!\n" + expected + "\n+"
            + str(reward) + " EXP 적립!\n다음 퀴즈: !노래퀴즈 / !멤버퀴즈 / !초성퀴즈"
        )
    else:
        wrong_uids = quiz.setdefault("wrongUids", [])
        if uid in wrong_uids:
            # 이미 한 번 오답 안내를 했으면 일반 채팅으로 처리
            return False
        wrong_uids.append(uid)
        add_wrong_note(uid, {
            "q": str(quiz.get("question", "")).split("\n")[1] if "\n" in str(quiz.get("question", "")) else str(quiz.get("question", "")),
            "yours": str(text or ""),
            "correct": expected,
            "a": expected,
            "at": time.time(),
        })
        save_db(db)
        chat.reply("아쉽지만 정답이 아니에요. 다시 맞혀 보세요!\n일반 채팅은 그대로 할 수 있어요.")
    return True


def score_correct(entry):
    if isinstance(entry, dict):
        return int(entry.get("correct", 0) or 0)
    if isinstance(entry, (int, float)):
        return int(entry)
    return 0


def handle_quiz_ranking(chat, score_key, title):
    scores = db.get(score_key, {}) or {}
    rows = []
    for uid, entry in scores.items():
        user = db.get("users", {}).get(uid)
        if not user:
            continue
        rows.append((str(user.get("name", "")), score_correct(entry)))
    if not rows:
        chat.reply("아직 " + title + " 정답 기록이 없어요.")
        return
    rows.sort(key=lambda r: (-r[1], r[0]))
    lines = ["[ " + title + " 순위 ]"]
    for i, (name, cnt) in enumerate(rows[:10], 1):
        lines.append("%d위. %s — %d곡" % (i, name, cnt))
    chat.reply("\n".join(lines))


# ---- 일일퀴즈 ----
def daily_quiz_song_index():
    d = kst_now()
    start = d.replace(month=1, day=1)
    day_of_year = (d.date() - start.date()).days + 1
    if not SONGS:
        return -1
    return day_of_year % len(SONGS)


def handle_daily_quiz(chat, uid):
    user = get_user(uid)
    if not user:
        chat.reply("아직 가입하지 않았어요.")
        return
    today = kst_day()
    if user.get("dailyQuizDate") == today:
        chat.reply("오늘의 일일 퀴즈는 이미 완료했어요. 내일 다시 만나요 🍀")
        return
    idx = daily_quiz_song_index()
    if idx < 0:
        chat.reply("퀴즈에 사용할 노래 목록이 비어 있어요.")
        return
    room = safe_room_id(chat)
    db.setdefault("dailyQuizRooms", {})[room] = {"date": today, "songIndex": idx, "hintStage": 0}
    song = SONGS[idx]
    save_db(db)
    chat.reply(
        "[ 오늘의 일일 퀴즈 ]\n"
        "다음 정보를 보고 노래 제목을 맞혀 보세요!\n"
        + get_song_opening_hint(song) + "\n"
        "정답은 채팅으로 노래 제목을 입력하면 돼요.\n"
        "!힌트 / !포기 / 보상: +50 EXP"
    )


def handle_daily_quiz_answer(chat, text, dq, uid):
    ans = text.strip()
    if "songIndex" in dq:
        song = SONGS[dq["songIndex"]]
        expected = get_song_title(song)
        correct = song_answer_matches(ans, expected)
    else:
        expected = str(dq.get("a", ""))
        correct = ans == expected.strip()
    if correct:
        user = get_user(uid)
        if not user:
            chat.reply("정답 기록을 남기려면 먼저 !가입을 해 주세요.")
            return True
        today = kst_day()
        if user.get("dailyQuizDate") == today:
            chat.reply("오늘의 일일 퀴즈는 이미 완료했어요.")
            db.get("dailyQuizRooms", {}).pop(safe_room_id(chat), None)
            return True
        user["dailyQuizDate"] = today
        add_exp(uid, 50)
        scores = db.setdefault("dailyQuizScores", {})
        wk = current_week_key()
        entry = scores.get(uid)
        if not isinstance(entry, dict) or entry.get("week") != wk:
            entry = {"week": wk, "count": 0}
        entry["count"] = entry.get("count", 0) + 1
        scores[uid] = entry
        db.get("dailyQuizRooms", {}).pop(safe_room_id(chat), None)
        chat.reply("정답입니다! 오늘의 일일 퀴즈 완료 🎉\n" + expected + "\n+50 EXP 적립!\n주간 순위: !일일퀴즈순위")
        return True
    wrong_uids = dq.setdefault("wrongUids", [])
    if uid in wrong_uids:
        # 이미 한 번 오답 안내를 했으면 일반 채팅으로 처리
        return False
    wrong_uids.append(uid)
    # 오답 노트 저장 + 단계별 힌트
    add_wrong_note(uid, {
        "q": dq.get("q", "오늘의 일일 퀴즈"),
        "yours": ans,
        "correct": expected,
        "a": expected,
        "at": time.time(),
    })
    chat.reply(
        "오답! 다시 도전해 보세요.\n"
        + next_hint("daily:%s:%s" % (safe_room_id(chat), uid), expected)
        + "\n일반 채팅은 그대로 할 수 있어요."
    )
    return True


def handle_daily_quiz_ranking(chat):
    wk = current_week_key()
    rows = []
    for uid, entry in (db.get("dailyQuizScores", {}) or {}).items():
        if not isinstance(entry, dict) or entry.get("week") != wk:
            continue
        user = db.get("users", {}).get(uid)
        if not user:
            continue
        rows.append((str(user.get("name", "")), int(entry.get("count", 0) or 0)))
    if not rows:
        chat.reply("이번 주 일일 퀴즈 정답 기록이 없어요.")
        return
    rows.sort(key=lambda r: (-r[1], r[0]))
    lines = ["[ 일일 퀴즈 주간 순위 ]"]
    for i, (name, cnt) in enumerate(rows[:10], 1):
        lines.append("%d위. %s — %d일" % (i, name, cnt))
    chat.reply("\n".join(lines))


# ---- 단계별 힌트 / 오답 노트 / 오답퀴즈 ----
def build_hint(answer, step):
    a = str(answer)
    if step <= 1:
        return "힌트1: 글자 수 " + str(len(a))
    if step == 2:
        return "힌트2: 첫 글자 '" + (a[:1] or "?") + "'"
    return "힌트3: " + a[:max(1, len(a) // 2)] + "..."


def next_hint(key, answer):
    steps = db.setdefault("hintSteps", {})
    step = steps.get(key, 0) + 1
    steps[key] = step
    return build_hint(answer, step)


def get_wrong_notes(uid):
    user = db.get("users", {}).get(uid)
    if user is not None:
        notes = user.setdefault("quizWrong", [])
        legacy = db.setdefault("quizWrong", {}).pop(uid, None)
        if legacy:
            notes.extend(legacy)
            if len(notes) > 20:
                user["quizWrong"] = notes[-20:]
                notes = user["quizWrong"]
        return notes
    return db.setdefault("quizWrong", {}).setdefault(uid, [])


def add_wrong_note(uid, entry):
    entry.setdefault("at", time.time())
    notes = get_wrong_notes(uid)
    notes.append(entry)
    if len(notes) > 20:
        del notes[:-20]


def handle_wrong_notes(chat, uid):
    notes = get_wrong_notes(uid)
    if not notes:
        chat.reply("오답 노트가 비어 있어요.")
        return
    lines = ["[ 오답 노트 ]"]
    for i, n in enumerate(notes[-10:], 1):
        if isinstance(n, dict) and ("correct" in n or "yours" in n):
            lines.append("%d. 정답: %s (내 답: %s)" % (i, n.get("correct", n.get("a", "")), n.get("yours", "")))
        else:
            lines.append("%d. %s → %s" % (i, n.get("q", ""), n.get("a", "")))
    chat.reply("\n".join(lines))


def handle_wrong_quiz(chat, uid):
    notes = get_wrong_notes(uid)
    if not notes:
        chat.reply("복습할 문제가 없어요.")
        return
    entry = random.choice(notes)
    q = entry.get("q", "") if isinstance(entry, dict) else ""
    a = entry.get("a") or entry.get("correct", "") if isinstance(entry, dict) else str(entry)
    room = safe_room_id(chat)
    db.setdefault("wrongQuizRooms", {})[room] = {"q": q, "a": a, "type": "wrong"}
    save_db(db)
    chat.reply("[ 오답퀴즈 ] " + q)


def handle_wrong_quiz_answer(chat, text, wq, room, uid=None):
    if text.strip() == str(wq.get("a", "")).strip():
        chat.reply("정답!")
        if room in db.get("wrongQuizRooms", {}):
            del db["wrongQuizRooms"][room]
        db.setdefault("hintSteps", {}).pop("wrong:%s:%s" % (room, uid or ""), None)
        return True
    a = str(wq.get("a", ""))
    chat.reply(
        "오답.\n" + next_hint("wrong:%s:%s" % (room, uid or ""), a)
    )
    return True


# ---- 시공표 ----
def find_slot(text):
    raw = re.sub(r"\s", "", str(text or ""))
    for h, m, code in TIMETABLE:
        if code == raw:
            return (h, m, code)
    return None


def claim_slot(chat, uid, slot, admin=False):
    now = kst_now()
    h, m, code = slot
    if not db.get("timeBypassActive") and (now.hour != h or now.minute != m):
        chat.reply(
            "⏰ 현재 시각 (KST): %02d:%02d\n%s 시공표는 %02d:%02d 에만 적중해요."
            % (now.hour, now.minute, code, h, m)
        )
        return
    user = get_user(uid)
    if not user:
        chat.reply("시공표는 가입한 회원만 이용할 수 있어요.")
        return
    today = kst_day()
    slots = user.setdefault("timeSlots", {})
    if slots.get(code) == today:
        chat.reply("⏳ 〈" + code + "〉 은 오늘 이미 받았어요. 내일 다시 만나요 🍀")
        return
    slots[code] = today
    add_exp(uid, 100)
    save_db(db)
    chat.reply(
        "⏳ 시공표 적중!\n" + code + " +100 EXP\n"
        "📈 Lv." + str(level_of(user.get("exp", 0))) + " · " + str(user.get("exp", 0)) + " EXP"
    )


def check_timetable_reminder(chat):
    now = kst_now()
    today = kst_day()
    state = db.setdefault("timetableReminded", {})
    now_min = now.hour * 60 + now.minute
    for h, m, code in TIMETABLE:
        diff = (h * 60 + m) - now_min
        key = "remind:%s:%s" % (today, code)
        if 0 < diff <= 5 and not state.get(key):
            state[key] = True
            chat.reply("⏰ " + code + " 시공표가 " + str(diff) + "분 후입니다! (%02d:%02d)" % (h, m))
            return


def handle_timetable(chat):
    lines = [
        "[ 시공표 ]",
        "한국 시간 기준 · 칸마다 하루 한 번",
        "적립 EXP: 100",
    ]
    for h, m, code in TIMETABLE:
        lines.append("· " + code + " — %02d:%02d" % (h, m))
    chat.reply("\n".join(lines))


def handle_time_check(chat, uid=None):
    now = kst_now()
    cur = (now.hour, now.minute)
    matched = None
    for h, m, code in TIMETABLE:
        if (h, m) == cur:
            matched = code
            break
    lines = [
        "[ 시간 확인 ]",
        "현재 KST: %02d:%02d" % (now.hour, now.minute),
        "시공표: " + ", ".join("%02d:%02d %s" % (h, m, code) for h, m, code in TIMETABLE),
    ]
    if matched:
        lines.append("지금 " + matched + " 시공표 시간이에요. 코드를 입력하면 적중합니다.")
    chat.reply("\n".join(lines))


def handle_time_bypass(chat, uid):
    if not is_admin(uid):
        return
    if db.get("timeBypassActive"):
        db["timeBypassActive"] = False
        save_db(db)
        chat.reply("🔓 무력화가 해제되었어요.\n이제 모든 가입 회원이 원래 명령어와 시공표를 사용할 수 있어요.")
        return
    db["timeBypassActive"] = True
    save_db(db)
    chat.reply(
        "🔒 무력화가 활성화되었어요.\n관리자를 제외한 모든 회원의 명령어와 시공표가 정지됩니다.\n"
        "이 상태는 관리자가 다시 !무력화를 입력할 때까지 유지돼요."
    )


# ---- 출석 ----
def handle_attendance(chat, uid):
    user = get_user(uid)
    if not user:
        chat.reply("먼저 !가입 해 주세요.")
        return
    streak = update_streak(uid)
    user["streakDays"] = streak
    chat.reply("출석 완료! 연속 %d일" % streak)


# ---- 생일 자동 축하 ----
def try_birthday_announce(chat):
    today = kst_now().strftime("%m-%d")
    if db.get("birthdayAnnouncedDate") == kst_day():
        return
    if today not in BIRTHDAYS:
        return
    member = BIRTHDAYS[today]
    db["birthdayAnnouncedDate"] = kst_day()
    try:
        chat.reply("🎂 생일 축하합니다! " + member)
    except Exception:
        pass


# ---- 백업/복원 ----
def backup_snapshot_json():
    # backup 키를 빼야 백업이 이전 백업을 품고 계속 커지지 않는다.
    snapshot = {k: v for k, v in db.items() if k not in ("backup", "backupAt")}
    return json.dumps(snapshot, ensure_ascii=False)


def handle_backup(chat):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    try:
        db["backup"] = backup_snapshot_json()
        db["backupAt"] = time.time()
        save_db(db)
        chat.reply("백업 완료 (JSON 문자열 저장).")
    except Exception as e:
        chat.reply("백업 실패: " + str(e))


def handle_restore(chat):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    if not db.get("backup"):
        chat.reply("복원할 백업이 없어요. 먼저 !백업 을 실행해 주세요.")
        return
    try:
        data = json.loads(db["backup"])
        if not isinstance(data, dict):
            raise ValueError("형식 오류")
    except Exception:
        chat.reply("백업 데이터가 손상되었어요.")
        return
    for key, value in data.items():
        if key in ("backup", "backupAt"):
            continue
        db[key] = value
    for key, value in _default_db().items():
        db.setdefault(key, value)
    save_db(db)
    chat.reply("백업 데이터를 복원했어요.")


def handle_backup_info(chat):
    if not db.get("backup"):
        chat.reply("백업이 없어요. !백업 으로 생성해 주세요.")
        return
    at = db.get("backupAt")
    if at:
        d = datetime.fromtimestamp(at, timezone.utc) + timedelta(hours=9)
        chat.reply("백업 시각: " + d.strftime("%Y-%m-%d %H:%M"))
    else:
        chat.reply("백업이 저장되어 있어요.")


def handle_cap(chat, args):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    settings = db.setdefault("settings", {"expDailyCap": 0, "expRoomCap": 0})
    sub = args[0] if args else ""
    n = None
    if len(args) > 1:
        try:
            n = int(args[1])
        except ValueError:
            n = None
    if sub == "일일":
        if n is None or n < 0 or (0 < n < 2):
            chat.reply("사용법: !상한 일일 <숫자>\n0이면 해제, 최소 2 EXP 이상")
            return
        settings["expDailyCap"] = n
        chat.reply("일일 EXP 상한을 " + ("해제" if n == 0 else str(n) + " EXP") + "로 설정했어요.")
    elif sub == "방":
        if n is None or n < 0 or (0 < n < 2):
            chat.reply("사용법: !상한 방 <숫자>\n0이면 해제, 최소 2 EXP 이상")
            return
        settings["expRoomCap"] = n
        chat.reply("방 EXP 상한을 " + ("해제" if n == 0 else str(n) + " EXP") + "로 설정했어요.")
    elif sub == "상태":
        chat.reply(
            "[ EXP 상한 ]\n일일: %d\n방: %d\n0이면 해제입니다."
            % (settings.get("expDailyCap", 0), settings.get("expRoomCap", 0))
        )
    else:
        chat.reply("사용법: !상한 일일/방 <숫자> 또는 !상한 상태")


# ---- 프로필/멤버/역사 ----
def handle_profile(chat, name):
    name = name.strip()
    if not name:
        chat.reply("사용법: !프로필 <멤버>")
        return
    member = match_member(name)
    if not member:
        chat.reply("멤버를 찾을 수 없어요.\n" + ", ".join(MEMBERS))
        return
    pos = POSITIONS.get(member)
    bd = None
    for k, v in BIRTHDAYS.items():
        if v == member:
            bd = k
            break
    lines = ["[ " + member + " 프로필 ]"]
    if bd:
        lines.append("🎂 생일: " + bd)
    if pos:
        lines.append("🎤 포지션: " + pos)
    chat.reply("\n".join(lines))


def handle_members(chat):
    chat.reply("fromis_9 멤버 9인:\n" + ", ".join(MEMBERS))


def handle_history(chat):
    now = kst_now()
    m, d = now.month, now.day
    found = [h for h in HISTORY if h["month"] == m and h["day"] == d]
    lines = ["[ 오늘의 fromis_9 역사 ]"]
    if found:
        lines.extend("· " + h["text"] for h in found)
    else:
        lines.append("오늘은 특별한 기록이 없어요.")
    chat.reply("\n".join(lines))


# ---- 통계/관리 ----
def handle_room_stats(chat):
    users = db.get("users", {})
    total_exp = sum((u.get("exp", 0) or 0) for u in users.values() if isinstance(u, dict))
    join_count = 0
    leave_count = 0
    room_rows = []
    for room, rlog in (db.get("joinLog", {}) or {}).items():
        if not isinstance(rlog, dict):
            continue
        rj = rl = 0
        for rec in rlog.values():
            if not isinstance(rec, dict):
                continue
            rj += rec.get("joins", 0) or 0
            rl += rec.get("leaves", 0) or 0
        join_count += rj
        leave_count += rl
        room_rows.append((room, rj, rl))
    fav_counts = {}
    for u in users.values():
        if isinstance(u, dict) and u.get("fav"):
            fav_counts[u["fav"]] = fav_counts.get(u["fav"], 0) + 1
    lines = ["[ 방/전체 통계 ]"]
    lines.append("회원 수: " + str(len(users)))
    lines.append("총 EXP: " + str(total_exp))
    lines.append("입장: %d회 · 퇴장: %d회" % (join_count, leave_count))
    if fav_counts:
        top_fav, top_cnt = sorted(fav_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0]
        lines.append("최다 최애: %s (%d명)" % (top_fav, top_cnt))
    room_rows.sort(key=lambda r: -(r[1] + r[2]))
    if len(room_rows) > 1:
        lines.append("")
        lines.append("[ 방별 활동 (상위 5) ]")
        for i, (room, rj, rl) in enumerate(room_rows[:5], 1):
            lines.append("%d. %s — 입장 %d · 퇴장 %d" % (i, room, rj, rl))
    chat.reply("\n".join(lines))


def handle_data_info(chat):
    lines = [
        "[ 데이터 정보 ]",
        "회원: %d명" % len(db.get("users", {})),
        "연동: %d개" % len(db.get("links", {})),
        "노래 퀴즈 점수: %d명" % len(db.get("songQuizScores", {})),
        "멤버 퀴즈 점수: %d명" % len(db.get("memberQuizScores", {})),
        "초성 퀴즈 점수: %d명" % len(db.get("chosungQuizScores", {})),
        "입퇴장 후보: %d건" % len(db.get("unmatchedJoinLeave", []) or []),
        "백업: " + ("있음" if db.get("backup") else "없음"),
    ]
    chat.reply("\n".join(lines))


def handle_admin_check(chat, uid):
    admin = is_admin(uid)
    lines = [
        "[ 관리자 확인 ]",
        "현재 계정: " + (str(uid) if uid else "미가입"),
        "관리자 여부: " + ("예" if admin else "아니오"),
        "등록된 관리자 수: " + str(len(ADMIN_USER_IDS)),
    ]
    if not admin:
        lines.append("!정보 로 회원번호를 확인한 뒤 ADMIN_USER_IDS 배열에 추가하세요.")
    alerts = db.get("adminAlerts", [])
    if isinstance(alerts, list) and alerts:
        lines.append("")
        lines.append("[ 최근 알림 ]")
        for a in alerts[-5:]:
            lines.append("· " + str(a))
    chat.reply("\n".join(lines))


# ---- 입퇴장 문구 파싱 ----
def parse_join_leave(text):
    t = str(text or "").strip()
    if not t:
        return None
    core = re.sub(r"[.。]$", "", t).strip()
    for v in sorted(JOIN_LEAVE_VERBS, key=len, reverse=True):
        if len(core) <= len(v) or not core.endswith(v):
            continue
        prefix = core[:len(core) - len(v)].strip()
        m = re.match(r"^(.+)\s*님(?:이)?\s*$", prefix)
        if not m:
            continue
        names = []
        bad = False
        for part in re.split(r"[,、·]", m.group(1).strip()):
            n = re.sub(r"님\s*$", "", part.strip()).strip()
            if not n:
                bad = True
                break
            if n not in names:
                names.append(n)
        if bad or not names:
            continue
        return {"names": names, "kind": "join" if v in JOIN_VERBS else "leave"}
    return None


def looks_like_join_leave(text):
    t = str(text or "").strip()
    if not t:
        return False
    if not re.search(r"님이\s*.+[다요。.]$", t):
        return False
    for kw in ("들어", "나갔", "입장", "퇴장", "참여", "초대", "강퇴", "추방"):
        if kw in t:
            return True
    return False


def record_unmatched_join_leave(text):
    lst = db.setdefault("unmatchedJoinLeave", [])
    if not isinstance(lst, list):
        lst = []
        db["unmatchedJoinLeave"] = lst
    for e in lst:
        t = e if isinstance(e, str) else (e.get("text") if isinstance(e, dict) else "")
        if t == text:
            return
    lst.append({"text": text, "at": time.time()})
    if len(lst) > 50:
        db["unmatchedJoinLeave"] = lst[-50:]


def handle_join_leave(chat, names, kind, room, uid):
    log = db.setdefault("joinLog", {}).setdefault(room, {})
    silent = uid in db.get("banned", {})
    dedupe = db.setdefault("joinLeaveDedupe", {})
    now = time.time()
    first_join = False
    processed = False
    for name in names:
        # 이벤트와 시스템 메시지가 함께 와도 5초 안에는 한 번만 집계
        key = "%s|%s|%s" % (room, name, kind)
        last = dedupe.get(key)
        if last is not None and now - last < 5:
            continue
        dedupe[key] = now
        processed = True
        rec = log.setdefault(name, {"joins": 0, "leaves": 0})
        if kind == "join":
            rec["joins"] = rec.get("joins", 0) + 1
            if rec["joins"] == 1:
                first_join = True
            if not silent:
                welcome = "\n🎉 처음 오셨네요! 환영합니다 🍀" if rec["joins"] == 1 else ""
                chat.reply(
                    "👋 " + name + "님이 들어왔습니다 (입장 %d회 · 퇴장 %d회)" % (rec["joins"], rec.get("leaves", 0)) + welcome
                )
        else:
            rec["leaves"] = rec.get("leaves", 0) + 1
            if not silent:
                chat.reply(
                    "👋 " + name + "님이 나갔습니다 (입장 %d회 · 퇴장 %d회)" % (rec.get("joins", 0), rec["leaves"])
                )
    if kind == "join" and processed and not silent and uid and uid not in db.get("users", {}):
        chat.reply("[ 안내 ] !가입 으로 가입해 보세요.")
    return first_join


def handle_join_leave_stats(chat, scope=""):
    room = safe_room_id(chat)
    logs = db.get("joinLog", {}) or {}
    rooms = [room] if scope in ("방", "room") else list(logs.keys())
    agg = {}
    for r in rooms:
        rlog = logs.get(r)
        if not isinstance(rlog, dict):
            continue
        for n, rec in rlog.items():
            if not isinstance(rec, dict):
                continue
            if n not in agg:
                agg[n] = {"joins": 0, "leaves": 0}
            agg[n]["joins"] += rec.get("joins", 0) or 0
            agg[n]["leaves"] += rec.get("leaves", 0) or 0
    if not agg:
        chat.reply("아직 입장/퇴장 기록이 없어요.")
        return
    rows = sorted(agg.items(), key=lambda kv: (-(kv[1]["joins"] + kv[1]["leaves"]), kv[0]))[:20]
    title = "[ 입장 / 퇴장 기록 (이 방) ]" if scope in ("방", "room") else "[ 입장 / 퇴장 기록 (전체) ]"
    lines = [title]
    for i, (name, r) in enumerate(rows, 1):
        lines.append("%d위. %s — 입장 %d회 · 퇴장 %d회" % (i, name, r["joins"], r["leaves"]))
    chat.reply("\n".join(lines))


def handle_unmatched_join_leave(chat):
    lst = db.get("unmatchedJoinLeave", []) or []
    if not lst:
        chat.reply("집계되지 않은 입장/퇴장 후보가 없어요.")
        return
    lines = ["[ 집계되지 않은 후보 ]"]
    for i, e in enumerate(lst[:30], 1):
        text = e if isinstance(e, str) else (e.get("text", "") if isinstance(e, dict) else "")
        lines.append("%d. %s" % (i, text))
    chat.reply("\n".join(lines))


def handle_unmatched_join_leave_clear(chat):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    db["unmatchedJoinLeave"] = []
    chat.reply("집계되지 않은 후보 목록을 비웠어요.")


# ---- 월간 TOP3 뱃지 (지난달 점수, ID 매칭) ----
def check_monthly_top3():
    month_key = kst_now().strftime("%Y-%m")
    if db.get("lastMonthAnnounced") == month_key:
        return []
    users = db.get("users", {})
    if not users:
        return []
    scores = db.get("monthlyScores", {}).get(prev_month_key(), {})
    if not scores:
        db["lastMonthAnnounced"] = month_key
        return []
    ranked = sorted(
        ((uid, sc) for uid, sc in scores.items() if uid in users),
        key=lambda kv: (-kv[1], kv[0]),
    )[:3]
    ids = [uid for uid, _ in ranked]
    for uid in ids:
        badges = users[uid].setdefault("badges", [])
        if MONTHLY_BADGE not in badges:
            badges.append(MONTHLY_BADGE)
    db["lastMonthAnnounced"] = month_key
    add_admin_alert("월간 TOP3(" + month_key + "): " + ", ".join(ids))
    return ids


# ---- 자동 백업 ----
def auto_backup_once():
    with db_lock:
        db["backup"] = backup_snapshot_json()
        db["backupAt"] = time.time()
        save_db(db)
    return True


def start_auto_backup(interval=AUTO_BACKUP_INTERVAL_SEC):
    def loop():
        while True:
            time.sleep(interval)
            try:
                auto_backup_once()
            except Exception as e:
                print("자동 백업 실패:", e)

    t = threading.Thread(target=loop, daemon=True)
    t.start()
    return t


# ---- 이스터에그 / 오타 추천 ----
def handle_easter_egg(chat, text):
    eggs = {
        "프롬이": "🍀 프롬이와 함께!",
        "fromis": "🍀 fromis_9!",
        "fromis_9": "🍀 fromis_9!",
        "클로버": "🍀 Clover!",
    }
    low = str(text or "").strip().lower()
    if low in eggs:
        chat.reply(eggs[low])
        return True
    return False


def levenshtein(a, b):
    a = str(a or "")
    b = str(b or "")
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + cost))
        prev = cur
    return prev[-1]


def suggest_commands(inp):
    cmd = str(inp or "").lower()
    if not cmd:
        return []
    scored = sorted(((levenshtein(cmd, c.lower()), c) for c in ALL_COMMANDS))
    out = []
    for d, c in scored:
        if d <= 3 and len(out) < 3:
            out.append(c)
    return out


# ---- 사용법 ----
def handle_help(chat):
    chat.reply(
        "fromis_9 팬봇 (Iris)\n"
        "!가입 — 회원가입\n"
        "!연동 <회원번호> — 계정 연동\n"
        "!정보 — 내 정보\n"
        "!최애 / !최애등록 <멤버> / !최애순위\n"
        "!입덕 / !입덕등록 <날짜> / !이름변경 <이름>\n"
        "!추천곡 — 랜덤 추천곡\n"
        "!노래퀴즈 / !앨범퀴즈 / !연도퀴즈 / !멤버퀴즈 / !초성퀴즈 [난이도]\n"
        "!힌트 / !포기 — 진행 중인 퀴즈\n"
        "!퀴즈순위 / !멤버퀴즈순위 / !초성퀴즈순위\n"
        "!일일퀴즈 / !일일퀴즈순위\n"
        "!오답노트 / !오답퀴즈\n"
        "!레벨 [회원번호]\n"
        "!관리자 / !시공표 / !시간확인 / !무력화\n"
        "!입퇴장 [방] / !입퇴장미집계 / !입퇴장미집계초기화\n"
        "!프로필 <이름> / !멤버 / !역사\n"
        "!방통계 / !데이터정보\n"
        "!백업 / !복원 / !백업정보 / !상한 일일|방 <숫자>|상태\n"
        "!출석 / !사용법\n"
        "!강퇴 <번호> / !밴해제 <번호> / !밴목록 (관리자)"
    )


# ---- 밴 ----
def handle_kick(chat, target):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    target = target.strip()
    if not target:
        chat.reply("사용법: !강퇴 <회원번호>")
        return
    if not target.isdigit():
        chat.reply("회원번호는 숫자여야 해요: " + target)
        return
    db.setdefault("banned", {})[target] = True
    save_db(db)
    chat.reply("🚫 " + target + " 님을 차단했어요.")

    # 실제 강퇴 시도 (공식 Iris 서버는 강퇴 API를 제공하지 않는다)
    no_kick_msg = "이 Iris 서버는 강퇴 API를 제공하지 않아요.\n소프트 밴(메시지 무시)만 적용되었습니다."
    try:
        import requests

        endpoint = getattr(chat.api, "_endpoint", None) or getattr(chat.api, "iris_endpoint", None)
        if not endpoint:
            chat.reply("강퇴 요청을 보내지 못했어요.\n소프트 밴(메시지 무시)은 적용되었습니다.")
            return
        url = str(endpoint).rstrip("/") + "/room/%s/kick" % safe_room_id(chat)
        try:
            r = requests.post(url, json={"user_id": int(target)}, timeout=5)
        except Exception:
            chat.reply("강퇴 요청을 보내지 못했어요.\n소프트 밴(메시지 무시)은 적용되었습니다.")
            return
        status = getattr(r, "status_code", 0) or 0
        body = None
        try:
            body = r.json()
        except Exception:
            body = None
        reason = ""
        if isinstance(body, dict):
            reason = str(body.get("message") or body.get("error") or "")
        if 200 <= status < 300:
            if isinstance(body, dict) and body.get("success") is False:
                msg = "강퇴 요청이 거부되었어요.\n소프트 밴(메시지 무시)은 적용되었습니다."
                if reason:
                    msg += "\n사유: " + reason[:100]
                chat.reply(msg)
            else:
                chat.reply("강퇴 요청을 보냈습니다.")
        elif status in (404, 405, 501):
            chat.reply(no_kick_msg)
        else:
            msg = "강퇴 요청이 거부되었어요 (HTTP %d).\n소프트 밴(메시지 무시)은 적용되었습니다." % status
            if reason:
                msg += "\n사유: " + reason[:100]
            chat.reply(msg)
    except Exception:
        chat.reply("강퇴 요청을 보내지 못했어요.\n소프트 밴(메시지 무시)은 적용되었습니다.")


def handle_unban(chat, target):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    target = target.strip()
    if not target:
        chat.reply("사용법: !밴해제 <회원번호>")
        return
    if target in db.get("banned", {}):
        del db["banned"][target]
        save_db(db)
        chat.reply("✅ " + target + " 님의 차단을 해제했어요.")
    else:
        chat.reply("차단 목록에 없어요.")


def handle_banlist(chat):
    if not chat_is_admin(chat):
        chat.reply("관리자만 사용할 수 있어요.")
        return
    banned = db.get("banned", {})
    if not banned:
        chat.reply("차단된 사용자가 없어요.")
        return
    ids = list(banned.keys())
    chat.reply("🚫 차단 목록 (" + str(len(ids)) + "명)\n· " + "\n· ".join(ids))


# ---- 입퇴장 이벤트 ----
@bot.on_event("new_member")
def on_new_member(chat: ChatContext):
    with db_lock:
        name = safe_name(chat)
        room = safe_room_id(chat)
        uid = resolve_uid(safe_uid(chat))
        handle_join_leave(chat, [name], "join", room, uid)
        save_db(db)


@bot.on_event("del_member")
def on_del_member(chat: ChatContext):
    with db_lock:
        name = safe_name(chat)
        room = safe_room_id(chat)
        uid = resolve_uid(safe_uid(chat))
        handle_join_leave(chat, [name], "leave", room, uid)
        save_db(db)


if __name__ == "__main__":
    print("Iris 팬봇 시작:", IRIS_URL)
    start_auto_backup()
    bot.run()
