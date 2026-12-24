from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(40), nullable=False, default="admin")  # admin, manager, sales
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user_name = db.Column(db.String(120), nullable=False, default="System")
    action = db.Column(db.String(120), nullable=False)
    entity_type = db.Column(db.String(60), nullable=False, default="")
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)


class PackageCategory(db.Model):
    __tablename__ = "package_categories"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    package_type = db.Column(db.String(20), nullable=False, default="website")  # website | software
    description = db.Column(db.Text, default="")
    sort_order = db.Column(db.Integer, default=0)
    is_active = db.Column(db.Boolean, default=True, nullable=False)

    packages = db.relationship("Package", backref="category", lazy=True)


class Package(db.Model):
    __tablename__ = "packages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    package_type = db.Column(db.String(20), nullable=False, default="website", index=True)  # website | software
    category_id = db.Column(db.Integer, db.ForeignKey("package_categories.id", ondelete="SET NULL"), nullable=True)
    price = db.Column(db.Float, nullable=True)
    discount_price = db.Column(db.Float, nullable=True)
    price_label = db.Column(db.String(80), default="")  # e.g., ₹17,999, ₹19,999–₹34,999, ₹69,999+
    is_custom_price = db.Column(db.Boolean, default=False, nullable=False)
    duration = db.Column(db.String(80), default="One Time")
    num_pages = db.Column(db.String(60), default="")
    description = db.Column(db.Text, default="")
    target_audience = db.Column(db.String(200), default="")
    support_duration = db.Column(db.String(80), default="1 Month")
    domain_included = db.Column(db.Boolean, default=False, nullable=False)
    hosting_included = db.Column(db.Boolean, default=False, nullable=False)
    admin_panel = db.Column(db.Boolean, default=False, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    is_featured = db.Column(db.Boolean, default=False, nullable=False)
    badge = db.Column(db.String(60), default="")
    sort_order = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    features = db.relationship(
        "PackageFeature",
        backref="package",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="PackageFeature.sort_order, PackageFeature.id",
    )

    @property
    def display_price(self) -> str:
        if self.is_custom_price:
            return self.price_label or "Get a Quote"
        if self.price_label:
            return self.price_label
        if self.price is not None:
            return f"₹{self.price:,.0f}"
        return "Get a Quote"


class PackageFeature(db.Model):
    __tablename__ = "package_features"

    id = db.Column(db.Integer, primary_key=True)
    package_id = db.Column(db.Integer, db.ForeignKey("packages.id", ondelete="CASCADE"), nullable=False, index=True)
    feature_text = db.Column(db.String(255), nullable=False)
    sort_order = db.Column(db.Integer, default=0)
    is_included = db.Column(db.Boolean, default=True, nullable=False)


class AddonService(db.Model):
    __tablename__ = "addon_services"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    price_label = db.Column(db.String(80), nullable=False)
    base_price = db.Column(db.Float, default=0.0)
    description = db.Column(db.Text, default="")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    sort_order = db.Column(db.Integer, default=0)


class RenewalPlan(db.Model):
    __tablename__ = "renewal_plans"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    annual_price = db.Column(db.Float, nullable=False, default=0.0)
    description = db.Column(db.Text, default="")
    features_text = db.Column(db.Text, default="")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    sort_order = db.Column(db.Integer, default=0)


class Client(db.Model):
    __tablename__ = "clients"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    company_name = db.Column(db.String(160), default="")
    phone = db.Column(db.String(40), default="")
    email = db.Column(db.String(160), default="")
    city = db.Column(db.String(100), default="Jaipur")
    address = db.Column(db.Text, default="")
    gstin = db.Column(db.String(40), default="")
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    projects = db.relationship("Project", backref="client", lazy=True)
    payments = db.relationship("Payment", backref="client", lazy=True)
    renewals = db.relationship("RenewalRecord", backref="client", lazy=True)


class Lead(db.Model):
    __tablename__ = "leads"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(140), nullable=False)
    company_name = db.Column(db.String(160), default="")
    phone = db.Column(db.String(40), default="")
    email = db.Column(db.String(160), default="")
    source = db.Column(db.String(60), default="Google Maps")
    interest_type = db.Column(db.String(20), default="website")  # website | software | both
    package_id = db.Column(db.Integer, db.ForeignKey("packages.id", ondelete="SET NULL"), nullable=True)
    estimated_value = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(40), default="New", index=True)  # New, Contacted, Interested, Quotation Sent, Won, Lost
    follow_up_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, default="")
    assigned_to_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    package = db.relationship("Package", lazy=True)
    assigned_to = db.relationship("User", lazy=True)


class Quotation(db.Model):
    __tablename__ = "quotations"

    id = db.Column(db.Integer, primary_key=True)
    quote_number = db.Column(db.String(40), unique=True, nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    lead_id = db.Column(db.Integer, db.ForeignKey("leads.id", ondelete="SET NULL"), nullable=True)
    client_name = db.Column(db.String(140), nullable=False)
    client_company = db.Column(db.String(160), default="")
    client_phone = db.Column(db.String(40), default="")
    client_email = db.Column(db.String(160), default="")
    title = db.Column(db.String(200), nullable=False)
    subtitle = db.Column(db.String(255), default="")
    package_type = db.Column(db.String(20), default="website")
    package_id = db.Column(db.Integer, db.ForeignKey("packages.id", ondelete="SET NULL"), nullable=True)
    subtotal = db.Column(db.Float, default=0.0)
    discount = db.Column(db.Float, default=0.0)
    gst_extra = db.Column(db.Boolean, default=True, nullable=False)
    total_amount = db.Column(db.Float, default=0.0)
    included_features = db.Column(db.Text, default="")  # newline separated checklist
    terms_text = db.Column(db.Text, default="")
    notes = db.Column(db.Text, default="")
    status = db.Column(db.String(30), default="Draft")  # Draft, Sent, Accepted, Rejected
    valid_until = db.Column(db.Date, nullable=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    client = db.relationship("Client", lazy=True)
    lead = db.relationship("Lead", lazy=True)
    package = db.relationship("Package", lazy=True)
    items = db.relationship(
        "QuotationItem",
        backref="quotation",
        lazy=True,
        cascade="all, delete-orphan",
        order_by="QuotationItem.sort_order, QuotationItem.id",
    )


class QuotationItem(db.Model):
    __tablename__ = "quotation_items"

    id = db.Column(db.Integer, primary_key=True)
    quotation_id = db.Column(db.Integer, db.ForeignKey("quotations.id", ondelete="CASCADE"), nullable=False, index=True)
    item_type = db.Column(db.String(30), default="package")  # package | addon | custom
    description = db.Column(db.String(220), nullable=False)
    note = db.Column(db.String(120), default="")
    amount = db.Column(db.Float, default=0.0)
    is_as_applicable = db.Column(db.Boolean, default=False, nullable=False)
    sort_order = db.Column(db.Integer, default=0)


class Project(db.Model):
    __tablename__ = "projects"

    id = db.Column(db.Integer, primary_key=True)
    project_code = db.Column(db.String(40), unique=True, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    quotation_id = db.Column(db.Integer, db.ForeignKey("quotations.id", ondelete="SET NULL"), nullable=True)
    package_id = db.Column(db.Integer, db.ForeignKey("packages.id", ondelete="SET NULL"), nullable=True)
    project_type = db.Column(db.String(20), default="website")  # website | software
    total_value = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(40), default="Pending Advance")  # Pending Advance, In Progress, Design Review, Testing, Completed, On Hold
    start_date = db.Column(db.Date, default=date.today)
    target_date = db.Column(db.Date, nullable=True)
    support_end_date = db.Column(db.Date, nullable=True)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    package = db.relationship("Package", lazy=True)
    payments = db.relationship("Payment", backref="project", lazy=True, cascade="all, delete-orphan")

    @property
    def paid_amount(self) -> float:
        return sum(p.amount for p in self.payments if p.status == "Received")

    @property
    def pending_amount(self) -> float:
        return max(0.0, (self.total_value or 0.0) - self.paid_amount)


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    milestone = db.Column(db.String(80), default="Advance (50%)")
    amount = db.Column(db.Float, nullable=False, default=0.0)
    payment_date = db.Column(db.Date, default=date.today)
    payment_mode = db.Column(db.String(40), default="UPI")
    reference_no = db.Column(db.String(100), default="")
    status = db.Column(db.String(30), default="Received")  # Received, Pending
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class RenewalRecord(db.Model):
    __tablename__ = "renewal_records"

    id = db.Column(db.Integer, primary_key=True)
    client_id = db.Column(db.Integer, db.ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    project_id = db.Column(db.Integer, db.ForeignKey("projects.id", ondelete="SET NULL"), nullable=True)
    renewal_plan_id = db.Column(db.Integer, db.ForeignKey("renewal_plans.id", ondelete="SET NULL"), nullable=True)
    item_name = db.Column(db.String(180), nullable=False)
    renewal_date = db.Column(db.Date, nullable=False)
    amount = db.Column(db.Float, default=0.0)
    status = db.Column(db.String(30), default="Active")  # Active, Due Soon, Expired, Renewed
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    plan = db.relationship("RenewalPlan", lazy=True)
    project = db.relationship("Project", lazy=True)


class DailySalesLog(db.Model):
    __tablename__ = "daily_sales_logs"

    id = db.Column(db.Integer, primary_key=True)
    log_date = db.Column(db.Date, unique=True, nullable=False, default=date.today)
    calls_made = db.Column(db.Integer, default=0)
    vendor_calls = db.Column(db.Integer, default=0)
    interested_count = db.Column(db.Integer, default=0)
    demos_done = db.Column(db.Integer, default=0)
    quotes_sent = db.Column(db.Integer, default=0)
    advance_collected = db.Column(db.Float, default=0.0)
    notes = db.Column(db.Text, default="")
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
