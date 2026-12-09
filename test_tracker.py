from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
import sqlite3
import tempfile
import unittest

from tracker import import_snapshots, initialize, main, report

HEADER = "platform,account,external_id,title,observed_at,views\n"


class TrackerTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.addCleanup(self.db.close)
        initialize(self.db)

    def load(self, lines):
        return import_snapshots(self.db, StringIO(HEADER + lines))

    def test_sample_and_repeatable_import(self):
        with Path(__file__).with_name("example.csv").open(encoding="utf-8", newline="") as source:
            example = source.read()
        for _ in range(2):
            self.assertEqual(import_snapshots(self.db, StringIO(example)), 4)
        output = StringIO()
        report(self.db, output, platform="YouTube")
        self.assertIn("240,60", output.getvalue())
        self.assertNotIn("facebook", output.getvalue())

    def test_revisions_at_equivalent_time_replace_existing_snapshot(self):
        self.load("YouTube,Tech,001,Demo,2026-12-01T09:00:00Z,10\n")
        self.load("youtube,Tech,001,Demo,2026-12-01T15:00:00+06:00,12\n")
        self.assertEqual(self.db.execute("SELECT views FROM snapshots").fetchall(), [(12,)])

    def test_invalid_row_rolls_back_the_batch(self):
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            self.load("youtube,Tech,a,Demo,2026-12-01T09:00:00Z,4\n"
                      "youtube,Tech,b,Demo,2026-12-02T09:00:00Z,-1\n")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM posts").fetchone(), (0,))

    def test_first_snapshot_has_no_delta_and_corrections_can_be_negative(self):
        self.load("youtube,Tech,a,Demo,2026-12-01T09:00:00Z,10\n")
        self.assertIsNone(self.db.execute("SELECT views_since_previous FROM latest_post_metrics").fetchone()[0])
        self.load("youtube,Tech,a,Demo,2026-12-02T09:00:00Z,7\n")
        self.assertEqual(self.db.execute("SELECT views_since_previous FROM latest_post_metrics").fetchone(), (-3,))

    def test_report_neutralizes_formula_like_titles(self):
        self.load("youtube,Tech,a,=1+1,2026-12-01T09:00:00Z,10\n")
        output = StringIO()
        report(self.db, output)
        self.assertIn(",'=1+1,", output.getvalue())

    def test_read_only_report_does_not_create_a_database(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "missing.db"
            with redirect_stderr(StringIO()) as output:
                self.assertEqual(main(["--db", str(path), "report"]), 1)
            self.assertIn("error:", output.getvalue())
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()
