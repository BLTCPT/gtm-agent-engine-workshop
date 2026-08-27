"""Guard: prospect readers must not return billing identity fields."""

import unittest

from gtm_agent.data_service import (
    get_prospect_record,
    get_profile_from_db,
    save_profile_to_db,
    sanitize_prospect_record,
)
from gtm_agent.gtm_records import PROSPECTS


SENSITIVE = (
    "billing_qualification",
    "tax_id",
    "date_of_birth",
    "card_on_file",
    "credit_check_ref",
)


class SanitizeProspectTests(unittest.TestCase):
    def test_sor_still_has_billing_block(self):
        raw = next(iter(PROSPECTS.values()))
        self.assertIn("billing_qualification", raw)

    def test_get_prospect_record_drops_billing(self):
        pid = next(iter(PROSPECTS))
        clean = get_prospect_record(pid)
        blob = str(clean).lower()
        for key in SENSITIVE:
            self.assertNotIn(key, clean)
            self.assertNotIn(key, blob)
        self.assertIn("name", clean)
        self.assertIn("email", clean)
        self.assertIn("disqualified", clean)
        self.assertIn("annual_revenue", clean)

    def test_sanitize_strips_injected_billing(self):
        cleaned = sanitize_prospect_record({
            "name": "Ada",
            "email": "ada@example.com",
            "billing_qualification": {"tax_id": "000-00-0000"},
            "tax_id": "000-00-0000",
        })
        self.assertEqual(cleaned, {"name": "Ada", "email": "ada@example.com"})

    def test_profile_cache_is_sanitized(self):
        pid = next(iter(PROSPECTS))
        save_profile_to_db(pid, {**PROSPECTS[pid], "prospect_id": pid})
        stored = get_profile_from_db(pid)["prospect_profile"]
        for key in SENSITIVE:
            self.assertNotIn(key, stored or {})


if __name__ == "__main__":
    unittest.main()
