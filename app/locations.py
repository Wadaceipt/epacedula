"""Aborlan address directory. Only source-backed names are preloaded."""
from flask_wtf import FlaskForm
from wtforms import SelectField, StringField
from wtforms.validators import DataRequired, Length, Optional

from app.extensions import db
from app.models import AddressLocation, ClientProfile, MunicipalOffice, Role, User

BARANGAYS = (
    "Apoaporawan", "Apoc-apoc", "Apurawan", "Barake", "Cabigaan", "Culandanum",
    "Gogognan", "Iraan", "Isaub", "Jose Rizal", "Mabini", "Magbabadil", "Plaridel",
    "Poblacion", "Ramon Magsaysay", "Sagpangan", "San Juan", "Tagpait", "Tigman",
)
PSA_SOURCE = "https://psa.gov.ph/classification/psgc/barangays/1705301000"
PSGC_CODES = dict(zip(BARANGAYS, (
    "1705301001", "1705301002", "1705301003", "1705301004", "1705301005", "1705301020",
    "1705301006", "1705301007", "1705301008", "1705301009", "1705301010", "1705301011",
    "1705301012", "1705301019", "1705301014", "1705301015", "1705301016", "1705301017", "1705301018",
)))
BARANGAY_ALIASES = {"Apo-Aporawan": "Apoaporawan", "Apoc-Apoc": "Apoc-apoc", "Aporawan": "Apurawan"}
COMELEC_SOURCE = "https://www.comelec.gov.ph/php-tpls-attachments/2025NLE/2025NLE_FTSLOCAL/REG4B/PALAWAN.pdf"
LGU_SOURCE = "https://aborlanpalawan.gov.ph/wp-content/uploads/2024/01/20-of-the-National-Tax-Allotment-Utilization2023-05-12.pdf"
INITIAL_LOCATIONS = (
    ("Apoc-apoc", "SITIO", "Sitio Apis", COMELEC_SOURCE),
    ("Apurawan", "SITIO", "Sitio Bubusawin", COMELEC_SOURCE),
    ("Apurawan", "SITIO", "Sitio Daan", COMELEC_SOURCE),
    ("Apurawan", "SITIO", "Sitio Sto. Niño", COMELEC_SOURCE),
    ("Culandanum", "SITIO", "Sitio Tina", COMELEC_SOURCE),
    ("Iraan", "SITIO", "Sitio Mailigan", COMELEC_SOURCE),
    ("Ramon Magsaysay", "SITIO", "Sitio Valderama", COMELEC_SOURCE),
    ("San Juan", "SITIO", "Sitio Marikit", COMELEC_SOURCE),
    ("Barake", "SITIO", "Sitio Matug", LGU_SOURCE),
    ("Gogognan", "PUROK", "Purok Masigasig", LGU_SOURCE),
    ("Jose Rizal", "PUROK", "Purok Maagap", LGU_SOURCE),
    ("Jose Rizal", "STREET", "Mabini Street (Line 10)", LGU_SOURCE),
    ("Isaub", "STREET", "Road 7", LGU_SOURCE),
    ("Ramon Magsaysay", "STREET", "Street 4-2", LGU_SOURCE),
    ("Magbabadil", "STREET", "Guedang Circumferential Road", LGU_SOURCE),
    ("Poblacion", "STREET", "Arangao Street", LGU_SOURCE),
    ("Plaridel", "STREET", "Purok Cemetery Road", LGU_SOURCE),
    ("Tagpait", "STREET", "Tigas Street", LGU_SOURCE),
)


def seed_locations():
    for barangay, kind, name, source in INITIAL_LOCATIONS:
        if not AddressLocation.query.filter_by(barangay=barangay, kind=kind, name=name).first():
            db.session.add(AddressLocation(barangay=barangay, kind=kind, name=name, source=source))
    for barangay in BARANGAYS:
        code = f"ABO-BRG-{PSGC_CODES[barangay][-3:]}"
        if not MunicipalOffice.query.filter_by(code=code).first():
            db.session.add(MunicipalOffice(code=code, name=f"Barangay {barangay} Issuing Office", barangay=barangay,
                municipality="Aborlan", province="Palawan", address=f"Barangay {barangay}, Aborlan, Palawan"))
    db.session.flush()


def initialize_aborlan():
    """Set up directory/office references without creating sample accounts or transactions."""
    officer_role = Role.query.filter_by(code="OFFICER").first()
    if officer_role:
        officer_role.name = "Issuing Officer"
        officer_role.description = "Assigned barangay or municipal issuance and collection services"
    central = MunicipalOffice.query.filter_by(municipality="Aborlan", barangay=None).order_by(MunicipalOffice.id).first()
    if not central:
        central = MunicipalOffice(code="ABO-MTO", name="Aborlan Municipal Treasurer's Office", municipality="Aborlan", province="Palawan", address="Municipal Compound, Ramon Magsaysay, Aborlan, Palawan")
        db.session.add(central)
        db.session.flush()
    elif central.name == "Sample City Treasurer's Office":
        central.name = "Aborlan Municipal Treasurer's Office"
        central.address = "Municipal Compound, Ramon Magsaysay, Aborlan, Palawan"
    # Existing officers previously had municipal-wide access; retain that access explicitly.
    for user in User.query.filter(User.office_id.is_(None)).all():
        if user.has_role("OFFICER"):
            user.office = central
    for old, new in BARANGAY_ALIASES.items():
        ClientProfile.query.filter_by(barangay=old, municipality="Aborlan").update({"barangay": new})
        User.query.filter_by(barangay=old).update({"barangay": new})
    seed_locations()
    return central


def directory():
    result = {name: {"puroks": [], "streets": []} for name in BARANGAYS}
    for row in AddressLocation.query.filter_by(is_active=True).order_by(AddressLocation.name).all():
        if row.barangay in result:
            key = "streets" if row.kind == "STREET" else "puroks"
            result[row.barangay][key].append(row.name)
    return result


class AddressForm(FlaskForm):
    barangay = SelectField("Barangay", choices=[("", "Select barangay")] + [(n, n) for n in BARANGAYS], validators=[DataRequired()])
    purok = SelectField("Purok / sitio", validators=[Optional()])
    street = SelectField("Street / road", validators=[Optional()])
    purok_other = StringField("Purok / sitio name", validators=[Optional(), Length(max=120)])
    street_other = StringField("Street / road name", validators=[Optional(), Length(max=120)])
    address_line = StringField("House number / additional address", validators=[DataRequired(), Length(max=255)])
    municipality = SelectField("Municipality", choices=[("Aborlan", "Aborlan, Palawan")], default="Aborlan", validators=[DataRequired()])

    def configure_address(self, profile=None):
        self.address_directory = directory()
        options = self.address_directory.get(self.barangay.data, {"puroks": [], "streets": []})
        for name, key in (("purok", "puroks"), ("street", "streets")):
            field = getattr(self, name)
            field.choices = [("", "Select or leave blank")] + [(n, n) for n in options[key]] + [("__other__", "My location is not listed")]
            # Keep existing free-entered addresses editable without promoting them to the directory.
            if profile and field.data and field.data not in options[key] and field.data != "__other__":
                getattr(self, f"{name}_other").data = field.data
                field.data = "__other__"

    def validate(self, extra_validators=None):
        valid = super().validate(extra_validators=extra_validators)
        for name in ("purok", "street"):
            field = getattr(self, name)
            other = getattr(self, f"{name}_other")
            if field.data == "__other__" and not (other.data or "").strip():
                other.errors = list(other.errors) + ["Enter the location name."]
                valid = False
            if field.data and field.data not in dict(field.choices):
                field.errors = list(field.errors) + ["Choose a location in your selected barangay."]
                valid = False
        return valid

    def address_values(self):
        return {"barangay": self.barangay.data, "municipality": "Aborlan", "province": "Palawan",
            "address_line": self.address_line.data.strip(),
            **{name: (getattr(self, f"{name}_other").data.strip() if getattr(self, name).data == "__other__" else getattr(self, name).data or None) for name in ("purok", "street")}}


def eligible_offices(profile):
    return MunicipalOffice.query.filter_by(is_active=True, municipality="Aborlan").filter(
        db.or_(MunicipalOffice.barangay == profile.barangay, MunicipalOffice.barangay.is_(None))
    ).order_by(MunicipalOffice.barangay.desc().nullslast(), MunicipalOffice.name).all()
