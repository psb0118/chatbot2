"""Smoke test for the Iris fan bot (no real Iris server required)."""

import os
import sys
import tempfile
import types
import unittest

# Fake iris module so main.py can be imported without irispy-client.
iris_mod = types.ModuleType("iris")


class FakeBot:
    def __init__(self, url):
        self.url = url

    def on_event(self, name):
        def decorator(func):
            return func
        return decorator

    def run(self):
        pass


class FakeChatContext:
    pass


iris_mod.Bot = FakeBot
iris_mod.ChatContext = FakeChatContext
sys.modules["iris"] = iris_mod

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import main  # noqa: E402


class FakeChat:
    def __init__(self, uid="1", name="tester", room="1", text="hi", api=None):
        self.sender = types.SimpleNamespace(id=uid, name=name)
        self.message = types.SimpleNamespace(msg=text)
        self.room = types.SimpleNamespace(id=room)
        self.api = api if api is not None else types.SimpleNamespace()
        self.replies = []

    def reply(self, msg, room_id=None, thread_id=None):
        self.replies.append(msg)


class SmokeTests(unittest.TestCase):
    def setUp(self):
        fd, path = tempfile.mkstemp(suffix=".json")
        os.close(fd)
        os.remove(path)
        main.DB_PATH = path
        main.db = main.load_db()
        main.db_lock = __import__("threading").Lock()

    def tearDown(self):
        try:
            os.remove(main.DB_PATH)
        except OSError:
            pass

    def test_safe_access(self):
        chat = FakeChat(uid="42", name="alice", room="7", text="hello")
        self.assertEqual(main.safe_uid(chat), "42")
        self.assertEqual(main.safe_name(chat), "alice")
        self.assertEqual(main.safe_text(chat), "hello")
        self.assertEqual(main.safe_room_id(chat), "7")

    def test_safe_access_missing(self):
        chat = types.SimpleNamespace()
        self.assertEqual(main.safe_uid(chat), "")
        self.assertEqual(main.safe_name(chat), "")
        self.assertEqual(main.safe_text(chat), "")
        self.assertEqual(main.safe_room_id(chat), "")

    def test_level_formula(self):
        self.assertEqual(main.level_of(0), 1)
        self.assertEqual(main.level_of(100), 2)
        self.assertEqual(main.level_of(400), 3)

    def test_command_routing_help(self):
        chat = FakeChat(uid="874728")
        main.handle_command(chat, "!사용법", "874728")
        self.assertTrue(any("팬봇" in r for r in chat.replies))

    def test_kick_non_numeric(self):
        chat = FakeChat(uid="874728")
        main.handle_kick(chat, "abc")
        self.assertTrue(any("숫자여야" in r for r in chat.replies))

    def test_kick_admin_only(self):
        chat = FakeChat(uid="999")
        main.handle_kick(chat, "123")
        self.assertTrue(any("관리자만" in r for r in chat.replies))

    def test_daily_quiz_correct(self):
        chat = FakeChat(uid="874728", text="2018-01-24")
        dq = {"date": main.kst_day(), "q": "fromis_9 데뷔일은? (YYYY-MM-DD)", "a": "2018-01-24", "answered": []}
        main.db["users"] = {"874728": {"name": "t", "exp": 0, "level": 1, "badges": [], "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        res = main.handle_daily_quiz_answer(chat, "2018-01-24", dq, "874728")
        self.assertTrue(res)
        self.assertIn("874728", dq["answered"])
        self.assertEqual(main.db["dailyQuizScores"]["874728"], 10)
        self.assertEqual(main.db["users"]["874728"]["exp"], 0)

    def test_daily_quiz_wrong(self):
        chat = FakeChat(uid="874728", text="wrong")
        dq = {"date": main.kst_day(), "q": "fromis_9 데뷔일은? (YYYY-MM-DD)", "a": "2018-01-24", "answered": []}
        main.db["users"] = {"874728": {"name": "t", "exp": 0, "level": 1, "badges": [], "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        res = main.handle_daily_quiz_answer(chat, "wrong", dq, "874728")
        self.assertTrue(res)
        self.assertTrue(main.db["quizWrong"]["874728"])

    def test_daily_quiz_already_answered(self):
        dq = {"date": main.kst_day(), "q": "q", "a": "a", "answered": ["874728"]}
        chat = FakeChat(uid="874728")
        res = main.handle_daily_quiz_answer(chat, "a", dq, "874728")
        self.assertFalse(res)

    def test_banned_user_ignored(self):
        uid = "777"
        main.db["banned"] = {uid: True}
        main.db["messageCount"] = 0
        chat = FakeChat(uid=uid, text="hello")
        main.on_message(chat)
        self.assertEqual(chat.replies, [])
        self.assertEqual(main.db["messageCount"], 0)

    def test_timetable_match(self):
        now = main.kst_now()
        main.TIMETABLE = [(now.hour, now.minute, "m")]
        chat = FakeChat(uid="874728")
        main.db["users"] = {"874728": {"name": "t", "exp": 0, "level": 1, "badges": [], "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        main.handle_time_check(chat, "874728")
        self.assertTrue(any("적중" in r for r in chat.replies))

    def test_profile(self):
        chat = FakeChat(uid="874728")
        main.handle_profile(chat, "박지원")
        self.assertTrue(any("메인보컬" in r for r in chat.replies))

    def test_members(self):
        chat = FakeChat(uid="874728")
        main.handle_members(chat)
        self.assertTrue(any("fromis_9 멤버" in r for r in chat.replies))

    def test_history(self):
        chat = FakeChat(uid="874728")
        main.handle_history(chat)
        self.assertTrue(len(chat.replies) == 1)

    def test_join_leave_parse(self):
        chat = FakeChat(uid="10", room="r1")
        ok = main.handle_join_leave(chat, "홍길동님이 들어왔습니다", "r1", "10")
        self.assertTrue(ok)
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["joins"], 1)
        self.assertTrue(any("들어왔습니다" in r for r in chat.replies))
        ok = main.handle_join_leave(chat, "홍길동님이 채팅방을 나갔습니다", "r1", "10")
        self.assertTrue(ok)
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["leaves"], 1)

    def test_join_leave_banned_silent(self):
        main.db["banned"] = {"10": True}
        chat = FakeChat(uid="10", room="r1")
        main.handle_join_leave(chat, "홍길동님이 들어왔습니다", "r1", "10")
        self.assertEqual(chat.replies, [])
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["joins"], 1)

    def test_unmatched_join_leave(self):
        chat = FakeChat(uid="10", room="r1")
        main.handle_join_leave(chat, "들어왔습니다", "r1", "10")
        self.assertTrue(main.db["unmatchedJoinLeave"]["r1"])

    def test_monthly_top3(self):
        prev = main.prev_month_key()
        cur = main.kst_now().strftime("%Y-%m")
        main.db["users"] = {
            "1": {"exp": 9999, "badges": []},
            "2": {"exp": 10, "badges": []},
            "3": {"exp": 20, "badges": []},
            "4": {"exp": 30, "badges": []},
        }
        # 지난달 점수: 누적 EXP 순위와 반대로 둔다
        main.db["monthlyScores"] = {
            prev: {"2": 50, "3": 300, "4": 100},
            cur: {"1": 9999},
        }
        ids = main.check_monthly_top3()
        self.assertEqual(ids, ["3", "4", "2"])
        self.assertIn("월간TOP3", main.db["users"]["3"]["badges"])
        self.assertIn("월간TOP3", main.db["users"]["4"]["badges"])
        self.assertNotIn("월간TOP3", main.db["users"]["1"]["badges"])
        self.assertEqual(main.check_monthly_top3(), [])

    def test_monthly_score_recorded(self):
        main.db["users"] = {
            "1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                  "quizWrong": [], "streakDays": 0, "lastStreakDate": None}
        }
        main.record_activity("1")
        month = main.kst_now().strftime("%Y-%m")
        self.assertEqual(main.db["monthlyScores"][month]["1"], 2)

    def test_auto_backup_once(self):
        main.db["messageCount"] = 3
        main.auto_backup_once()
        self.assertIsInstance(main.db["backup"], str)
        loaded = main.json.loads(main.db["backup"])
        self.assertEqual(loaded["messageCount"], 3)

    def test_schema_keys(self):
        db = main._default_db()
        for key in ("memberQuizScores", "chosungQuizScores", "unmatchedJoinLeave",
                    "roomExp", "monthlyScores", "lastChatAt", "hintSteps",
                    "lastMonthAnnounced", "adminAlerts"):
            self.assertIn(key, db)

    def test_signup_three_lines(self):
        chat = FakeChat(uid="77", name="neo")
        main.handle_signup(chat, "77")
        self.assertEqual(len(chat.replies), 1)
        self.assertEqual(chat.replies[0].count("\n") + 1, 3)

    def test_chat_cooldown(self):
        main.db["users"] = {
            "1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                  "quizWrong": [], "streakDays": 0, "lastStreakDate": None}
        }
        main.record_activity("1")
        main.record_activity("1")
        self.assertEqual(main.db["users"]["1"]["exp"], 2)
        main.db["lastChatAt"]["1"] = main.time.time() - 2
        main.record_activity("1")
        self.assertEqual(main.db["users"]["1"]["exp"], 4)

    def test_step_hints(self):
        chat = FakeChat(uid="1", room="r1")
        wq = {"q": "q", "a": "fromis9", "type": "song"}
        main.handle_wrong_quiz_answer(chat, "x", wq, "r1", "1")
        main.handle_wrong_quiz_answer(chat, "x", wq, "r1", "1")
        main.handle_wrong_quiz_answer(chat, "x", wq, "r1", "1")
        self.assertIn("힌트1", chat.replies[0])
        self.assertIn("힌트2", chat.replies[1])
        self.assertIn("힌트3", chat.replies[2])

    def test_spam_uses_user_window(self):
        main.db["users"] = {
            "1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                  "quizWrong": [], "streakDays": 0, "lastStreakDate": None,
                  "msgWindowStart": None, "msgWindowCount": 0}
        }
        for _ in range(main.SPAM_MAX_MSG):
            self.assertFalse(main.spam_blocked("1"))
        self.assertTrue(main.spam_blocked("1"))
        self.assertEqual(main.db["users"]["1"]["msgWindowCount"], main.SPAM_MAX_MSG + 1)
        self.assertNotIn("1", main.db["msgWindowStart"])


if __name__ == "__main__":
    unittest.main()
