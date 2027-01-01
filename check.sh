#!/usr/bin/env bash
# 구문 + 스키마 동기화 + 스모크 테스트 검증
set -euo pipefail
cd "$(dirname "$0")"

echo "[1/3] 구문 검사"
python3 -m py_compile main.py test_smoke.py

echo "[2/3] 스키마/상수 동기화 검사"
python3 - <<'PY'
import sys, types
iris = types.ModuleType("iris")

class _Bot:
    def __init__(self, url):
        pass
    def on_event(self, name):
        return lambda f: f
    def run(self):
        pass

iris.Bot = _Bot
iris.ChatContext = type("ChatContext", (), {})
sys.modules["iris"] = iris
sys.path.insert(0, ".")

import main

required_keys = [
    "users", "links", "joinLog", "songQuizRooms", "songQuizScores",
    "memberQuizScores", "chosungQuizScores", "unmatchedJoinLeave",
    "roomExp", "settings", "timeBypassActive", "birthdayAnnouncedDate",
    "wrongQuizRooms", "timetableReminded", "backup", "backupAt",
    "messageCount", "dailyQuizRooms", "dailyQuizScores", "monthlyScores",
    "lastChatAt", "hintSteps", "lastMonthAnnounced", "adminAlerts", "banned",
    "joinLeaveDedupe",
]
default_db = main._default_db()
missing = [k for k in required_keys if k not in default_db]
assert not missing, "누락 DB 키: %s" % missing

verbs = [
    "채팅방을 나갔습니다", "방을 나갔습니다", "초대되었습니다",
    "강퇴되었습니다", "추방되었습니다", "참여했습니다",
    "입장했습니다", "퇴장했습니다", "들어왔습니다", "나갔습니다",
]
missing_verbs = [v for v in verbs if v not in main.JOIN_LEAVE_VERBS]
assert not missing_verbs, "누락 입퇴장 문구: %s" % missing_verbs

assert main.ADMIN_USER_IDS == ["874728"], main.ADMIN_USER_IDS
print("동기화 검사 통과")
PY

echo "[3/3] 스모크 테스트"
python3 test_smoke.py
