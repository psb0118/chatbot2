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
        self._timetable = list(main.TIMETABLE)

    def tearDown(self):
        main.TIMETABLE = self._timetable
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
        chat = FakeChat(uid="874728", text="유리구두")
        dq = {"date": main.kst_day(), "songIndex": 0, "hintStage": 0}
        main.db["users"] = {"874728": {"name": "t", "exp": 0, "level": 1, "badges": [], "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        res = main.handle_daily_quiz_answer(chat, "유리구두", dq, "874728")
        self.assertTrue(res)
        self.assertEqual(main.db["users"]["874728"]["dailyQuizDate"], main.kst_day())
        self.assertEqual(main.db["dailyQuizScores"]["874728"]["count"], 1)
        self.assertEqual(main.db["users"]["874728"]["exp"], 50)

    def test_daily_quiz_wrong(self):
        chat = FakeChat(uid="874728", text="wrong")
        dq = {"date": main.kst_day(), "songIndex": 0, "hintStage": 0}
        main.db["users"] = {"874728": {"name": "t", "exp": 0, "level": 1, "badges": [], "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        res = main.handle_daily_quiz_answer(chat, "wrong", dq, "874728")
        self.assertTrue(res)
        self.assertTrue(main.get_wrong_notes("874728"))
        # 두 번째 일반 채팅은 퀴즈가 가로채지 않는다
        self.assertFalse(main.handle_daily_quiz_answer(chat, "잡담", dq, "874728"))

    def test_daily_quiz_already_answered(self):
        dq = {"date": main.kst_day(), "songIndex": 0, "hintStage": 0}
        main.db["users"] = {"874728": {"name": "t", "exp": 0, "level": 1, "badges": [], "quizWrong": [], "streakDays": 0, "lastStreakDate": None, "dailyQuizDate": main.kst_day()}}
        chat = FakeChat(uid="874728")
        res = main.handle_daily_quiz_answer(chat, "유리구두", dq, "874728")
        self.assertTrue(res)
        self.assertTrue(any("이미 완료" in r for r in chat.replies))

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
        self.assertTrue(any("현재 KST" in r for r in chat.replies))
        self.assertEqual(main.db["users"]["874728"]["exp"], 0)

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
        jl = main.parse_join_leave("홍길동님이 들어왔습니다")
        self.assertEqual(jl, {"names": ["홍길동"], "kind": "join"})
        main.handle_join_leave(chat, jl["names"], jl["kind"], "r1", "10")
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["joins"], 1)
        self.assertTrue(any("들어왔습니다" in r for r in chat.replies))
        jl = main.parse_join_leave("홍길동님이 채팅방을 나갔습니다")
        self.assertEqual(jl["kind"], "leave")
        main.handle_join_leave(chat, jl["names"], jl["kind"], "r1", "10")
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["leaves"], 1)

    def test_join_leave_multi_and_stats(self):
        chat = FakeChat(uid="10", room="r1")
        jl = main.parse_join_leave("홍길동, 김철수님이 초대되었습니다")
        self.assertEqual(jl["names"], ["홍길동", "김철수"])
        main.handle_join_leave(chat, jl["names"], jl["kind"], "r1", "10")
        main.handle_join_leave_stats(chat, "방")
        self.assertTrue(any("입장 / 퇴장 기록" in r for r in chat.replies))

    def test_join_leave_banned_silent(self):
        main.db["banned"] = {"10": True}
        chat = FakeChat(uid="10", room="r1")
        jl = main.parse_join_leave("홍길동님이 들어왔습니다")
        main.handle_join_leave(chat, jl["names"], jl["kind"], "r1", "10")
        self.assertEqual(chat.replies, [])
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["joins"], 1)

    def test_unmatched_join_leave(self):
        text = "홍길동님이 입장하셨습니다"
        self.assertTrue(main.looks_like_join_leave(text))
        main.record_unmatched_join_leave(text)
        self.assertTrue(main.db["unmatchedJoinLeave"])
        chat = FakeChat(uid="10", room="r1")
        main.handle_unmatched_join_leave(chat)
        self.assertTrue(any("집계되지 않은 후보" in r for r in chat.replies))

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
        for key in ("links", "songQuizRooms", "songQuizScores",
                    "memberQuizScores", "chosungQuizScores", "unmatchedJoinLeave",
                    "roomExp", "settings", "timeBypassActive", "monthlyScores",
                    "lastChatAt", "hintSteps", "lastMonthAnnounced", "adminAlerts"):
            self.assertIn(key, db)

    def test_link_and_fav(self):
        main.db["users"] = {"100001": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                        "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        chat = FakeChat(uid="u1")
        main.handle_link(chat, "u1", ["100001"])
        self.assertEqual(main.db["links"]["u1"], "100001")
        main.handle_set_fav(chat, "100001", ["박지원"])
        self.assertEqual(main.db["users"]["100001"]["fav"], "박지원")
        main.handle_fav(chat, "100001")
        self.assertTrue(any("박지원" in r for r in chat.replies))

    def test_song_quiz_answer_and_hint(self):
        main.db["users"] = {"1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                   "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        chat = FakeChat(uid="1", room="r1")
        main.handle_song_quiz(chat, "1", "song", "easy")
        quiz = main.db["songQuizRooms"]["r1"]
        main.handle_song_quiz_hint(chat)
        self.assertTrue(any("추가 힌트 1" in r for r in chat.replies))
        answer = main.get_song_title(main.SONGS[quiz["songIndex"]])
        main.handle_song_quiz_answer(chat, answer, "1")
        self.assertNotIn("r1", main.db["songQuizRooms"])
        self.assertEqual(main.db["songQuizScores"]["1"]["correct"], 1)
        self.assertEqual(main.db["users"]["1"]["exp"], 5)

    def test_slot_claim(self):
        now = main.kst_now()
        main.db["users"] = {"1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                   "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        chat = FakeChat(uid="1", room="r1")
        main.claim_slot(chat, "1", ((now.hour + 1) % 24, now.minute, "X"))
        self.assertTrue(any("현재" in r and "(KST)" in r for r in chat.replies))
        chat.replies = []
        slot = (now.hour, now.minute, "NOW")
        main.claim_slot(chat, "1", slot)
        self.assertEqual(main.db["users"]["1"]["exp"], 100)
        self.assertTrue(any("적중" in r for r in chat.replies))
        chat.replies = []
        main.claim_slot(chat, "1", slot)
        self.assertTrue(any("이미 받았어요" in r for r in chat.replies))

    def test_cap_and_restore_and_admin_check(self):
        main.db["users"] = {"1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                   "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        main.record_activity("1")
        main.handle_backup(FakeChat(uid="874728"))
        main.db["users"]["1"]["exp"] = 999
        main.handle_restore(FakeChat(uid="874728"))
        self.assertEqual(main.db["users"]["1"]["exp"], 2)
        main.handle_cap(FakeChat(uid="874728"), ["일일", "2"])
        self.assertEqual(main.db["settings"]["expDailyCap"], 2)
        chat = FakeChat(uid="874728")
        main.handle_admin_check(chat, "874728")
        self.assertTrue(any("관리자 여부: 예" in r for r in chat.replies))

    def test_backup_does_not_nest_previous_backup(self):
        chat = FakeChat(uid="874728")
        main.handle_backup(chat)
        first = main.db["backup"]
        main.handle_backup(chat)
        second = main.db["backup"]
        parsed = main.json.loads(second)
        self.assertNotIn("backup", parsed)
        self.assertLess(len(second), len(first) + 500)

    def test_admin_only_commands(self):
        chat = FakeChat(uid="999")
        main.handle_cap(chat, ["일일", "100"])
        main.handle_restore(chat)
        main.handle_unmatched_join_leave_clear(chat)
        replies = "\n".join(chat.replies)
        self.assertEqual(replies.count("관리자만"), 3)

    def test_daily_quiz_hint_and_giveup(self):
        main.db["dailyQuizRooms"] = {"r1": {"date": main.kst_day(), "songIndex": 0, "hintStage": 0}}
        chat = FakeChat(uid="1", room="r1")
        main.handle_song_quiz_hint(chat)
        self.assertTrue(any("추가 힌트 1" in r for r in chat.replies))
        main.handle_song_quiz_give_up(chat)
        self.assertNotIn("r1", main.db["dailyQuizRooms"])
        self.assertTrue(any("퀴즈 종료" in r for r in chat.replies))

    def test_join_leave_dedupe(self):
        chat = FakeChat(uid="10", room="r1")
        jl = main.parse_join_leave("홍길동님이 들어왔습니다")
        main.handle_join_leave(chat, jl["names"], jl["kind"], "r1", "10")
        main.handle_join_leave(chat, jl["names"], jl["kind"], "r1", "10")
        self.assertEqual(main.db["joinLog"]["r1"]["홍길동"]["joins"], 1)

    def test_streak_syncs_user(self):
        main.db["users"] = {"1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                   "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        main.update_streak("1")
        self.assertEqual(main.db["users"]["1"]["streakDays"], 1)
        chat = FakeChat(uid="1")
        main.handle_info(chat, "1")
        self.assertTrue(any("연속 출석 1일" in r for r in chat.replies))

    def test_quiz_wrong_note_shared(self):
        main.db["users"] = {"1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                   "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        main.add_wrong_note("1", {"q": "q1", "correct": "a1", "yours": "x"})
        main.add_wrong_note("1", {"q": "q2", "correct": "a2", "yours": "y"})
        self.assertEqual(len(main.get_wrong_notes("1")), 2)
        self.assertNotIn("1", main.db.get("quizWrong", {}))

    def _run_kick_with_response(self, resp):
        fake = types.ModuleType("requests")
        fake.post = lambda *a, **k: resp
        old = sys.modules.get("requests")
        sys.modules["requests"] = fake
        try:
            chat = FakeChat(uid="874728", api=types.SimpleNamespace(iris_endpoint="http://127.0.0.1:3000"))
            main.handle_kick(chat, "123")
            return chat.replies
        finally:
            if old is None:
                sys.modules.pop("requests", None)
            else:
                sys.modules["requests"] = old

    def test_kick_404_explains_soft_ban(self):
        resp = types.SimpleNamespace(status_code=404, text="<html>Not Found</html>", json=lambda: (_ for _ in ()).throw(ValueError()))
        replies = self._run_kick_with_response(resp)
        self.assertTrue(any("강퇴 API를 제공하지 않아요" in r for r in replies))
        self.assertFalse(any("<html>" in r for r in replies))
        self.assertIn("123", main.db["banned"])

    def test_kick_error_response_message(self):
        resp = types.SimpleNamespace(status_code=500, text="", json=lambda: {"success": False, "message": "boom"})
        replies = self._run_kick_with_response(resp)
        self.assertTrue(any("HTTP 500" in r and "사유: boom" in r for r in replies))

    def test_kick_success_response(self):
        resp = types.SimpleNamespace(status_code=200, text="", json=lambda: {"success": True, "message": "Enqueued"})
        replies = self._run_kick_with_response(resp)
        self.assertTrue(any("강퇴 요청을 보냈습니다" in r for r in replies))

    def test_commands_not_spam_blocked(self):
        main.db["users"] = {"1": {"name": "t", "exp": 0, "level": 1, "badges": [],
                                   "quizWrong": [], "streakDays": 0, "lastStreakDate": None}}
        info_replies = 0
        for _ in range(main.SPAM_MAX_MSG + 3):
            c = FakeChat(uid="1", name="t", room="r1", text="!정보")
            main.on_message(c)
            info_replies += sum(1 for r in c.replies if "내 정보" in r)
        self.assertEqual(info_replies, main.SPAM_MAX_MSG + 3)
        self.assertIsNone(main.db["users"]["1"].get("msgWindowCount"))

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
