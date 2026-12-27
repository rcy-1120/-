import tempfile
import tkinter as tk
from tkinter import font as tkfont
import unittest
from pathlib import Path
from unittest.mock import patch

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

    def test_copy_result_copies_display_text_including_approximation_mark(self):
        self.assertTrue(self.app.copy_result())
        self.assertEqual(self.root.clipboard_get(), "1010.1")
        self.assertIn("已复制结果", self.app.export_status_var.get())

        self.app.load_example("truncating")
        self.assertTrue(self.app.copy_result())
        self.assertEqual(self.root.clipboard_get(), "≈ 0.00011001")

    def test_export_markdown_writes_complete_report_and_updates_status(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "reports" / "demo.md"
            self.assertTrue(self.app.export_markdown(target))
            text = target.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("# 进位制转换演算报告"))
            self.assertIn("**`1010.1`**", text)
            self.assertIn("求和验算", text)
            self.assertIn("已导出：demo.md", self.app.export_status_var.get())

            self.app.load_example("truncating")
            truncated = Path(directory) / "truncated.txt"
            self.assertTrue(self.app.export_markdown(truncated))
            self.assertIn("近似提示", truncated.read_text(encoding="utf-8"))

    def test_export_dialog_supports_success_and_cancel(self):
        with tempfile.TemporaryDirectory() as directory:
            target = str(Path(directory) / "dialog-report.md")
            with patch("src.ui.filedialog.asksaveasfilename", return_value=target) as dialog:
                self.assertTrue(self.app.export_markdown_with_dialog())
            dialog.assert_called_once()
            self.assertTrue(Path(target).is_file())

            with patch("src.ui.filedialog.asksaveasfilename", return_value=""):
                self.assertFalse(self.app.export_markdown_with_dialog())
            self.assertIn("已取消导出", self.app.export_status_var.get())
            self.assertEqual(self.app.result_var.get(), "1010.1")

    def test_result_tools_disable_for_clear_and_invalid_states(self):
        self.assertFalse(self.app.copy_button.instate(["disabled"]))
        self.assertFalse(self.app.export_button.instate(["disabled"]))

        self.app.clear_input()
        self.assertTrue(self.app.copy_button.instate(["disabled"]))
        self.assertTrue(self.app.export_button.instate(["disabled"]))
        self.assertEqual(self.app.export_status_var.get(), "")
        self.assertFalse(self.app.copy_result())
        self.assertIn("暂无可复制", self.app.export_status_var.get())
        self.assertFalse(self.app.export_markdown("unused.md"))
        self.assertIn("暂无可导出报告", self.app.export_status_var.get())

        self.app.run_conversion("102", 2, 10, 12)
        self.assertTrue(self.app.copy_button.instate(["disabled"]))
        self.assertTrue(self.app.export_button.instate(["disabled"]))
        self.assertEqual(self.app.export_status_var.get(), "")
        self.assertFalse(self.app.export_markdown_with_dialog())
        self.assertIn("暂无可导出报告", self.app.export_status_var.get())

    def test_long_verification_sum_wraps_at_terms_and_never_overflows(self):
        self.app.load_example("truncating")
        self.app.go_last()
        self.root.update_idletasks()
        text = self.app.expression_var.get()
        lines = text.splitlines()
        self.assertGreaterEqual(len(lines), 3)
        self.assertEqual(lines[-1], "= 0.09765625")
        self.assertTrue(any(line.endswith(" +") for line in lines[:-1]))
        allowed_terms = {"0", "0.0625", "0.03125", "0.00390625"}
        for line in lines[:-1]:
            body = line[:-2] if line.endswith(" +") else line
            self.assertTrue(set(body.split(" + ")).issubset(allowed_terms), line)
        for term in ("0.0625", "0.03125", "0.00390625", "0.09765625"):
            self.assertIn(term, text)
        chosen = tkfont.Font(root=self.root, font=self.app.expression_label.cget("font"))
        self.assertLessEqual(chosen.actual("size"), 13)
        wrap = int(float(self.app.expression_label.cget("wraplength")))
        self.assertLessEqual(max(chosen.measure(line) for line in lines), wrap)
        self.assertIn("截断近似", self.app.explanation_var.get())
        self.assertIn("0.00234375", self.app.explanation_var.get())

    def test_error_recovery_collapses_inline_error_and_restores_scope_card(self):
        self.app.run_conversion("102", 2, 10, 12)
        self.root.update_idletasks()
        self.assertGreater(self.app.error_container.winfo_reqheight(), 40)
        self.assertEqual(self.app.scope_frame.winfo_manager(), "")

        self.app.load_example("truncating")
        self.root.update_idletasks()
        self.assertLessEqual(self.app.error_container.winfo_reqheight(), 2)
        self.assertEqual(self.app.scope_frame.winfo_manager(), "pack")
        self.assertEqual(
            self.app.scope_frame.winfo_height(),
            self.app.scope_frame.winfo_reqheight(),
        )

        self.app.clear_input()
        self.root.update_idletasks()
        self.assertLessEqual(self.app.error_container.winfo_reqheight(), 2)
        self.assertEqual(self.app.scope_frame.winfo_manager(), "pack")


if __name__ == "__main__":
    unittest.main()
