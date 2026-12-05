import csv
import io
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import func

from app.extensions import db
from app.models import CedulaApplication, CedulaRecord, MunicipalOffice, Payment, VerificationLog
from app.locations import BARANGAYS


MANILA = timezone(timedelta(hours=8))
MUNICIPAL_GROUP = "__municipal__"


class ReportService:
    @staticmethod
    def monthly_request_ranking(year):
        """Monthly submitted requests, using Manila dates and issuing barangay."""
        months = []
        for month in range(1, 13):
            start = datetime(year, month, 1, tzinfo=MANILA).astimezone(timezone.utc)
            end = (datetime(year+1, 1, 1, tzinfo=MANILA) if month == 12 else datetime(year, month+1, 1, tzinfo=MANILA)).astimezone(timezone.utc)
            counts = dict(db.session.query(MunicipalOffice.barangay, func.count(CedulaApplication.id)).join(
                CedulaApplication, CedulaApplication.office_id == MunicipalOffice.id).filter(
                MunicipalOffice.municipality == "Aborlan", MunicipalOffice.barangay.isnot(None),
                CedulaApplication.submitted_at >= start, CedulaApplication.submitted_at < end).group_by(MunicipalOffice.barangay).all())
            rows = sorted([{"name": name, "count": counts.get(name, 0)} for name in sorted(set(BARANGAYS) | set(counts))], key=lambda r: (-r["count"], r["name"]))
            highest = rows[0]["count"] if rows else 0
            months.append({"month": month, "label": date(year, month, 1).strftime("%B"), "total": sum(counts.values()),
                "highest": highest, "leaders": [r["name"] for r in rows if r["count"] == highest] if highest else [], "rows": rows})
        return {"year": year, "months": months}

    @staticmethod
    def analytics_years():
        current_year = datetime.now(MANILA).year
        first_application = db.session.query(func.min(CedulaApplication.submitted_at)).scalar()
        first_issue = db.session.query(func.min(CedulaRecord.issue_date)).scalar()
        first_year = min([current_year] + [value.year for value in (first_application, first_issue) if value])
        return list(range(current_year, first_year - 1, -1))

    @staticmethod
    def barangay_analytics(year=None, barangay="", month=None):
        """Count submitted requests and issuance events by issuing-office jurisdiction."""
        applications = CedulaApplication.query.join(MunicipalOffice).filter(
            MunicipalOffice.municipality == "Aborlan", CedulaApplication.submitted_at.isnot(None))
        records = CedulaRecord.query.join(MunicipalOffice).filter(MunicipalOffice.municipality == "Aborlan")
        if year is not None:
            start_month = month or 1
            end_year, end_month = (year + 1, 1) if not month or month == 12 else (year, month + 1)
            start = datetime(year, start_month, 1, tzinfo=MANILA).astimezone(timezone.utc)
            end = datetime(end_year, end_month, 1, tzinfo=MANILA).astimezone(timezone.utc)
            applications = applications.filter(CedulaApplication.submitted_at >= start, CedulaApplication.submitted_at < end)
            records = records.filter(CedulaRecord.issue_date >= date(year, start_month, 1), CedulaRecord.issue_date < date(end_year, end_month, 1))

        application_counts = dict(applications.with_entities(MunicipalOffice.barangay, func.count(CedulaApplication.id)).group_by(MunicipalOffice.barangay).all())
        issue_counts = dict(records.with_entities(MunicipalOffice.barangay, func.count(CedulaRecord.id)).group_by(MunicipalOffice.barangay).all())
        names = list(BARANGAYS) + sorted(name for name in set(application_counts) | set(issue_counts) if name and name not in BARANGAYS)
        rows = [{"key": name, "name": name, "applications": application_counts.get(name, 0), "issued": issue_counts.get(name, 0)} for name in names]
        rows.append({"key": MUNICIPAL_GROUP, "name": "Municipal treasury", "applications": application_counts.get(None, 0), "issued": issue_counts.get(None, 0)})
        maximum = max([max(row["applications"], row["issued"]) for row in rows], default=0)
        for row in rows:
            row["application_width"] = round(row["applications"] / (maximum or 1) * 100, 2)
            row["issued_width"] = round(row["issued"] / (maximum or 1) * 100, 2)

        if barangay:
            office_filter = MunicipalOffice.barangay.is_(None) if barangay == MUNICIPAL_GROUP else MunicipalOffice.barangay == barangay
            applications = applications.filter(office_filter)
            records = records.filter(office_filter)
        statuses = dict(applications.with_entities(CedulaApplication.status, func.count(CedulaApplication.id)).group_by(CedulaApplication.status).all())
        total_applications = sum(statuses.values())
        status_groups = [
            {"label": "In progress", "key": "processing", "count": sum(count for status, count in statuses.items() if status not in {"ISSUED", "REJECTED", "CANCELLED", "REVOKED"})},
            {"label": "Issued", "key": "issued", "count": statuses.get("ISSUED", 0)},
            {"label": "Rejected / cancelled", "key": "closed", "count": statuses.get("REJECTED", 0) + statuses.get("CANCELLED", 0)},
            {"label": "Revoked", "key": "revoked", "count": statuses.get("REVOKED", 0)},
        ]
        circumference, offset = 408.407, 0
        for group in status_groups:
            length = group["count"] / (total_applications or 1) * circumference
            group.update(length=round(length, 3), gap=round(circumference - length, 3), offset=round(-offset, 3))
            offset += length

        trend_year = year or datetime.now(MANILA).year
        trend_query = CedulaRecord.query.join(MunicipalOffice).filter(
            MunicipalOffice.municipality == "Aborlan", CedulaRecord.issue_date >= date(trend_year, 1, 1),
            CedulaRecord.issue_date < date(trend_year + 1, 1, 1))
        if barangay:
            trend_query = trend_query.filter(office_filter)
        month_column = func.extract("month", CedulaRecord.issue_date)
        months = {int(month): count for month, count in trend_query.with_entities(month_column, func.count(CedulaRecord.id)).group_by(month_column).all()}
        series = [{"label": date(trend_year, month, 1).strftime("%b"), "value": months.get(month, 0)} for month in range(1, 13)]
        chart_max = max(months.values(), default=0) or 1
        for index, point in enumerate(series):
            point.update(x=round(24 + 432 * index / 11, 2), y=round(140 - 120 * point["value"] / chart_max, 2))
        points = " ".join(f"{point['x']},{point['y']}" for point in series)
        return {"rows": rows, "maximum": maximum, "status_groups": status_groups,
            "review": statuses.get("SUBMITTED", 0) + statuses.get("UNDER_REVIEW", 0) + statuses.get("CORRECTION_REQUIRED", 0), "processing": statuses.get("FOR_PAYMENT", 0) + statuses.get("PAYMENT_SUBMITTED", 0) + statuses.get("APPROVED", 0), "applications": total_applications, "applicants": applications.with_entities(func.count(func.distinct(CedulaApplication.client_id))).scalar(),
            "issued": records.count(), "scope": "Municipal treasury" if barangay == MUNICIPAL_GROUP else barangay or "All issuing offices",
            "trend": {"year": trend_year, "series": series, "points": points, "area_points": f"24,140 {points} 456,140", "total": sum(months.values())}}

    @staticmethod
    def csv_safe(value):
        text = "" if value is None else str(value)
        return f"'{text}" if text[:1] in {"=", "+", "-", "@"} else text

    @staticmethod
    def summary(office_id=None):
        applications = db.session.query(CedulaApplication.status, func.count(CedulaApplication.id))
        payments = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.status == "CONFIRMED")
        records = CedulaRecord.query
        logs = VerificationLog.query
        if office_id is not None:
            applications = applications.filter(CedulaApplication.office_id == office_id)
            payments = payments.join(CedulaApplication).filter(CedulaApplication.office_id == office_id)
            records = records.filter(CedulaRecord.office_id == office_id)
            logs = logs.join(CedulaRecord).filter(CedulaRecord.office_id == office_id)
        statuses = dict(applications.group_by(CedulaApplication.status).all())
        revenue = payments.scalar()
        return {
            "applications": sum(statuses.values()),
            "statuses": statuses,
            "issued": records.count(),
            "valid": records.filter_by(status="VALID").filter(CedulaRecord.valid_until >= date.today()).count(),
            "revoked": records.filter_by(status="REVOKED").count(),
            "verifications": logs.count(),
            "revenue": revenue,
        }

    @staticmethod
    def issuance_trend(months=12, office_id=None):
        """Return a database-backed monthly issuance series for dashboard SVGs."""
        today = date.today()
        series = []
        for offset in range(months - 1, -1, -1):
            month_index = (today.year * 12 + today.month - 1) - offset
            year, zero_based_month = divmod(month_index, 12)
            month = zero_based_month + 1
            start = date(year, month, 1)
            end = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
            query = CedulaRecord.query.filter(CedulaRecord.issue_date >= start, CedulaRecord.issue_date < end)
            if office_id is not None:
                query = query.filter(CedulaRecord.office_id == office_id)
            value = query.count()
            series.append({"label": start.strftime("%b"), "value": value})

        chart_max = max([point["value"] for point in series], default=0) or 1
        left, right, top, bottom = 44, 770, 20, 180
        width = right - left
        height = bottom - top
        for index, point in enumerate(series):
            point["x"] = round(left + (width * index / max(len(series) - 1, 1)), 2)
            point["y"] = round(bottom - (height * point["value"] / chart_max), 2)
        points = " ".join(f"{point['x']},{point['y']}" for point in series)
        area_points = f"{left},{bottom} {points} {right},{bottom}"
        return {"series": series, "points": points, "area_points": area_points, "max": chart_max}

    @staticmethod
    def applications_csv(query):
        stream = io.StringIO()
        writer = csv.writer(stream)
        writer.writerow(["Reference", "Applicant", "Office", "Status", "Submitted", "Assessment"])
        for app in query.order_by(CedulaApplication.created_at.desc()).all():
            writer.writerow([ReportService.csv_safe(value) for value in [app.reference_number, app.client.user.full_name, app.office.name, app.status, app.submitted_at.isoformat() if app.submitted_at else "", str(app.assessed_amount)]])
        return stream.getvalue()
