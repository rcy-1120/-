import tkinter as tk
import unittest

from src.ui import ConverterApp, display_expression


class UiSmokeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = tk.Tk()
        cls.root.withdraw()
        cls.app = ConverterApp(cls.root)

    @classmethod
    def tearDownClass(cls):
        cls.app.close()

    def setUp(self):
        self.app.load_example("binary_fraction")
        self.root.update_idletasks()

    def test_default_scene_is_converted_and_presented(self):
        result = self.app.current_result
        self.assertIsNotNone(result)
        self.assertEqual(result.result, "1010.1")
        self.assertEqual(self.app.result_var.get(), "1010.1")
        self.assertEqual(len(result.steps), 11)
        self.assertEqual(self.app.state.index, 0)
        self.assertEqual(self.app.step_title_var.get(), "第 1 次除基")

    def test_navigation_updates_step_labels_and_button_states(self):
        self.assertTrue(self.app.go_previous_button.instate(["disabled"]))

        self.assertTrue(self.app.go_next())
        self.assertEqual(self.app.state.index, 1)
        self.assertEqual(self.app.step_title_var.get(), "第 2 次除基")
        self.assertFalse(self.app.go_previous_button.instate(["disabled"]))

        self.assertTrue(self.app.go_previous())
        self.assertEqual(self.app.state.index, 0)
        self.assertTrue(self.app.go_previous_button.instate(["disabled"]))

        self.assertTrue(self.app.go_last())
        self.assertEqual(self.app.state.index, len(self.app.current_result.steps) - 1)
        self.assertTrue(self.app.go_next_button.instate(["disabled"]))
        self.assertEqual(self.app.step_title_var.get(), "求和验算")

        self.app.reset_steps()
        self.assertEqual(self.app.state.index, 0)

    def test_truncated_conversion_exposes_approximation_banner(self):
        ok = self.app.run_conversion("0.1", 10, 2, 8)

        self.assertTrue(ok)
        self.assertEqual(self.app.result_var.get(), "≈ 0.00011001")
        self.assertIn("近似", self.app.truncated_var.get())
        self.assertTrue(self.app.current_result.truncated)

    def test_invalid_input_shows_message_and_clears_step_state(self):
        ok = self.app.run_conversion("102", 2, 10, 12)

        self.assertFalse(ok)
        self.assertIsNone(self.app.state)
        self.assertIsNone(self.app.current_result)
        self.assertEqual(self.app.last_error.code, "INVALID_DIGIT")
        self.assertIn("无效", self.app.error_var.get())
        self.assertEqual(self.app.result_var.get(), "—")
        self.assertTrue(self.app.go_next_button.instate(["disabled"]))
        self.assertTrue(self.app.go_previous_button.instate(["disabled"]))

    def test_play_toggle_starts_and_stops_without_waiting(self):
        self.app.run_conversion("10", 10, 2, 12)

        self.app.toggle_play()
        self.assertTrue(self.app.is_playing)
        self.assertEqual(self.app.play_button_var.get(), "暂停")
        self.app.toggle_play()
        self.assertFalse(self.app.is_playing)
        self.assertEqual(self.app.play_button_var.get(), "自动播放")

    def test_reaching_last_step_stops_playback(self):
        self.app.run_conversion("10", 10, 2, 12)
        self.app.toggle_play()
        self.app.state.go_to(len(self.app.current_result.steps) - 2)
        self.app.go_next()
        self.assertFalse(self.app.is_playing)

    def test_example_button_request_populates_controls(self):
        self.app.load_example("hex_fraction")

        self.assertEqual(self.app.input_var.get(), "A.8")
        self.assertEqual(self.app.current_result.result, "1010.1")
        self.assertIn("16", self.app.source_var.get())
        self.assertIn("2", self.app.target_var.get())

    def test_clear_then_valid_conversion_recovers_full_ui(self):
        self.app.clear_input()

        self.assertIsNone(self.app.current_result)
        self.assertIsNone(self.app.state)
        self.assertEqual(self.app.result_var.get(), "—")
        self.assertEqual(self.app.input_var.get(), "")
        self.assertTrue(self.app.go_next_button.instate(["disabled"]))
        self.assertEqual(self.app.scope_frame.winfo_manager(), "pack")

        self.app.input_var.set("255")
        self.app.source_var.set("10 · 十进制")
        self.app.target_var.set("16 · 十六进制")
        self.assertTrue(self.app.convert_now())
        self.assertEqual(self.app.result_var.get(), "FF")
        self.assertEqual(self.app.state.index, 0)
        self.assertEqual(self.app.scope_frame.winfo_manager(), "pack")

    def test_button_invoke_uses_the_same_navigation_path(self):
        self.assertTrue(self.app.go_next_button.invoke())
        self.assertEqual(self.app.state.index, 1)
        self.assertTrue(self.app.go_previous_button.invoke())
        self.assertEqual(self.app.state.index, 0)
        self.assertTrue(self.app.go_next_button.invoke())
        self.assertFalse(self.app.current_result is None)
        self.app.reset_button.invoke()
        self.assertEqual(self.app.state.index, 0)

    def test_display_expression_breaks_only_at_semantic_boundaries(self):
        division = "4095 ÷ 16 = 255 …… 余 15（F）"
        self.assertEqual(display_expression(division), division)
        self.assertEqual(
            display_expression("0.5 × 2 = 1 → 取整 1，余下 0"),
            "0.5 × 2 = 1\n→ 取整 1，余下 0",
        )
        self.assertEqual(
            display_expression("8 + 0 + 2 + 0 + 0.5 = 10.5"),
            "8 + 0 + 2 + 0 + 0.5\n= 10.5",
        )


if __name__ == "__main__":
    unittest.main()
