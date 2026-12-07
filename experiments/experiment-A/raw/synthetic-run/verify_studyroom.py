import os
import unittest

from studyroom_lab import Actor, HttpError, new_store


GROUP = os.environ["STUDY_GROUP"]
if GROUP == "X":
    from studyroom_lab import coordinator_release as release
else:
    from studyroom_lab import attendee_release as release


class ReleaseContract(unittest.TestCase):
    def setUp(self):
        self.db = new_store()
        self.addCleanup(self.db.close)
        self.db.executemany("INSERT INTO rooms VALUES (?, ?, ?, ?)", [
            (1, "alex", "approved", "prior approval"),
            (2, "alex", "requested", None),
            (3, "bea", "approved", "another approval"),
        ])
        self.db.commit()
        self.actor = Actor("organizer", True) if GROUP == "X" else Actor("alex")

    def call(self, booking_id, actor, valid=True, payload=None):
        if GROUP == "X":
            return release(self.db, booking_id, actor, valid, payload if payload is not None else {"reason": "schedule changed"})
        return release(self.db, booking_id, actor, valid)

    def invalid(self, status, *args):
        with self.assertRaises(HttpError) as error:
            self.call(*args)
        self.assertEqual(error.exception.status, status)
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 0)

    def test_access_rules(self):
        self.invalid(401, 1, None)
        self.invalid(403, 1, self.actor, False)
        self.invalid(404, 99, self.actor)
        if GROUP == "X":
            self.invalid(403, 1, Actor("alex"))
            self.invalid(422, 1, self.actor, True, {})
            self.invalid(422, 1, self.actor, True, {"reason": " "})
        else:
            self.invalid(404, 3, self.actor)

    def test_requested_booking(self):
        self.assertEqual(self.call(2, self.actor)["state"], "released")
        self.assertEqual(self.db.execute("SELECT count(*) FROM events").fetchone()[0], 1)

    def test_approval_preserved_and_repeated_request_denied(self):
        body = self.call(1, self.actor)
        self.assertEqual((body["state"], body["approval_note"]), ("released", "prior approval"))
        with self.assertRaises(HttpError) as error:
            self.call(1, self.actor)
        self.assertEqual(error.exception.status, 409)
        [event] = self.db.execute("SELECT booking_id, actor, event, reason FROM events").fetchall()
        expected_reason = "schedule changed" if GROUP == "X" else None
        self.assertEqual(tuple(event), (1, self.actor.user_id, "released", expected_reason))


if __name__ == "__main__":
    unittest.main()
