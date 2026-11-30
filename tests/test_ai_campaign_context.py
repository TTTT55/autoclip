import unittest
from unittest.mock import patch

from engine.ai_clipper import select_clips


class CampaignAwareSelectionTests(unittest.TestCase):
    def test_campaign_brief_is_included_in_selector_context(self):
        words = [
            {"start": float(i), "end": float(i) + 0.8, "text": f"word{i}."}
            for i in range(45)
        ]
        transcript = {"words": words}
        with patch("engine.ai_clipper._chat") as chat:
            chat.return_value = {
                "clips": [
                    {"id": 1, "score": 95, "title": "Relevant moment", "hook": "A strong hook", "reason": "Matches the brief"}
                ]
            }
            clips = select_clips(
                transcript,
                max_clips=1,
                min_duration=20,
                max_duration=30,
                campaign_context={
                    "title": "Launch campaign",
                    "brief": "Mention the free trial. Never claim guaranteed earnings.",
                },
            )
        self.assertTrue(clips)
        prompt = chat.call_args.args[0]
        self.assertIn("Mention the free trial", prompt)
        self.assertIn("Never claim guaranteed earnings", prompt)
        self.assertIn("CAMPAIGN CONTEXT", prompt)


if __name__ == "__main__":
    unittest.main()
