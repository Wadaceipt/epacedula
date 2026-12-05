from sqlalchemy import or_

from app.models import CedulaApplication, ClientProfile, User, MunicipalOffice


class ApplicationRepository:
    @staticmethod
    def search(status=None, term=None, office_id=None, date_from=None, date_to=None):
        query = CedulaApplication.query
        if status:
            query = query.filter(CedulaApplication.status == status)
        if office_id:
            query = query.filter(CedulaApplication.office_id == office_id)
        if date_from:
            query = query.filter(CedulaApplication.created_at >= date_from)
        if date_to:
            query = query.filter(CedulaApplication.created_at < date_to)
        if term:
            literal = term.strip()[:120].replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            wildcard = f"%{literal}%"
            query = query.join(ClientProfile, CedulaApplication.client_id == ClientProfile.id).join(User, ClientProfile.user_id == User.id).filter(
                or_(
                    CedulaApplication.reference_number.ilike(wildcard, escape="\\"),
                    User.first_name.ilike(wildcard, escape="\\"),
                    User.last_name.ilike(wildcard, escape="\\"),
                    (User.first_name + " " + User.last_name).ilike(wildcard, escape="\\"),
                    User.email.ilike(wildcard, escape="\\"),
                    ClientProfile.barangay.ilike(wildcard, escape="\\"),
                    ClientProfile.purok.ilike(wildcard, escape="\\"),
                    ClientProfile.street.ilike(wildcard, escape="\\"),
                    CedulaApplication.purpose.ilike(wildcard, escape="\\"),
                )
            )
        return query

    @staticmethod
    def for_client(client_id):
        return CedulaApplication.query.filter_by(client_id=client_id).order_by(CedulaApplication.created_at.desc())
