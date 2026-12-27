import unittest

from src.step_state import StepState


class StepStateTests(unittest.TestCase):
    def test_initial_state_is_at_first_step(self):
        state = StepState(5)

        self.assertEqual(state.total_steps, 5)
        self.assertEqual(state.index, 0)
        self.assertEqual(state.current_step_number, 1)
        self.assertTrue(state.is_first)
        self.assertFalse(state.is_last)
        self.assertEqual(state.progress_text, "第 1 / 5 步")
        self.assertEqual(state.progress, 1 / 5)

    def test_next_moves_forward_and_stops_at_last_step(self):
        state = StepState(3)

        self.assertTrue(state.next())
        self.assertEqual(state.index, 1)
        self.assertTrue(state.next())
        self.assertEqual(state.index, 2)
        self.assertFalse(state.next())
        self.assertEqual(state.index, 2)
        self.assertTrue(state.is_last)

    def test_previous_moves_back_and_stops_at_first_step(self):
        state = StepState(3)
        state.go_to(2)

        self.assertTrue(state.previous())
        self.assertEqual(state.index, 1)
        self.assertTrue(state.previous())
        self.assertEqual(state.index, 0)
        self.assertFalse(state.previous())
        self.assertEqual(state.index, 0)

    def test_reset_returns_to_first_step(self):
        state = StepState(4)
        state.go_to(3)
        state.reset()
        self.assertEqual(state.index, 0)

    def test_go_to_accepts_any_valid_zero_based_index(self):
        state = StepState(4)
        state.go_to(2)
        self.assertEqual(state.index, 2)
        self.assertEqual(state.progress_text, "第 3 / 4 步")
        self.assertEqual(state.progress, 3 / 4)

    def test_go_to_rejects_invalid_indexes(self):
        state = StepState(3)
        for bad in (-1, 3, 99, True, 1.5, "1"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    state.go_to(bad)
        self.assertEqual(state.index, 0)

    def test_single_step_has_nowhere_to_move(self):
        state = StepState(1)
        self.assertTrue(state.is_first)
        self.assertTrue(state.is_last)
        self.assertFalse(state.next())
        self.assertFalse(state.previous())

    def test_total_steps_must_be_positive_integer(self):
        for bad in (0, -1, True, 2.5, "3"):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    StepState(bad)


if __name__ == "__main__":
    unittest.main()

