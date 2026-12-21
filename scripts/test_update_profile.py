import unittest
from update_profile import parse_atcoder, parse_codechef, parse_leetcode, refresh, render, replace_region, START, END


class ProfileTests(unittest.TestCase):
    def test_atcoder(self):
        sample = """<table><tr><th>Rank</th><td>37,346th</td></tr><tr><th>Rating</th><td><span>416</span></td></tr>
        <tr><th>Highest Rating</th><td>416 — 8 Kyu</td></tr><tr><th>Rated Matches</th><td>16</td></tr></table>"""
        result = parse_atcoder(sample)
        self.assertEqual(result, {"rating": 416, "max_rating": 416, "rank": "8 Kyu", "global_rank": 37346, "contests": 16})

    def test_codechef(self):
        result = parse_codechef('<div class="rating-number">1498</div><small>(Highest Rating 1501)</small>')
        self.assertEqual(result, {"rating": 1498, "max_rating": 1501, "stars": "2★"})

    def test_leetcode(self):
        result = parse_leetcode({"data": {"matchedUser": {"profile": {"ranking": 123}, "submitStatsGlobal": {
            "acSubmissionNum": [{"difficulty": "All", "count": 30}, {"difficulty": "Easy", "count": 10}]}},
            "userContestRanking": {"rating": 1451.6, "attendedContestsCount": 7}}})
        self.assertEqual(result["solved"], 30)
        self.assertEqual(result["contest_rating"], 1452)

    def test_missing_sources_fail(self):
        for parser, payload in [(parse_atcoder, "<html>Blocked</html>"), (parse_codechef, "Blocked"), (parse_leetcode, {"errors": []})]:
            with self.assertRaises(ValueError):
                parser(payload)

    def test_failure_preserves_snapshot(self):
        data = {"codeforces": {"rating": 1200, "updated": "Old"}}
        def fail():
            raise ValueError("temporarily unavailable")
        n = refresh(data, {"codeforces": fail, "atcoder": lambda: {"rating": 400}})
        self.assertEqual(n, 1)
        self.assertEqual(data["codeforces"], {"rating": 1200, "updated": "Old"})
        self.assertEqual(data["atcoder"]["rating"], 400)

    def test_readme_injection_is_repeatable(self):
        original = f"Intro\n{START}\nold\n{END}\nRest\n"
        result = replace_region(original, render({}))
        self.assertEqual(result, replace_region(result, render({})))
        self.assertTrue(result.startswith("Intro"))
        self.assertTrue(result.endswith("Rest\n"))
        self.assertIn("AtCoder", result)
        with self.assertRaises(ValueError):
            replace_region("missing markers", "text")


if __name__ == "__main__":
    unittest.main()
