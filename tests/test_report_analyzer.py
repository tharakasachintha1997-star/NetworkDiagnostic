import unittest
import report_analyzer


class TestReportAnalyzer(unittest.TestCase):

    def test_load_reports_returns_list(self):
        reports = report_analyzer.load_reports()
        self.assertIsInstance(reports, list)

    def test_version(self):
        self.assertEqual(report_analyzer.VERSION, "2.8")

    def test_reports_have_valid_scores(self):
        reports = report_analyzer.load_reports()

        for report in reports:
            if "quality_score" in report:
                score = report["quality_score"]
                self.assertIsInstance(score, (int, float))
                self.assertGreaterEqual(score, 0)
                self.assertLessEqual(score, 100)


if __name__ == "__main__":
    unittest.main(verbosity=2)
