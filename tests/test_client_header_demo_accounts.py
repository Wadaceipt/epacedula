import csv

import pytest

from app.extensions import db
from app.locations import BARANGAYS
from app.models import CedulaApplication, MunicipalOffice, Role, User
from seed import seed_barangay_demo_users
from tests.conftest import sign_in


def test_client_header_includes_all_services_and_no_sidebar(login_client):
    page = login_client.get('/client/applications/new').get_data(as_text=True)
    assert 'id="sidebar"' not in page
    assert 'data-toggle-sidebar' not in page
    assert 'id="clientHeaderNav"' in page
    for label in ['Dashboard', 'Request eCedula', 'My applications', 'My eCedulas', 'Payments',
                  'Verify a serial', 'Profile', 'Help center', 'Messages &amp; support']:
        assert label in page
    for label in ['Select issuing Office', 'Enter details', 'Review &amp; submit', 'Office processing', 'Issuance']:
        assert label in page
    assert 'Save and review' not in page
    assert 'data-details-proceed' in page and 'value="Verify"' in page


def test_staff_sidebar_is_retained(login_admin):
    page = login_admin.get('/admin/dashboard').get_data(as_text=True)
    assert 'id="sidebar"' in page
    assert 'id="clientHeaderNav"' not in page


def test_verify_saves_draft_then_explicit_submit(app, login_client):
    office = MunicipalOffice.query.filter_by(barangay='Poblacion').one()
    response = login_client.post('/client/applications/new', data={
        'office_id': office.id, 'purpose': 'Verified request', 'gross_receipts': '1000.50',
        'salaries': '250.75', 'income_other': '0', 'applicant_declaration': 'y'})
    assert response.status_code == 302
    item = CedulaApplication.query.filter_by(purpose='Verified request').one()
    assert item.status == 'DRAFT'
    page = login_client.get(response.location).get_data(as_text=True)
    assert 'data-request-step="3" aria-current="step"' in page
    assert '1000.50' in page and '250.75' in page
    login_client.post(f'/client/applications/{item.id}/submit')
    db.session.refresh(item)
    assert item.status == 'SUBMITTED'
    page = login_client.get(response.location).get_data(as_text=True)
    assert 'data-request-step="4" aria-current="step"' in page


def test_missing_office_or_declaration_does_not_save(app, login_client):
    office = MunicipalOffice.query.filter_by(barangay='Poblacion').one()
    for data in [dict(office_id=0, purpose='Missing office', applicant_declaration='y'),
                 dict(office_id=office.id, purpose='Missing declaration')]:
        assert login_client.post('/client/applications/new', data=data).status_code == 200
        assert not CedulaApplication.query.filter_by(purpose=data['purpose']).first()


def test_demo_accounts_are_unique_scoped_and_idempotent(app):
    existing = {u.id: (u.email, u.password_hash, u.office_id) for u in User.query.all()}
    count = User.query.count()
    first = seed_barangay_demo_users()
    db.session.commit()
    assert len(first) == len({r['email'] for r in first}) == len(BARANGAYS) == 19
    assert User.query.count() == count + 19
    for row in first:
        user = User.query.filter_by(email=row['email']).one()
        assert user.is_active and user.check_password(row['password'])
        assert user.office.barangay == row['barangay']
        assert {r.code for r in user.roles} == {'OFFICER'}
    second = seed_barangay_demo_users()
    db.session.commit()
    assert all(r['status'] == 'EXISTING - unchanged' for r in second)
    assert User.query.count() == count + 19
    assert {u.id: (u.email, u.password_hash, u.office_id) for u in User.query.filter(User.id.in_(existing)).all()} == existing
    changed = User.query.filter_by(email=first[0]['email']).one()
    changed.set_password('OwnerChangedPassword2026!')
    db.session.commit()
    rows = seed_barangay_demo_users()
    assert rows[0]['password'] == '' and changed.check_password('OwnerChangedPassword2026!')


def test_conflicting_demo_email_is_rejected_without_changes(app):
    user = User(email='barangay.apoaporawan@demo.epacedula.ph', first_name='Existing', last_name='User',
                roles=[Role.query.filter_by(code='ADMIN').one()])
    user.set_password('KeepExistingPassword2026!')
    db.session.add(user)
    db.session.commit()
    before = User.query.count()
    with pytest.raises(ValueError, match='different office or role'):
        seed_barangay_demo_users()
    assert User.query.count() == before
    assert user.check_password('KeepExistingPassword2026!') and user.office_id is None


def test_demo_cli_exports_credentials_and_preserves_file(app, tmp_path):
    output = tmp_path / 'barangays.csv'
    runner = app.test_cli_runner()
    result = runner.invoke(args=['seed-barangay-demo-users', '--output', str(output)])
    assert result.exit_code == 0, result.output
    with output.open(encoding='utf-8-sig', newline='') as handle:
        assert len(list(csv.DictReader(handle))) == 19
    original = output.read_bytes()
    result = runner.invoke(args=['seed-barangay-demo-users', '--output', str(output)])
    assert result.exit_code != 0 and output.read_bytes() == original


@pytest.mark.parametrize('barangay', BARANGAYS)
def test_each_demo_officer_login_is_office_scoped(app, client, barangay):
    row = next(r for r in seed_barangay_demo_users() if r['barangay'] == barangay)
    db.session.commit()
    response = sign_in(client, row['email'], row['password'])
    assert response.status_code == 200
    assert row['barangay'].encode() in response.data
    # The seeded municipal request belongs to a different issuing office.
    other = CedulaApplication.query.first()
    assert client.get(f'/municipal/applications/{other.id}').status_code == 403
