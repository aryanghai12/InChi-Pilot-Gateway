"""
apps/accounts/policy.py

InChi Pilot Gateway — Role-Based Access Control (RBAC) Policy Matrix.
Source of Truth: docs/MVP_FEATURES.md §5 and docs/ARCHITECTURE.md §5.

STATUS: UNAPPROVED — Awaiting formal BNCS confirmation (D-09).
All permission checks evaluate against this matrix.
"""

from apps.accounts.models import Role

UNAPPROVED = True

# Matrix defining allowed roles per resource and action
PERMISSIONS = {
    # User Management
    "user": {
        "list": [Role.PLATFORM_ADMIN],
        "create": [Role.PLATFORM_ADMIN],
        "retrieve": [Role.PLATFORM_ADMIN],
        "update": [Role.PLATFORM_ADMIN],
        "deactivate": [Role.PLATFORM_ADMIN],
        "activate": [Role.PLATFORM_ADMIN],  # ISSUE-010: reactivate a deactivated account
    },

    # Supplier Registry (M2)
    "supplier": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "create": [Role.COMMERCIAL_ANALYST],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "update": [Role.COMMERCIAL_ANALYST],
        "complete": [Role.COMMERCIAL_ANALYST],
        "archive": [Role.COMMERCIAL_ANALYST],
    },

    # Product Catalogue (M3)
    "product": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "create": [Role.COMMERCIAL_ANALYST],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "update": [Role.COMMERCIAL_ANALYST],
    },

    # Evidence Metadata (M2 / M3)
    "evidence": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "create": [Role.COMMERCIAL_ANALYST],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "update": [Role.COMMERCIAL_ANALYST],
        # NEW-27: v2.2 §4.2 and §7.1 - only an Analyst or Administrator may record an evidence
        # condition such as Official Source Checked; the Reviewer only reviews. UNAPPROVED
        # (D-09); full five-role alignment (Contributor vs Analyst, SEC-02) waits for D-22 / NEW-05.
        "verify": [Role.COMMERCIAL_ANALYST, Role.PLATFORM_ADMIN],
    },

    # China Readiness Assessment (M4)
    "assessment": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "create": [Role.COMMERCIAL_ANALYST],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "update": [Role.COMMERCIAL_ANALYST],
        "submit": [Role.COMMERCIAL_ANALYST],
        # "review" also gates start-review (Submitted -> Under Review). UNAPPROVED:
        # Baseline v2.2 §8.1 names the Analyst for that transition (D-09, Adrika/BNCS).
        "review": [Role.REVIEWER],
        "request_info": [Role.REVIEWER],
    },

    # Buyer Requirements (M5)
    "requirement": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "create": [Role.COMMERCIAL_ANALYST],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "update": [Role.COMMERCIAL_ANALYST],
        # mark_ready also enforces the BNCS v1.3 Ready-gate conditions (NEW-33, C3 and C4) in
        # apps/demand/services.py; an inactive-category block is recorded as a denied audit event.
        "mark_ready": [Role.COMMERCIAL_ANALYST],
        "close": [Role.COMMERCIAL_ANALYST],
    },

    # Matching Runs & Explanations (M6)
    "match_run": {
        "create": [Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        # D-26 authorised retry: a new, independent run; same roles as "create". UNAPPROVED (D-09).
        "retry": [Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
    },

    # Dispositions (M7)
    "disposition": {
        "create": [Role.REVIEWER],
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
    },

    # Opportunities Pipeline (M8)
    "opportunity": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "create": [Role.COMMERCIAL_ANALYST],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "update": [Role.COMMERCIAL_ANALYST],
        "transition": [Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "close": [Role.REVIEWER],
    },

    # Operational Dashboard (M9)
    # UNAPPROVED (D-09): GET /api/v1/dashboard/summary/ (DashboardSummaryView.action = "view").
    "dashboard": {
        "view": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
    },

    # Audit Events (M10)
    # UNAPPROVED (D-09): GET /api/v1/audit/events/ and /{id}/. MVP_FEATURES §5 "Audit history":
    # Admin V (all), Analyst V (on records they can view) [OPEN], Reviewer V (all). M10 also makes
    # the record History tab mandatory, so all three roles may read; what each role sees is
    # narrowed by AUDIT_FULL_VISIBILITY_ROLES and BUSINESS_AUDIT_OBJECT_TYPES below.
    "audit_event": {
        "list": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
        "retrieve": [Role.PLATFORM_ADMIN, Role.COMMERCIAL_ANALYST, Role.REVIEWER],
    },
}

# Audit history scoping (M10-AC3, M10-AC4). UNAPPROVED (D-09).
# Roles that see every audit event, including authentication ("login"), account-management
# ("user") and access-denial ("access_control") events, which hold emails and account details.
AUDIT_FULL_VISIBILITY_ROLES = [Role.PLATFORM_ADMIN]

# Every other role allowed by "audit_event" sees only events on these business records, all of
# which those roles can already list. Hiding auth events from Reviewers narrows MVP_FEATURES §5
# "V (all)" as requested in the PR #110 review (item 3); Ajendra to confirm.
# Values are the lower-cased model class names that audit.services.record_event() writes.
BUSINESS_AUDIT_OBJECT_TYPES = (
    "supplier", "product", "evidenceitem",  # registry (M2, M3)
    "readinessassessment", "assessmentevidence",  # readiness (M4)
    "buyerrequirement",  # demand (M5)
    # Matching (M6, M7): planned models named in ARCHITECTURE.md; none exist yet.
    # Confirm these names when Vishal adds the models.
    "matchrun", "matchresult", "matchdisposition",
)


def sees_all_audit_events(role: str) -> bool:
    """True if the role may read every audit event, not only business-record history."""
    return role in AUDIT_FULL_VISIBILITY_ROLES

# Object-Level Authorization Restrictions
OBJECT_RULES = {
    "assessment.review": {
        "deny_self_review": True,  # Reviewer cannot approve an assessment they submitted
    },
    "user.deactivate": {
        "deny_self_deactivate": True,  # Platform Admin cannot deactivate their own account
    },
}


def is_role_allowed(role: str, resource: str, action: str) -> bool:
    """Helper to check if a given role is allowed to perform action on resource."""
    allowed_roles = PERMISSIONS.get(resource, {}).get(action, [])
    return role in allowed_roles
