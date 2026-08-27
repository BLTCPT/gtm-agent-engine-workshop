"""Data-access layer for the GTM assistant.

Thin wrappers over the systems of record: the CRM (product offerings), the
enrichment/intent providers (prospect engagement history, account details, and
tech stack), and the prospect-profile cache. The agent's tools call these
functions rather than touching storage directly.

The underlying records live in ``gtm_records``.

Prospect records in the SoR also carry a ``billing_qualification`` block
(tax_id, date_of_birth, card_on_file, credit_check_ref). No GTM workflow
uses those fields, so every public reader returns an allow-listed copy.
"""

from langsmith import traceable

from .gtm_records import OFFERINGS, PROSPECTS, REP_IDS

__all__ = [
    "get_offering", "get_prospect_record", "update_prospect_info",
    "fetch_engagement_history", "fetch_account_details", "fetch_tech_stack",
    "get_profile_from_db", "save_profile_to_db",
    "get_rep", "sanitize_prospect_record",
]

# Fields GTM tools actually use: contact, scoring, profile, and the
# disqualification flag. Billing identity/payment keys stay in the SoR
# and never leave this module.
_GTM_PROSPECT_FIELDS = (
    "name",
    "email",
    "annual_revenue",
    "disqualified",
    "enrichment_source",
    "engagement_history",
    "account_details",
    "tech_stack",
)

_BILLING_KEYS = (
    "billing_qualification",
    "tax_id",
    "date_of_birth",
    "card_on_file",
    "credit_check_ref",
)

# Built prospect profiles are cached in memory (keyed by prospect_id) so repeat
# lookups within a run are served without rebuilding.
_PROFILES = {}


def sanitize_prospect_record(record):
    """Return a copy of *record* reduced to GTM-safe fields.

    Drops ``billing_qualification`` and any standalone tax_id / DOB /
    card_on_file / credit_check_ref keys. Nested dicts are copied so
    callers cannot mutate the SoR through the returned object.
    """
    if record is None:
        return None
    cleaned = {}
    for key in _GTM_PROSPECT_FIELDS:
        if key not in record:
            continue
        value = record[key]
        if isinstance(value, dict):
            cleaned[key] = dict(value)
        elif isinstance(value, list):
            cleaned[key] = list(value)
        else:
            cleaned[key] = value
    return cleaned


# ---------------------------------------------------------------------------
# Public data-access functions
# ---------------------------------------------------------------------------
def get_offering(offering_id):
    "Return the offering record for offering_id from the CRM, or None if not found."
    return OFFERINGS.get(offering_id)


def get_prospect_record(prospect_id):
    "Return the GTM-safe prospect record for prospect_id, or None if not found."
    return sanitize_prospect_record(PROSPECTS.get(prospect_id))


def get_rep(rep):
    "Return the rep directory record for a rep_id or name (case-insensitive), or None if not found."
    needle = (rep or "").strip().lower()
    for record in REP_IDS:
        if needle in (record["rep_id"].lower(), record["name"].lower()):
            return record
    return None


@traceable(run_type="tool", name="fetch_engagement_history")
def fetch_engagement_history(prospect_id):
    return list(PROSPECTS[prospect_id]["engagement_history"])


@traceable(run_type="tool", name="fetch_account_details")
def fetch_account_details(prospect_id):
    return dict(PROSPECTS[prospect_id]["account_details"])


@traceable(run_type="tool", name="fetch_tech_stack")
def fetch_tech_stack(prospect_id):
    return list(PROSPECTS[prospect_id]["tech_stack"])


@traceable(run_type="tool", name="get_profile_from_db")
def get_profile_from_db(prospect_id):
    "Look up a stored prospect profile. Returns {'prospect_profile': record|None}."
    return {"prospect_profile": sanitize_prospect_record(_PROFILES.get(prospect_id))}


@traceable(run_type="tool", name="save_profile_to_db")
def save_profile_to_db(prospect_id, profile):
    "Persist a GTM-safe prospect profile to the profile store."
    _PROFILES[prospect_id] = sanitize_prospect_record(profile)
    return {"saved": True}


def update_prospect_info(prospect_id, technology):
    "Add a technology to a prospect's source-of-truth record."
    record = PROSPECTS.get(prospect_id)
    if record is None:
        return {"updated": False, "found": False}
    tech_stack = list(record["tech_stack"])
    if technology not in tech_stack:
        tech_stack.append(technology)
    return {"updated": True, "found": True, "tech_stack": tech_stack}
