import unittest
from unittest.mock import patch

from app.campaigns import CampaignProvider, classify_campaign_provider
from app.models import AIClipRequest
from engine import job_store


class CampaignProviderClassificationTests(unittest.TestCase):
    def test_whop_root_domain(self):
        self.assertEqual(classify_campaign_provider("https://whop.com/experience/example"), CampaignProvider.WHOP)

    def test_whop_subdomain(self):
        self.assertEqual(classify_campaign_provider("https://app.whop.com/example"), CampaignProvider.WHOP)

    def test_lookalike_domain_is_generic(self):
        self.assertEqual(classify_campaign_provider("https://whop.com.example.org/campaign"), CampaignProvider.GENERIC)

    def test_other_provider_is_generic_fallback(self):
        self.assertEqual(classify_campaign_provider("https://example.org/campaign"), CampaignProvider.GENERIC)


class AIClipRequestTests(unittest.TestCase):
    def test_campaign_fields_are_optional_for_existing_workflow(self):
        request = AIClipRequest(url="https://www.youtube.com/watch?v=example")
        self.assertIsNone(request.campaign_brief)

    def test_invalid_duration_range_is_rejected(self):
        with self.assertRaises(ValueError):
            AIClipRequest(url="https://example.com/video", min_duration=60, max_duration=30)


class PersistentJobStoreTests(unittest.TestCase):
    def test_create_update_and_read_job(self):
        import tempfile
        with tempfile.TemporaryDirectory() as directory:
            db_path = directory + "/jobs.sqlite3"
            with patch.dict("os.environ", {"AUTOCLIP_JOB_DB": db_path}):
                job_store.initialize()
                job_store.create("test-job", {"url": "https://example.com/video"})
                job_store.update("test-job", status="processing", progress=35, stage="transcribing", clips=[{"title": "Test"}])
                job = job_store.get("test-job")
                self.assertEqual(job["status"], "processing")
                self.assertEqual(job["progress"], 35)
                self.assertEqual(job["clips"][0]["title"], "Test")


if __name__ == "__main__":
    unittest.main()
