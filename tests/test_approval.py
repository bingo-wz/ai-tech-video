from pathlib import Path
import tempfile
import unittest

from techvideo.approval import (
    approve_script,
    record_review,
    script_hash,
    verify_approval,
    verify_review_record,
)
from techvideo.errors import ApprovalError


class ApprovalTests(unittest.TestCase):
    def test_full_hash_approval_and_invalidation(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            review = root / "review.md"
            approved = root / "approved.md"
            receipt = root / "approval.json"
            review.write_text("堆是线程共享的。\n", encoding="utf-8")
            editorial = record_review(
                review,
                root / "review.json",
                humanizer_skill="test-humanizer",
                humanizer_version="1",
                fact_checked_by="tester",
            )
            digest = script_hash(review.read_text(encoding="utf-8"))
            result = approve_script(
                review,
                approved,
                receipt,
                confirmation=digest,
                approved_by="tester",
                editorial_record=editorial,
            )
            self.assertEqual(digest, result["script_sha256"])
            self.assertEqual(digest, verify_approval(approved, receipt)["script_sha256"])

            approved.write_text("堆不是线程共享的。\n", encoding="utf-8")
            with self.assertRaises(ApprovalError):
                verify_approval(approved, receipt)

    def test_wrong_or_short_hash_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            review = root / "review.md"
            review.write_text("待确认。", encoding="utf-8")
            editorial = record_review(
                review,
                root / "review.json",
                humanizer_skill="test-humanizer",
                humanizer_version="1",
                fact_checked_by="tester",
            )
            with self.assertRaises(ApprovalError):
                approve_script(
                    review,
                    root / "approved.md",
                    root / "approval.json",
                    confirmation=script_hash("待确认。")[:12],
                    approved_by="tester",
                    editorial_record=editorial,
                )

    def test_humanizer_and_fact_check_record_is_bound_to_draft(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            review = root / "review.md"
            record_path = root / "review.json"
            review.write_text("方法区是逻辑概念。\n", encoding="utf-8")
            result = record_review(
                review,
                record_path,
                humanizer_skill="qu-ai-wei",
                humanizer_version="v0.9.0",
                fact_checked_by="tester",
                sources=["https://example.invalid/spec"],
            )
            self.assertEqual("qu-ai-wei", result["humanizer"]["skill"])
            self.assertEqual(
                result["review_sha256"],
                verify_review_record(review, record_path)["review_sha256"],
            )
            review.write_text("方法区可能是逻辑概念。\n", encoding="utf-8")
            with self.assertRaises(ApprovalError):
                verify_review_record(review, record_path)


if __name__ == "__main__":
    unittest.main()
