import unittest
from datetime import date
from xml.etree import ElementTree as ET

from charts import DAY, calendar, chart, streaks


class ChartTests(unittest.TestCase):
    today = date(2026, 12, 30)

    def test_streak(self):
        t = self.today
        days = {t-i*DAY: 3 for i in (1, 2, 5, 6, 7)}
        self.assertEqual(streaks(days, t), (2, 3))
        self.assertEqual(streaks(days, t+DAY), (0, 3))
        days[t] = 1
        self.assertEqual(streaks(days, t), (3, 3))

    def test_graphs(self):
        ET.fromstring(chart("LeetCode", [(self.today, 1000)]))
        svg = ET.fromstring(calendar("Codeforces", {}, self.today))
        self.assertEqual(len(svg.findall(".//{*}title")), 365)
