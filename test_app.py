import unittest

from app import clean_story


class CleanStoryTest(unittest.TestCase):
    def test_removes_reasoning(self):
        self.assertEqual(clean_story("<think>\nplan\n</think>\n\n## Hook\nBima"), "## Hook\nBima")

    def test_reasoning_cut_off_before_the_story(self):
        self.assertEqual(clean_story("<think>\nplan"), "")

    def test_plain_story_and_missing_content(self):
        self.assertEqual(clean_story(" Bima \n"), "Bima")
        self.assertEqual(clean_story(None), "")


if __name__ == "__main__":
    unittest.main()
