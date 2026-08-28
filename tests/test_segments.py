import unittest

from techvideo.segments import pause_for, split_script, spoken_key


class SegmentTests(unittest.TestCase):
    def test_every_punctuation_clause_is_separate_and_text_is_preserved(self) -> None:
        source = "先看堆，它存对象；再看栈，它存栈帧。真的？是的！"
        result = split_script(source)
        self.assertEqual(
            [item.text for item in result],
            ["先看堆，", "它存对象；", "再看栈，", "它存栈帧。", "真的？", "是的！"],
        )
        self.assertEqual(spoken_key(source), spoken_key("".join(item.text for item in result)))
        self.assertEqual([item.id for item in result], [f"seg-{i:03d}" for i in range(1, 7)])

    def test_technical_dots_and_decimal_commas_are_not_false_boundaries(self) -> None:
        source = "java.lang.Object 在 JDK 8.0 中，不是 1,000 个区域。"
        result = split_script(source)
        self.assertEqual(
            [item.text for item in result],
            ["java.lang.Object 在 JDK 8.0 中，", "不是 1,000 个区域。"],
        )

    def test_closing_quote_stays_with_clause(self) -> None:
        result = split_script("他说：“方法区不是元空间。”然后继续。")
        self.assertEqual(result[0].text, "他说：")
        self.assertEqual(result[1].text, "“方法区不是元空间。”")
        self.assertEqual(result[2].text, "然后继续。")

    def test_pause_follows_final_punctuation(self) -> None:
        self.assertEqual(100, pause_for("共享，"))
        self.assertEqual(260, pause_for("结束。”"))
        self.assertEqual(300, pause_for("为什么？"))


if __name__ == "__main__":
    unittest.main()
