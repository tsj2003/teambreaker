"""Stripe billing client — revokes Net-30 terms when risk is CRITICAL. Mockable."""
import os
import uuid
from datetime import datetime, timezone
from typing import Dict, Any

USE_MOCKS = os.environ.get("USE_MOCKS", "True").lower() == "true"
STRIPE_API_KEY = os.environ.get("STRIPE_API_KEY", "")


def revoke_net30_terms(domain: str, reason: str) -> Dict[str, Any]:
    """Revoke Net-30 terms for a customer. Sets payment terms to 'due on receipt'.

    Returns a structured action receipt.
    """
    timestamp = datetime.now(timezone.utc).isoformat()

    if USE_MOCKS or not STRIPE_API_KEY:
        return {
            "action": "revoke_net30",
            "status": "SUCCESS",
            "mocked": True,
            "customer_domain": domain,
            "stripe_customer_id": f"cus_mock_{uuid.uuid4().hex[:14]}",
            "previous_terms": "net_30",
            "new_terms": "due_on_receipt",
            "invoice_policy_updated": True,
            "reason": reason,
            "executed_at": timestamp,
            "message": "Net-30 terms revoked. Account moved to Due on Receipt.",
        }

    # Live Stripe call (kept minimal for hackathon scope)
    try:
        import stripe  # type: ignore

        stripe.api_key = STRIPE_API_KEY
        customers = stripe.Customer.search(query=f'metadata["domain"]:"{domain}"')
        if not customers.data:
            return {
                "action": "revoke_net30",
                "status": "NOT_FOUND",
                "mocked": False,
                "customer_domain": domain,
                "executed_at": timestamp,
                "message": f"No Stripe customer found for domain {domain}.",
            }
        cust = customers.data[0]
        updated = stripe.Customer.modify(
            cust.id,
            metadata={"payment_terms": "due_on_receipt", "termbreaker_revoked_at": timestamp, "reason": reason},
        )
        return {
            "action": "revoke_net30",
            "status": "SUCCESS",
            "mocked": False,
            "customer_domain": domain,
            "stripe_customer_id": updated.id,
            "previous_terms": "net_30",
            "new_terms": "due_on_receipt",
            "invoice_policy_updated": True,
            "reason": reason,
            "executed_at": timestamp,
            "message": "Net-30 terms revoked via Stripe. Account moved to Due on Receipt.",
        }
    except Exception as e:
        return {
            "action": "revoke_net30",
            "status": "ERROR",
            "mocked": False,
            "customer_domain": domain,
            "executed_at": timestamp,
            "error": str(e),
            "message": "Stripe call failed; escalate to finance-ops.",
        }


def get_billing_status(domain: str) -> Dict[str, Any]:
    """Return current billing terms for a customer (mock)."""
    return {
        "customer_domain": domain,
        "current_terms": "net_30",
        "credit_limit_usd": 150000,
        "outstanding_balance_usd": 47300,
        "mocked": USE_MOCKS or not STRIPE_API_KEY,
    }
