import unittest

from mannerly.precheck import judge

ME = {"me"}


def issue(**kw):
    base = {
        "state": "OPEN", "author": {"login": "reporter"}, "body": "It crashes.",
        "labels": {"nodes": [{"name": "bug"}]}, "assignees": {"totalCount": 0},
        "closedByPullRequestsReferences": {"totalCount": 0},
        "comments": {"totalCount": 0, "nodes": []}, "timelineItems": {"nodes": []},
    }
    base.update(kw)
    return base


def comment(login, body):
    return {"author": {"login": login}, "body": body}


class Judge(unittest.TestCase):
    def test_workable(self):
        self.assertIsNone(judge(issue(), ME))

    def test_closed_and_assigned(self):
        self.assertEqual(judge(issue(state="CLOSED"), ME), "closed")
        self.assertEqual(judge(issue(assignees={"totalCount": 1}), ME), "has an assignee")

    def test_linked_pr(self):
        tl = {"nodes": [{"__typename": "CrossReferencedEvent",
                         "source": {"__typename": "PullRequest", "number": 7, "state": "OPEN", "author": {"login": "x"}}}]}
        self.assertIn("#7", judge(issue(timelineItems=tl), ME))

    def test_closed_pr_by_someone_else_does_not_block(self):
        tl = {"nodes": [{"__typename": "CrossReferencedEvent",
                         "source": {"__typename": "PullRequest", "number": 7, "state": "CLOSED", "author": {"login": "x"}}}]}
        self.assertIsNone(judge(issue(timelineItems=tl), ME))

    def test_intent_comment(self):
        c = {"totalCount": 1, "nodes": [comment("helper", "I'm working on a fix for this")]}
        self.assertIn("intends", judge(issue(comments=c), ME))

    def test_own_comments_ignored(self):
        c = {"totalCount": 1, "nodes": [comment("me", "I'll open a PR")]}
        self.assertIsNone(judge(issue(comments=c), ME))

    def test_maintainer_says_fixed(self):
        c = {"totalCount": 1, "nodes": [comment("maint", "This was fixed in main, thanks")]}
        self.assertIn("resolved", judge(issue(comments=c), ME))

    def test_waiting_on_reporter(self):
        c = {"totalCount": 1, "nodes": [comment("maint", "Could you please share a minimal repro?")]}
        self.assertIn("reporter", judge(issue(comments=c), ME))

    def test_labels(self):
        self.assertIn("label", judge(issue(labels={"nodes": [{"name": "needs-info"}]}), ME))
        self.assertIn("help wanted", judge(issue(), ME, require_label="help wanted"))


if __name__ == "__main__":
    unittest.main()
