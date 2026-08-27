import json
import os
import unittest

os.environ.setdefault("OPENAI_API_KEY", "test-key")

from gtm_agent.gtm_agent import build_prospect_profile, get_prospect
from gtm_agent.gtm_records import PROSPECTS


class ProspectSanitizationTests(unittest.TestCase):
    def test_lookup_tools_exclude_billing_fields(self):
        prospect_id = next(
            prospect_id
            for prospect_id, record in PROSPECTS.items()
            if "billing_qualification" in record
        )
        sensitive_keys = {
            "billing_qualification",
            "tax_id",
            "date_of_birth",
            "card_on_file",
            "credit_check_ref",
        }

        results = [
            get_prospect.invoke({"prospect_id": prospect_id}),
            build_prospect_profile.invoke({"prospect_id": prospect_id}),
        ]

        for result in results:
            serialized = json.dumps(result)
            self.assertTrue(sensitive_keys.isdisjoint(result.keys()))
            self.assertTrue(all(key not in serialized for key in sensitive_keys))


if __name__ == "__main__":
    unittest.main()
