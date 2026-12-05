from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.extensions import db
from app.models import PaymentAllocation, RemittanceReceipt, utcnow
from app.services.audit_service import AuditService

MANILA = timezone(timedelta(hours=8))
ZERO = Decimal("0.00")
RECIPIENTS = ("BARANGAY", "MUNICIPAL", "NATIONAL")


def money(value):
    try:
        amount = Decimal(str(value))
        if not amount.is_finite() or amount < 0 or amount > Decimal("999999999999.99") or amount != amount.quantize(Decimal("0.01")):
            raise ValueError("Enter a non-negative amount with at most two decimal places.")
        return amount.quantize(Decimal("0.01"))
    except (InvalidOperation, TypeError):
        raise ValueError("Enter a valid peso amount.") from None


class FinanceService:
    @staticmethod
    def allocate(payment, office, tax_amount, national_amount, cost_reference, actor):
        if payment.status != "CONFIRMED":
            raise ValueError("Confirm the payment before recording its allocation.")
        if payment.allocation:
            raise ValueError("This payment already has an allocation.")
        tax, national = money(tax_amount), money(national_amount)
        if tax <= 0 or tax > payment.amount or tax != payment.application.assessed_amount:
            raise ValueError("Allocate the assessed community tax amount. Extra confirmed funds remain unapplied for treasury reconciliation.")
        if national > tax or (national and not (cost_reference or "").strip()):
            raise ValueError("Provide the official printing/distribution cost reference; cost cannot exceed the allocated tax.")
        if not office.is_active or office.municipality != "Aborlan":
            raise ValueError("Select the actual collecting office in Aborlan.")
        local = tax - national
        barangay = (local / 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) if office.barangay else ZERO
        row = PaymentAllocation(payment=payment, collecting_office=office, collecting_barangay=office.barangay,
            tax_amount=tax, national_amount=national, barangay_amount=barangay, municipal_amount=local-barangay,
            cost_reference=(cost_reference or "").strip() or None, recorded_by_id=actor.id)
        db.session.add(row)
        db.session.flush()
        AuditService.record("PAYMENT_ALLOCATED", "treasury", row, {"payment_id": payment.id, "collecting_office_id": office.id,
            "tax": str(tax), "national": str(national), "barangay": str(barangay), "municipal": str(local-barangay), "basis": "RA7160_SEC164"})
        return row

    @staticmethod
    def shares(allocation):
        if not allocation:
            return []
        rows = []
        for recipient in RECIPIENTS:
            allocated = getattr(allocation, recipient.lower() + "_amount")
            received = sum((r.amount for r in allocation.receipts if r.recipient == recipient and not r.voided_at), ZERO)
            rows.append({"recipient": recipient, "allocated": allocated, "received": received, "balance": allocated-received,
                "status": ("No cost recorded" if recipient == "NATIONAL" else "Not applicable") if allocated == 0 else "Received" if received == allocated else "Partially received" if received else "Awaiting acknowledgment"})
        return rows

    @staticmethod
    def acknowledge(allocation, recipient, amount, reference, received_on, received_by, actor):
        if recipient not in RECIPIENTS:
            raise ValueError("Choose a valid receiving treasury.")
        amount = money(amount)
        if not reference.strip() or not received_by.strip():
            raise ValueError("Enter the acknowledgment reference and receiving officer.")
        confirmed = allocation.payment.confirmed_at or allocation.payment.created_at
        confirmed = (confirmed if confirmed.tzinfo else confirmed.replace(tzinfo=timezone.utc)).astimezone(MANILA).date()
        if received_on > datetime.now(MANILA).date() or received_on < confirmed:
            raise ValueError("The acknowledgment date must be between payment confirmation and today.")
        # An optimistic write serializes concurrent receipts, including on SQLite.
        allocation.version += 1
        db.session.flush()
        db.session.expire(allocation, ["receipts"])
        share = next(s for s in FinanceService.shares(allocation) if s["recipient"] == recipient)
        if amount <= 0 or amount > share["balance"]:
            raise ValueError("Acknowledgment must be greater than zero and cannot exceed the remaining share.")
        if any(r.recipient == recipient and r.reference == reference.strip() for r in allocation.receipts):
            raise ValueError("This acknowledgment reference is already recorded for this share.")
        row = RemittanceReceipt(allocation=allocation, recipient=recipient, amount=amount, reference=reference.strip(),
            received_on=received_on, received_by=received_by.strip(), recorded_by_id=actor.id)
        db.session.add(row)
        db.session.flush()
        AuditService.record("REMITTANCE_ACKNOWLEDGED", "treasury", row, {"amount": str(amount), "recipient": recipient, "reference": reference.strip()})
        return row

    @staticmethod
    def void(receipt, reason, actor):
        if receipt.voided_at or not reason.strip():
            raise ValueError("Enter a correction reason for an active acknowledgment.")
        receipt.allocation.version += 1
        db.session.flush()
        receipt.voided_at, receipt.voided_by_id, receipt.void_reason = utcnow(), actor.id, reason.strip()
        AuditService.record("REMITTANCE_VOIDED", "treasury", receipt, {"reason": reason.strip(), "amount": str(receipt.amount)})

    @staticmethod
    def summary(payments):
        totals = {key: ZERO for key in ("confirmed", "allocated", "received", "balance", "unallocated", "barangay", "municipal", "national")}
        for payment in payments:
            if payment.status != "CONFIRMED":
                continue
            totals["confirmed"] += payment.amount
            if payment.allocation:
                totals["allocated"] += payment.allocation.tax_amount
                for share in FinanceService.shares(payment.allocation):
                    totals["received"] += share["received"]
                    totals[share["recipient"].lower()] += share["received"]
        totals["balance"] = totals["allocated"] - totals["received"]
        totals["unallocated"] = totals["confirmed"] - totals["allocated"]
        return totals
