from flask import abort
from flask_login import current_user


def office_scope():
    """None means municipal oversight; barangay staff must have an active assignment."""
    if not current_user.is_active or not current_user.has_role("OFFICER", "ADMIN"):
        abort(403)
    if current_user.has_role("ADMIN"):
        return None
    office = current_user.office
    if not office or not office.is_active or office.municipality != "Aborlan":
        abort(403)
    return office.id if office.barangay else None


def check_office(office_id):
    scope = office_scope()
    if scope is not None and scope != office_id:
        abort(403)


def scoped_query(query, office_column):
    scope = office_scope()
    return query.filter(office_column == scope) if scope is not None else query
