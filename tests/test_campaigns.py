import unittest

from app.campaigns import CampaignProvider, classify_campaign_provider


class CampaignProviderClassificationTests(unittest.TestCase):
    def test_whop_root_domain(self):
        self.assertEqual(
            classify_campaign_provider("https://whop.com/experience/example"),
            CampaignProvider.WHOP,
        )

    def test_whop_subdomain(self):
        self.assertEqual(
            classify_campaign_provider("https://app.whop.com/example"),
            CampaignProvider.WHOP,
        )

    def test_lookalike_domain_is_generic(self):
        self.assertEqual(
            classify_campaign_provider("https://whop.com.example.org/campaign"),
            CampaignProvider.GENERIC,
        )

    def test_other_provider_is_generic_fallback(self):
        self.assertEqual(
            classify_campaign_provider("https://example.org/campaign"),
            CampaignProvider.GENERIC,
        )


if __name__ == "__main__":
    unittest.main()
