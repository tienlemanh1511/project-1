import unittest

from storage import ScoreStorage


class ScoreStorageTests(unittest.TestCase):
    def test_update_keeps_the_highest_score(self):
        scores = ScoreStorage()

        self.assertEqual(scores.update(3), 3)
        self.assertEqual(scores.update(1), 3)
        self.assertEqual(scores.update(5), 5)

    def test_each_game_session_starts_with_a_fresh_best_score(self):
        first_session = ScoreStorage()
        first_session.update(4)

        second_session = ScoreStorage()

        self.assertEqual(second_session.high_score, 0)


if __name__ == "__main__":
    unittest.main()
