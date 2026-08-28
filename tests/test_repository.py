import json
from pathlib import Path
import unittest

from techvideo.segments import split_script


ROOT = Path(__file__).resolve().parents[1]


class RepositoryTests(unittest.TestCase):
    def test_json_schemas_parse(self) -> None:
        schemas = sorted((ROOT / "schemas").glob("*.json"))
        self.assertGreaterEqual(len(schemas), 4)
        for schema in schemas:
            with self.subTest(schema=schema.name):
                self.assertIsInstance(json.loads(schema.read_text(encoding="utf-8")), dict)

    def test_example_scene_references_real_segments_and_keeps_anchor(self) -> None:
        example = ROOT / "examples" / "jvm-runtime"
        segments = split_script(example.joinpath("script/review.md").read_text(encoding="utf-8"))
        valid = {item.id for item in segments}
        scene = json.loads(example.joinpath("scene_plan.json").read_text(encoding="utf-8"))
        prior_objects: set[str] | None = None
        previous_end = 0
        for event in scene["events"]:
            self.assertIn(event["from_segment"], valid)
            self.assertIn(event["through_segment"], valid)
            start_number = int(event["from_segment"].split("-")[1])
            end_number = int(event["through_segment"].split("-")[1])
            self.assertEqual(previous_end + 1, start_number)
            self.assertGreaterEqual(end_number, start_number)
            previous_end = end_number
            object_ids = {item["id"] for item in event["objects"]}
            self.assertIn("jvm-shell", object_ids)
            if prior_objects is not None:
                self.assertTrue(prior_objects & object_ids)
            prior_objects = object_ids
        self.assertEqual("seg-001", scene["events"][0]["from_segment"])
        self.assertEqual(segments[-1].id, scene["events"][-1]["through_segment"])


if __name__ == "__main__":
    unittest.main()
