"""Run: python3 tools/test_update_prs.py"""
import unittest
from datetime import date

from update_prs import UpdateError, date_range, render

INDEX = '<li data-summary="2 merged pull requests in 1 public projects: x"><span>2 merged PRs · 1 projects</span>'
WRITEUP = """2 merged pull requests in 1 public projects, from
<dd>2 pull requests in 1 projects, 1&ndash;2 Dec 2026</dd><dd>As of 3 Dec 2026. Rest.</dd>
<a href="https://github.com/a/b/pull/1">#1</a> <a href="https://github.com/a/b/pull/2">#2</a>
      <!-- oss:recent -->
      <!-- /oss:recent -->
      <!-- oss:open -->
      <!-- /oss:open -->"""
TODAY = date(2027, 1, 5)


def pr(repo, number, merged=None, opened=False, title="t"):
    return {"repo": repo, "number": number, "title": title, "open": opened, "merged": merged,
            "url": f"https://github.com/{repo}/pull/{number}"}


BASE = [pr("a/b", 1, date(2026, 12, 1)), pr("a/b", 2, date(2026, 12, 2))]


class Render(unittest.TestCase):
    def test_no_change_keeps_date(self):
        self.assertEqual(render(INDEX, WRITEUP, BASE, {}, TODAY), (INDEX, WRITEUP))

    def test_new_merge(self):
        prs = BASE + [pr("c/d", 9, date(2027, 1, 4), title='<script>"x"</script>')]
        index, writeup = render(INDEX, WRITEUP, prs, {}, TODAY)
        self.assertIn("3 merged PRs · 2 projects", index)
        self.assertIn("3 merged pull requests in 2 public projects", index)
        self.assertIn("1 Dec 2026 &ndash; 4 Jan 2027", writeup)
        self.assertIn("As of 5 Jan 2027.", writeup)
        self.assertIn("d #9</a>: &lt;script&gt;", writeup)
        self.assertNotIn("<script>", writeup)
        self.assertNotIn("b #1</a>", writeup)  # already written up by hand
        # a second run on a later day changes nothing
        self.assertEqual(render(index, writeup, prs, {}, date(2027, 2, 1)), (index, writeup))

    def test_written_up_pr_leaves_recent(self):
        prs = BASE + [pr("c/d", 9, date(2027, 1, 4))]
        index, writeup = render(INDEX, WRITEUP, prs, {}, TODAY)
        writeup = '<a href="https://github.com/c/d/pull/9">#9</a>' + writeup
        self.assertNotIn("Recently merged", render(index, writeup, prs, {}, TODAY)[1])

    def test_open_then_closed_unmerged(self):
        index, writeup = render(INDEX, WRITEUP, BASE + [pr("c/d", 9, opened=True)], {"c/d#9": "my note"}, TODAY)
        self.assertIn("d #9</a>: my note", writeup)
        self.assertEqual(index, INDEX)
        writeup = render(index, writeup, BASE + [pr("c/d", 9)], {}, TODAY)[1]
        self.assertNotIn("In review", writeup)

    def test_refuses_drop_and_missing_marker(self):
        with self.assertRaises(UpdateError):
            render(INDEX, WRITEUP, BASE[:1], {}, TODAY)
        self.assertIn("1 merged PRs", render(INDEX, WRITEUP, BASE[:1], {}, TODAY, allow_drop=True)[0])
        with self.assertRaises(UpdateError):
            render(INDEX, WRITEUP.replace("<!-- /oss:open -->", ""), BASE, {}, TODAY)

    def test_date_range(self):
        self.assertEqual(date_range(date(2026, 11, 3), date(2026, 12, 2)), "3 Nov &ndash; 2 Dec 2026")
        self.assertEqual(date_range(TODAY, TODAY), "5 Jan 2027")


if __name__ == "__main__":
    unittest.main()
