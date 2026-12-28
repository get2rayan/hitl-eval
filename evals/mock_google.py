"""A pretend Google for evals: a calendar with fixed busy blocks that records what is created.

It copies only the call chains that backend/tools.py makes, for the calendar and Gmail tools.
"""

from datetime import datetime

from backend.log import tlog


class _Request:
    """Google's request objects do nothing until .execute() is called."""

    def __init__(self, result):
        self._result = result

    def execute(self):
        return self._result


class MockGoogle:
    def __init__(self, busy=()):
        self.busy = list(busy)   # (start, end) pairs of timezone-aware datetimes
        self.created = []        # every event the agent really created
        self.created_drafts = [] # every draft the agent created
        self.sent_messages = []  # every draft/message the agent sent
        self._draft_seq = 0
        self._msg_seq = 0

    def calendar_service(self):
        return self

    def freebusy(self):
        return self

    def events(self):
        return self

    def query(self, body):
        # Like Google, report only the busy blocks that overlap the requested window.
        tlog(f"MockGoogle query called with body: {body}")
        lo = datetime.fromisoformat(body["timeMin"])
        hi = datetime.fromisoformat(body["timeMax"])
        busy = [{"start": s.isoformat(), "end": e.isoformat()}
                for s, e in self.busy if s < hi and lo < e]
        tlog(f"MockGoogle query returning busy blocks: {busy}")
        return _Request({"calendars": {"primary": {"busy": busy}}})

    def insert(self, calendarId, body, sendUpdates=None):
        tlog(f"MockGoogle insert called with calendarId={calendarId}, body={body}, sendUpdates={sendUpdates}")
        self.created.append({"sendUpdates": sendUpdates, "body": body})
        result = {"id": "evt1", "htmlLink": "https://calendar.example.com/evt1"}
        tlog(f"MockGoogle insert returning event: {result}")
        return _Request(result)

    # def insert(self, calendarId, body, sendUpdates=None):
    #     self.created.append({"sendUpdates": sendUpdates, "body": body})
    #     return _Request({"id": "evt1", "htmlLink": "https://calendar.example.com/evt1"})

    def gmail_service(self):
        return self

    def users(self):
        return self

    def drafts(self):
        return self

    def create(self, userId, body):
        self._draft_seq += 1
        draft_id = f"draft{self._draft_seq}"
        record = {"id": draft_id, "userId": userId, "body": body}
        self.created_drafts.append(record)
        tlog(f"MockGoogle draft.create called with userId={userId}, body={body}")
        tlog(f"MockGoogle draft.create returning draft: {{'id': '{draft_id}'}}")
        return _Request({"id": draft_id})

    def update(self, userId, id, body):
        record = {"id": id, "userId": userId, "body": body}
        for draft in self.created_drafts:
            if draft["id"] == id:
                draft["updated_body"] = body
                break
        tlog(f"MockGoogle draft.update called with userId={userId}, id={id}, body={body}")
        return _Request({"id": id})

    def send(self, userId, body):
        self._msg_seq += 1
        message_id = f"msg{self._msg_seq}"
        record = {"id": message_id, "draft_id": body.get("id"), "userId": userId, "body": body}
        self.sent_messages.append(record)
        tlog(f"MockGoogle draft.send called with userId={userId}, body={body}")
        tlog(f"MockGoogle draft.send returning message: {{'id': '{message_id}'}}")
        return _Request({"id": message_id})