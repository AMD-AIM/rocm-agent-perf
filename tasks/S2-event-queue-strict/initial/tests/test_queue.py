import unittest
from src.counters import report

def event(eid, status, seq, attempt=1, job="task-a"):
    return dict(event_id=eid, job_id=job, attempt=attempt, seq=seq, kind=status)

class QueueTests(unittest.TestCase):
    def test_normal(self):
        events = [event("a","start",1),event("b","done",2)]
        self.assertEqual(report(events),dict(started=1,cancelled=0,succeeded=1,active=0))

    def test_event_replay(self):
        events = [event("a","start",1),event("a","start",1)]
        self.assertEqual(report(events),dict(started=1,cancelled=0,succeeded=0,active=1))

    def test_retry(self):
        events = [event("a","start",10),event("b","cancel",12),
                  event("c","start",1,2),event("d","done",3,2)]
        self.assertEqual(report(events),dict(started=2,cancelled=1,succeeded=1,active=0))

    def test_second_terminal(self):
        events = [event("a","start",1),event("b","cancel",2),event("c","cancel",3)]
        self.assertEqual(report(events),dict(started=1,cancelled=1,succeeded=0,active=0))
