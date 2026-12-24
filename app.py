import os
from datetime import datetime, date, timedelta
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    jsonify,
)
from flask_login import (
    LoginManager,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from sqlalchemy import func

from models import (
    db,
    User,
    ActivityLog,
    PackageCategory,
    Package,
    PackageFeature,
    AddonService,
    RenewalPlan,
    Client,
    Lead,
    Quotation,
    QuotationItem,
    Project,
    Payment,
    RenewalRecord,
    DailySalesLog,
)
from seed import seed_database

load_dotenv()


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "mitradeep-dev-secret-key-change-in-prod")

    database_url = os.environ.get("DATABASE_URL", "")
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)
    if not database_url:
        os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)
        database_url = f"sqlite:///{os.path.join(app.root_path, 'instance', 'mitradeep_admin.db')}"

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.login_message_category = "warning"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    with app.app_context():
        db.create_all()
        seed_database()

    # Helpers
    def log_action(action, entity_type="", entity_id=None, details=""):
        try:
            uid = current_user.id if current_user.is_authenticated else None
            uname = current_user.name if current_user.is_authenticated else "System"
            db.session.add(
                ActivityLog(
                    user_id=uid,
                    user_name=uname,
                    action=action,
                    entity_type=entity_type,
                    entity_id=entity_id,
                    details=details,
                )
            )
            db.session.commit()
        except Exception:
            db.session.rollback()

    def admin_required(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated or current_user.role != "admin":
                flash("Admin permission required for this action.", "danger")
                return redirect(url_for("dashboard"))
            return f(*args, **kwargs)
        return wrapper

    def parse_float(val, default=None):
        if val is None or str(val).strip() == "":
            return default
        try:
            return float(str(val).replace(",", "").replace("₹", "").strip())
        except ValueError:
            return default

    def parse_date(val):
        if not val:
            return None
        try:
            return datetime.strptime(val, "%Y-%m-%d").date()
        except ValueError:
            return None

    @app.template_filter("inr")
    def format_inr(value):
        if value is None:
            return "₹0"
        try:
            return f"₹{float(value):,.0f}"
        except (ValueError, TypeError):
            return str(value)

    @app.context_processor
    def inject_globals():
        return {"today": date.today(), "current_year": date.today().year}

    # ---------- Health Check ----------
    @app.route("/health")
    def health():
        return jsonify({"status": "ok", "service": "mitradeep-admin-panel"}), 200

    # ---------- Auth ----------
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard"))
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            user = User.query.filter_by(email=email).first()
            if user and user.is_active and user.check_password(password):
                login_user(user)
                log_action("Logged In", "User", user.id, f"{user.email} signed in")
                next_url = request.args.get("next")
                return redirect(next_url or url_for("dashboard"))
            flash("Invalid email or password.", "danger")
        return render_template("login.html")

    @app.route("/logout")
    @login_required
    def logout():
        log_action("Logged Out", "User", current_user.id, f"{current_user.email} signed out")
        logout_user()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))

    # ---------- Dashboard ----------
    @app.route("/")
    @login_required
    def dashboard():
        website_count = Package.query.filter_by(package_type="website", is_active=True).count()
        software_count = Package.query.filter_by(package_type="software", is_active=True).count()
        leads_count = Lead.query.filter(Lead.status.notin_(["Won", "Lost"])).count()
        quotes_count = Quotation.query.filter(Quotation.status.in_(["Draft", "Sent"])).count()
        active_projects = Project.query.filter(Project.status.notin_(["Completed"])).count()
        clients_count = Client.query.count()

        revenue_received = db.session.query(func.coalesce(func.sum(Payment.amount), 0.0)).filter_by(status="Received").scalar() or 0.0
        total_project_value = db.session.query(func.coalesce(func.sum(Project.total_value), 0.0)).scalar() or 0.0
        pending_revenue = max(0.0, total_project_value - revenue_received)

        lead_statuses = ["New", "Contacted", "Interested", "Quotation Sent", "Won", "Lost"]
        lead_breakdown = {s: Lead.query.filter_by(status=s).count() for s in lead_statuses}

        recent_leads = Lead.query.order_by(Lead.created_at.desc()).limit(5).all()
        recent_activities = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(7).all()
        upcoming_renewals = (
            RenewalRecord.query.filter(RenewalRecord.renewal_date <= date.today() + timedelta(days=45))
            .order_by(RenewalRecord.renewal_date.asc())
            .limit(5)
            .all()
        )
        today_log = DailySalesLog.query.filter_by(log_date=date.today()).first()

        return render_template(
            "dashboard.html",
            website_count=website_count,
            software_count=software_count,
            leads_count=leads_count,
            quotes_count=quotes_count,
            active_projects=active_projects,
            clients_count=clients_count,
            revenue_received=revenue_received,
            pending_revenue=pending_revenue,
            lead_breakdown=lead_breakdown,
            recent_leads=recent_leads,
            recent_activities=recent_activities,
            upcoming_renewals=upcoming_renewals,
            today_log=today_log,
        )

    # ---------- Package Management (Website & Software Dual Catalog) ----------
    @app.route("/packages")
    @login_required
    def packages():
        pkg_type = request.args.get("type", "website")
        if pkg_type not in ("website", "software", "all"):
            pkg_type = "website"
        cat_id = request.args.get("category_id", type=int)
        status = request.args.get("status", "all")
        q = request.args.get("q", "").strip()

        query = Package.query
        if pkg_type != "all":
            query = query.filter_by(package_type=pkg_type)
        if cat_id:
            query = query.filter_by(category_id=cat_id)
        if status == "active":
            query = query.filter_by(is_active=True)
        elif status == "inactive":
            query = query.filter_by(is_active=False)
        if q:
            query = query.filter(Package.name.ilike(f"%{q}%"))

        pkgs = query.order_by(Package.package_type.desc(), Package.sort_order.asc(), Package.id.asc()).all()
        categories = PackageCategory.query.order_by(PackageCategory.package_type.desc(), PackageCategory.sort_order.asc()).all()
        if pkg_type in ("website", "software"):
            categories_filtered = [c for c in categories if c.package_type == pkg_type]
        else:
            categories_filtered = categories

        return render_template(
            "packages.html",
            packages=pkgs,
            categories=categories_filtered,
            pkg_type=pkg_type,
            selected_cat=cat_id,
            status=status,
            q=q,
        )

    @app.route("/packages/new", methods=["GET", "POST"])
    @login_required
    def package_new():
        default_type = request.args.get("type", "website")
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name:
                flash("Package name is required.", "danger")
                return redirect(request.url)

            pkg = Package(
                name=name,
                package_type=request.form.get("package_type", "website"),
                category_id=request.form.get("category_id", type=int) or None,
                price=parse_float(request.form.get("price")),
                discount_price=parse_float(request.form.get("discount_price")),
                price_label=request.form.get("price_label", "").strip(),
                is_custom_price=bool(request.form.get("is_custom_price")),
                duration=request.form.get("duration", "One Time").strip(),
                num_pages=request.form.get("num_pages", "").strip(),
                description=request.form.get("description", "").strip(),
                target_audience=request.form.get("target_audience", "").strip(),
                support_duration=request.form.get("support_duration", "1 Month").strip(),
                domain_included=bool(request.form.get("domain_included")),
                hosting_included=bool(request.form.get("hosting_included")),
                admin_panel=bool(request.form.get("admin_panel")),
                is_active=bool(request.form.get("is_active")),
                is_featured=bool(request.form.get("is_featured")),
                badge=request.form.get("badge", "").strip(),
            )
            db.session.add(pkg)
            db.session.flush()

            features = request.form.getlist("features[]")
            for idx, feat in enumerate(features, start=1):
                txt = feat.strip()
                if txt:
                    db.session.add(PackageFeature(package_id=pkg.id, feature_text=txt, sort_order=idx))

            db.session.commit()
            log_action("Created Package", "Package", pkg.id, f"{pkg.name} ({pkg.package_type})")
            flash(f"Package '{pkg.name}' created successfully.", "success")
            return redirect(url_for("packages", type=pkg.package_type))

        categories = PackageCategory.query.filter_by(is_active=True).order_by(PackageCategory.package_type.desc(), PackageCategory.sort_order.asc()).all()
        return render_template("package_form.html", pkg=None, categories=categories, default_type=default_type)

    @app.route("/packages/<int:pkg_id>/edit", methods=["GET", "POST"])
    @login_required
    def package_edit(pkg_id):
        pkg = db.get_or_404(Package, pkg_id)
        if request.method == "POST":
            pkg.name = request.form.get("name", pkg.name).strip()
            pkg.package_type = request.form.get("package_type", pkg.package_type)
            pkg.category_id = request.form.get("category_id", type=int) or None
            pkg.price = parse_float(request.form.get("price"))
            pkg.discount_price = parse_float(request.form.get("discount_price"))
            pkg.price_label = request.form.get("price_label", "").strip()
            pkg.is_custom_price = bool(request.form.get("is_custom_price"))
            pkg.duration = request.form.get("duration", "One Time").strip()
            pkg.num_pages = request.form.get("num_pages", "").strip()
            pkg.description = request.form.get("description", "").strip()
            pkg.target_audience = request.form.get("target_audience", "").strip()
            pkg.support_duration = request.form.get("support_duration", "1 Month").strip()
            pkg.domain_included = bool(request.form.get("domain_included"))
            pkg.hosting_included = bool(request.form.get("hosting_included"))
            pkg.admin_panel = bool(request.form.get("admin_panel"))
            pkg.is_active = bool(request.form.get("is_active"))
            pkg.is_featured = bool(request.form.get("is_featured"))
            pkg.badge = request.form.get("badge", "").strip()

            # Replace dynamic features cleanly
            PackageFeature.query.filter_by(package_id=pkg.id).delete()
            features = request.form.getlist("features[]")
            for idx, feat in enumerate(features, start=1):
                txt = feat.strip()
                if txt:
                    db.session.add(PackageFeature(package_id=pkg.id, feature_text=txt, sort_order=idx))

            db.session.commit()
            log_action("Updated Package", "Package", pkg.id, f"{pkg.name} updated")
            flash(f"Package '{pkg.name}' updated.", "success")
            return redirect(url_for("packages", type=pkg.package_type))

        categories = PackageCategory.query.filter_by(is_active=True).order_by(PackageCategory.package_type.desc(), PackageCategory.sort_order.asc()).all()
        return render_template("package_form.html", pkg=pkg, categories=categories, default_type=pkg.package_type)

    @app.route("/packages/<int:pkg_id>/toggle", methods=["POST"])
    @login_required
    def package_toggle(pkg_id):
        pkg = db.get_or_404(Package, pkg_id)
        pkg.is_active = not pkg.is_active
        db.session.commit()
        state = "Activated" if pkg.is_active else "Deactivated"
        log_action(f"{state} Package", "Package", pkg.id, pkg.name)
        flash(f"'{pkg.name}' {state.lower()}.", "success")
        return redirect(request.referrer or url_for("packages", type=pkg.package_type))

    @app.route("/packages/<int:pkg_id>/delete", methods=["POST"])
    @login_required
    def package_delete(pkg_id):
        pkg = db.get_or_404(Package, pkg_id)
        ptype = pkg.package_type
        name = pkg.name
        db.session.delete(pkg)
        db.session.commit()
        log_action("Deleted Package", "Package", pkg_id, name)
        flash(f"Package '{name}' deleted.", "info")
        return redirect(url_for("packages", type=ptype))

    @app.route("/api/packages/<int:pkg_id>")
    @login_required
    def api_package_detail(pkg_id):
        pkg = db.get_or_404(Package, pkg_id)
        return jsonify({
            "id": pkg.id,
            "name": pkg.name,
            "package_type": pkg.package_type,
            "price": pkg.discount_price or pkg.price or 0,
            "display_price": pkg.display_price,
            "description": pkg.description,
            "support_duration": pkg.support_duration,
            "features": [f.feature_text for f in pkg.features],
        })

    # ---------- Categories ----------
    @app.route("/categories", methods=["GET", "POST"])
    @login_required
    def categories():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if name:
                cat = PackageCategory(
                    name=name,
                    package_type=request.form.get("package_type", "website"),
                    description=request.form.get("description", "").strip(),
                    sort_order=request.form.get("sort_order", type=int) or 0,
                    is_active=True,
                )
                db.session.add(cat)
                db.session.commit()
                log_action("Created Category", "Category", cat.id, cat.name)
                flash(f"Category '{name}' added.", "success")
            return redirect(url_for("categories"))
        all_cats = PackageCategory.query.order_by(PackageCategory.package_type.desc(), PackageCategory.sort_order.asc()).all()
        return render_template("categories.html", categories=all_cats)

    @app.route("/categories/<int:cat_id>/edit", methods=["POST"])
    @login_required
    def category_edit(cat_id):
        cat = db.get_or_404(PackageCategory, cat_id)
        name = request.form.get("name", "").strip()
        if not name:
            flash("Category name is required.", "danger")
            return redirect(url_for("categories"))
        cat.name = name
        cat.package_type = request.form.get("package_type", cat.package_type)
        cat.description = request.form.get("description", "").strip()
        cat.sort_order = request.form.get("sort_order", type=int) or 0
        db.session.commit()
        log_action("Updated Category", "Category", cat.id, cat.name)
        flash(f"Category '{cat.name}' updated.", "success")
        return redirect(url_for("categories"))

    @app.route("/categories/<int:cat_id>/delete", methods=["POST"])
    @login_required
    def category_delete(cat_id):
        cat = db.get_or_404(PackageCategory, cat_id)
        db.session.delete(cat)
        db.session.commit()
        flash("Category deleted.", "info")
        return redirect(url_for("categories"))

    # ---------- Add-on Services ----------
    @app.route("/addons", methods=["GET", "POST"])
    @login_required
    def addons():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            price_label = request.form.get("price_label", "").strip()
            if name and price_label:
                addon = AddonService(
                    name=name,
                    price_label=price_label,
                    base_price=parse_float(request.form.get("base_price"), 0.0) or 0.0,
                    description=request.form.get("description", "").strip(),
                    is_active=True,
                )
                db.session.add(addon)
                db.session.commit()
                log_action("Created Add-on", "AddonService", addon.id, name)
                flash(f"Add-on '{name}' added.", "success")
            return redirect(url_for("addons"))
        items = AddonService.query.order_by(AddonService.sort_order.asc(), AddonService.id.asc()).all()
        return render_template("addons.html", addons=items)

    @app.route("/addons/<int:addon_id>/edit", methods=["POST"])
    @login_required
    def addon_edit(addon_id):
        addon = db.get_or_404(AddonService, addon_id)
        name = request.form.get("name", "").strip()
        price_label = request.form.get("price_label", "").strip()
        if not name or not price_label:
            flash("Service name and price label are required.", "danger")
            return redirect(url_for("addons"))
        addon.name = name
        addon.price_label = price_label
        addon.base_price = parse_float(request.form.get("base_price"), 0.0) or 0.0
        addon.description = request.form.get("description", "").strip()
        db.session.commit()
        log_action("Updated Add-on", "AddonService", addon.id, name)
        flash(f"Add-on '{addon.name}' updated.", "success")
        return redirect(url_for("addons"))

    @app.route("/addons/<int:addon_id>/toggle", methods=["POST"])
    @login_required
    def addon_toggle(addon_id):
        addon = db.get_or_404(AddonService, addon_id)
        addon.is_active = not addon.is_active
        db.session.commit()
        flash(f"Add-on '{addon.name}' updated.", "success")
        return redirect(url_for("addons"))

    @app.route("/addons/<int:addon_id>/delete", methods=["POST"])
    @login_required
    def addon_delete(addon_id):
        addon = db.get_or_404(AddonService, addon_id)
        db.session.delete(addon)
        db.session.commit()
        flash("Add-on deleted.", "info")
        return redirect(url_for("addons"))

    # ---------- Renewals ----------
    @app.route("/renewals", methods=["GET", "POST"])
    @login_required
    def renewals():
        if request.method == "POST":
            form_kind = request.form.get("form_kind", "record")
            if form_kind == "plan":
                plan = RenewalPlan(
                    name=request.form.get("name", "").strip(),
                    annual_price=parse_float(request.form.get("annual_price"), 0.0) or 0.0,
                    description=request.form.get("description", "").strip(),
                    features_text=request.form.get("features_text", "").strip(),
                    is_active=True,
                )
                db.session.add(plan)
                db.session.commit()
                log_action("Created Renewal Plan", "RenewalPlan", plan.id, plan.name)
                flash("Renewal plan added.", "success")
            else:
                rec = RenewalRecord(
                    client_id=request.form.get("client_id", type=int),
                    project_id=request.form.get("project_id", type=int) or None,
                    renewal_plan_id=request.form.get("renewal_plan_id", type=int) or None,
                    item_name=request.form.get("item_name", "").strip(),
                    renewal_date=parse_date(request.form.get("renewal_date")) or date.today() + timedelta(days=365),
                    amount=parse_float(request.form.get("amount"), 0.0) or 0.0,
                    status=request.form.get("status", "Active"),
                    notes=request.form.get("notes", "").strip(),
                )
                db.session.add(rec)
                db.session.commit()
                log_action("Added Renewal", "RenewalRecord", rec.id, rec.item_name)
                flash("Renewal record saved.", "success")
            return redirect(url_for("renewals"))

        plans = RenewalPlan.query.order_by(RenewalPlan.sort_order.asc()).all()
        records = RenewalRecord.query.order_by(RenewalRecord.renewal_date.asc()).all()
        clients = Client.query.order_by(Client.name.asc()).all()
        projects = Project.query.order_by(Project.created_at.desc()).all()
        return render_template("renewals.html", plans=plans, records=records, clients=clients, projects=projects)

    @app.route("/renewals/<int:rec_id>/edit", methods=["POST"])
    @login_required
    def renewal_edit(rec_id):
        rec = db.get_or_404(RenewalRecord, rec_id)
        item_name = request.form.get("item_name", "").strip()
        if not item_name:
            flash("Renewal item name is required.", "danger")
            return redirect(url_for("renewals"))
        rec.item_name = item_name
        rec.renewal_plan_id = request.form.get("renewal_plan_id", type=int) or None
        new_date = parse_date(request.form.get("renewal_date"))
        if new_date:
            rec.renewal_date = new_date
        rec.amount = parse_float(request.form.get("amount"), 0.0) or 0.0
        rec.status = request.form.get("status", rec.status)
        rec.notes = request.form.get("notes", "").strip()
        db.session.commit()
        log_action("Updated Renewal", "RenewalRecord", rec.id, rec.item_name)
        flash(f"Renewal '{rec.item_name}' updated.", "success")
        return redirect(url_for("renewals"))

    @app.route("/renewals/<int:rec_id>/status", methods=["POST"])
    @login_required
    def renewal_status(rec_id):
        rec = db.get_or_404(RenewalRecord, rec_id)
        rec.status = request.form.get("status", rec.status)
        if rec.status == "Renewed":
            rec.renewal_date = rec.renewal_date + timedelta(days=365)
        db.session.commit()
        flash("Renewal status updated.", "success")
        return redirect(url_for("renewals"))

    @app.route("/renewals/<int:rec_id>/delete", methods=["POST"])
    @login_required
    def renewal_delete(rec_id):
        rec = db.get_or_404(RenewalRecord, rec_id)
        db.session.delete(rec)
        db.session.commit()
        log_action("Deleted Renewal", "RenewalRecord", rec_id, rec.item_name)
        flash("Renewal record deleted.", "info")
        return redirect(url_for("renewals"))

    # ---------- Leads ----------
    @app.route("/leads", methods=["GET", "POST"])
    @login_required
    def leads():
        if request.method == "POST":
            lead = Lead(
                name=request.form.get("name", "").strip(),
                company_name=request.form.get("company_name", "").strip(),
                phone=request.form.get("phone", "").strip(),
                email=request.form.get("email", "").strip(),
                source=request.form.get("source", "Google Maps"),
                interest_type=request.form.get("interest_type", "website"),
                package_id=request.form.get("package_id", type=int) or None,
                estimated_value=parse_float(request.form.get("estimated_value"), 0.0) or 0.0,
                status=request.form.get("status", "New"),
                follow_up_date=parse_date(request.form.get("follow_up_date")),
                notes=request.form.get("notes", "").strip(),
                assigned_to_id=current_user.id,
            )
            db.session.add(lead)
            db.session.commit()
            log_action("Created Lead", "Lead", lead.id, f"{lead.name} ({lead.source})")
            flash(f"Lead '{lead.name}' added.", "success")
            return redirect(url_for("leads"))

        status_filter = request.args.get("status", "all")
        source_filter = request.args.get("source", "all")
        query = Lead.query
        if status_filter != "all":
            query = query.filter_by(status=status_filter)
        if source_filter != "all":
            query = query.filter_by(source=source_filter)
        all_leads = query.order_by(Lead.created_at.desc()).all()
        pkgs = Package.query.filter_by(is_active=True).order_by(Package.package_type.desc(), Package.name.asc()).all()
        return render_template("leads.html", leads=all_leads, packages=pkgs, status_filter=status_filter, source_filter=source_filter)

    @app.route("/leads/<int:lead_id>/edit", methods=["POST"])
    @login_required
    def lead_edit(lead_id):
        lead = db.get_or_404(Lead, lead_id)
        name = request.form.get("name", "").strip()
        if not name:
            flash("Lead contact name is required.", "danger")
            return redirect(url_for("leads"))
        lead.name = name
        lead.company_name = request.form.get("company_name", "").strip()
        lead.phone = request.form.get("phone", "").strip()
        lead.email = request.form.get("email", "").strip()
        lead.source = request.form.get("source", lead.source)
        lead.interest_type = request.form.get("interest_type", lead.interest_type)
        lead.package_id = request.form.get("package_id", type=int) or None
        lead.estimated_value = parse_float(request.form.get("estimated_value"), 0.0) or 0.0
        lead.status = request.form.get("status", lead.status)
        lead.follow_up_date = parse_date(request.form.get("follow_up_date"))
        lead.notes = request.form.get("notes", "").strip()
        db.session.commit()
        log_action("Updated Lead", "Lead", lead.id, lead.name)
        flash(f"Lead '{lead.name}' updated.", "success")
        return redirect(url_for("leads"))

    @app.route("/leads/<int:lead_id>/status", methods=["POST"])
    @login_required
    def lead_status(lead_id):
        lead = db.get_or_404(Lead, lead_id)
        old = lead.status
        lead.status = request.form.get("status", lead.status)
        db.session.commit()
        log_action("Updated Lead Status", "Lead", lead.id, f"{lead.name}: {old} -> {lead.status}")
        flash(f"Lead status updated to {lead.status}.", "success")
        return redirect(request.referrer or url_for("leads"))

    @app.route("/leads/<int:lead_id>/convert", methods=["POST"])
    @login_required
    def lead_convert(lead_id):
        lead = db.get_or_404(Lead, lead_id)
        client = Client(
            name=lead.name,
            company_name=lead.company_name,
            phone=lead.phone,
            email=lead.email,
            notes=f"Converted from Lead ({lead.source}). {lead.notes}",
        )
        lead.status = "Won"
        db.session.add(client)
        db.session.commit()
        log_action("Converted Lead to Client", "Client", client.id, f"{lead.name} -> Client #{client.id}")
        flash(f"Lead '{lead.name}' converted to Client!", "success")
        return redirect(url_for("clients"))

    @app.route("/leads/<int:lead_id>/delete", methods=["POST"])
    @login_required
    def lead_delete(lead_id):
        lead = db.get_or_404(Lead, lead_id)
        db.session.delete(lead)
        db.session.commit()
        flash("Lead deleted.", "info")
        return redirect(url_for("leads"))

    # ---------- Clients ----------
    @app.route("/clients", methods=["GET", "POST"])
    @login_required
    def clients():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            phone = request.form.get("phone", "").strip()
            email = request.form.get("email", "").strip()
            if not name or not phone or not email:
                flash("Name, contact number, and email address are required.", "danger")
                return redirect(url_for("clients"))
            if "@" not in email:
                flash("Please enter a valid email address.", "danger")
                return redirect(url_for("clients"))
            client = Client(
                name=name,
                company_name=request.form.get("company_name", "").strip(),
                phone=phone,
                email=email,
                city=request.form.get("city", "Jaipur").strip() or "Jaipur",
                address=request.form.get("address", "").strip(),
                gstin=request.form.get("gstin", "").strip(),
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(client)
            db.session.commit()
            log_action("Created Client", "Client", client.id, client.name)
            flash(f"Client '{client.name}' created successfully.", "success")
            return redirect(url_for("client_detail", client_id=client.id))
        all_clients = Client.query.order_by(Client.created_at.desc()).all()
        client_stats = {}
        for c in all_clients:
            total_val = sum((p.total_value or 0.0) for p in c.projects)
            paid = sum((pay.amount or 0.0) for pay in c.payments if pay.status == "Received")
            client_stats[c.id] = {
                "total": total_val,
                "paid": paid,
                "due": max(0.0, total_val - paid),
            }
        return render_template("clients.html", clients=all_clients, client_stats=client_stats)

    @app.route("/clients/<int:client_id>")
    @login_required
    def client_detail(client_id):
        client = db.get_or_404(Client, client_id)
        projects = Project.query.filter_by(client_id=client.id).order_by(Project.created_at.desc()).all()
        payments = Payment.query.filter_by(client_id=client.id).order_by(Payment.payment_date.desc(), Payment.id.desc()).all()
        quotations = Quotation.query.filter_by(client_id=client.id).order_by(Quotation.created_at.desc()).all()
        renewals = RenewalRecord.query.filter_by(client_id=client.id).order_by(RenewalRecord.renewal_date.asc()).all()
        total_value = sum((p.total_value or 0.0) for p in projects)
        total_paid = sum((pay.amount or 0.0) for pay in payments if pay.status == "Received")
        total_due = max(0.0, total_value - total_paid)
        return render_template(
            "client_detail.html",
            client=client,
            projects=projects,
            payments=payments,
            quotations=quotations,
            renewals=renewals,
            total_value=total_value,
            total_paid=total_paid,
            total_due=total_due,
        )

    @app.route("/clients/<int:client_id>/edit", methods=["POST"])
    @login_required
    def client_edit(client_id):
        client = db.get_or_404(Client, client_id)
        name = request.form.get("name", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip()
        if not name or not phone or not email:
            flash("Name, contact number, and email address are required.", "danger")
            return redirect(url_for("client_detail", client_id=client.id))
        if "@" not in email:
            flash("Please enter a valid email address.", "danger")
            return redirect(url_for("client_detail", client_id=client.id))
        client.name = name
        client.company_name = request.form.get("company_name", "").strip()
        client.phone = phone
        client.email = email
        client.city = request.form.get("city", "Jaipur").strip() or "Jaipur"
        client.gstin = request.form.get("gstin", "").strip()
        client.address = request.form.get("address", "").strip()
        client.notes = request.form.get("notes", "").strip()
        db.session.commit()
        log_action("Updated Client", "Client", client.id, f"{client.name} profile updated")
        flash("Client details updated.", "success")
        return redirect(url_for("client_detail", client_id=client.id))

    @app.route("/clients/<int:client_id>/delete", methods=["POST"])
    @login_required
    def client_delete(client_id):
        client = db.get_or_404(Client, client_id)
        db.session.delete(client)
        db.session.commit()
        flash("Client deleted.", "info")
        return redirect(url_for("clients"))

    # ---------- Quotations ----------
    @app.route("/quotations")
    @login_required
    def quotations():
        all_quotes = Quotation.query.order_by(Quotation.created_at.desc()).all()
        return render_template("quotations.html", quotations=all_quotes)

    @app.route("/quotations/new", methods=["GET", "POST"])
    @login_required
    def quotation_new():
        if request.method == "POST":
            seq = Quotation.query.count() + 1
            quote_number = f"MT-QT-{date.today().year}-{seq:03d}"
            while Quotation.query.filter_by(quote_number=quote_number).first():
                seq += 1
                quote_number = f"MT-QT-{date.today().year}-{seq:03d}"

            client_id = request.form.get("client_id", type=int) or None
            client_name = request.form.get("client_name", "").strip()
            client_company = request.form.get("client_company", "").strip()
            client_phone = request.form.get("client_phone", "").strip()
            client_email = request.form.get("client_email", "").strip()
            if client_id and not client_name:
                c = db.session.get(Client, client_id)
                if c:
                    client_name = c.name
                    client_company = c.company_name
                    client_phone = c.phone
                    client_email = c.email

            descs = request.form.getlist("item_desc[]")
            notes = request.form.getlist("item_note[]")
            amounts = request.form.getlist("item_amount[]")
            as_apps = request.form.getlist("item_as_applicable[]")

            subtotal = 0.0
            parsed_items = []
            for idx, d in enumerate(descs):
                d_txt = d.strip()
                if not d_txt:
                    continue
                is_app = str(idx) in as_apps
                amt = 0.0 if is_app else (parse_float(amounts[idx], 0.0) or 0.0)
                if not is_app:
                    subtotal += amt
                note_txt = notes[idx].strip() if idx < len(notes) else ("As applicable" if is_app else "")
                parsed_items.append((d_txt, note_txt, amt, is_app, idx + 1))

            discount = parse_float(request.form.get("discount"), 0.0) or 0.0
            total = max(0.0, subtotal - discount)

            q = Quotation(
                quote_number=quote_number,
                client_id=client_id,
                lead_id=request.form.get("lead_id", type=int) or None,
                client_name=client_name or "Valued Client",
                client_company=client_company,
                client_phone=client_phone,
                client_email=client_email,
                title=request.form.get("title", "Website Development Package").strip(),
                subtitle=request.form.get("subtitle", "").strip(),
                package_type=request.form.get("package_type", "website"),
                package_id=request.form.get("package_id", type=int) or None,
                subtotal=subtotal,
                discount=discount,
                gst_extra=bool(request.form.get("gst_extra")),
                total_amount=total,
                included_features=request.form.get("included_features", "").strip(),
                terms_text=request.form.get("terms_text", "").strip(),
                notes=request.form.get("notes", "").strip(),
                status=request.form.get("status", "Sent"),
                valid_until=parse_date(request.form.get("valid_until")) or (date.today() + timedelta(days=15)),
                created_by_id=current_user.id,
            )
            db.session.add(q)
            db.session.flush()

            for d_txt, note_txt, amt, is_app, order in parsed_items:
                db.session.add(
                    QuotationItem(
                        quotation_id=q.id,
                        item_type="package" if order == 1 else "addon",
                        description=d_txt,
                        note=note_txt,
                        amount=amt,
                        is_as_applicable=is_app,
                        sort_order=order,
                    )
                )

            db.session.commit()
            log_action("Created Quotation", "Quotation", q.id, f"{q.quote_number} for {q.client_name}")
            flash(f"Quotation {q.quote_number} generated!", "success")
            return redirect(url_for("quotation_view", quote_id=q.id))

        packages = Package.query.filter_by(is_active=True).order_by(Package.package_type.desc(), Package.sort_order.asc()).all()
        clients = Client.query.order_by(Client.name.asc()).all()
        leads = Lead.query.order_by(Lead.created_at.desc()).all()
        addons = AddonService.query.filter_by(is_active=True).all()
        selected_package_id = request.args.get("package_id", type=int)
        selected_lead_id = request.args.get("lead_id", type=int)
        selected_lead = db.session.get(Lead, selected_lead_id) if selected_lead_id else None
        if selected_lead and not selected_package_id and selected_lead.package_id:
            selected_package_id = selected_lead.package_id
        default_terms = (
            "Payment Terms: 50% advance before project start, 30% after design approval / milestone, "
            "20% before final delivery/handover.\n"
            "Domain, hosting, premium plugins & paid APIs billed separately as applicable.\n"
            "GST extra as applicable. Written scope, timeline & revision limits apply."
        )
        return render_template(
            "quotation_form.html",
            packages=packages,
            clients=clients,
            leads=leads,
            addons=addons,
            default_terms=default_terms,
            selected_package_id=selected_package_id,
            selected_lead=selected_lead,
        )

    @app.route("/quotations/<int:quote_id>")
    @login_required
    def quotation_view(quote_id):
        q = db.get_or_404(Quotation, quote_id)
        return render_template("quotation_view.html", q=q)

    @app.route("/quotations/<int:quote_id>/status", methods=["POST"])
    @login_required
    def quotation_status(quote_id):
        q = db.get_or_404(Quotation, quote_id)
        q.status = request.form.get("status", q.status)
        db.session.commit()
        flash(f"Quotation status updated to {q.status}.", "success")
        return redirect(request.referrer or url_for("quotation_view", quote_id=q.id))

    @app.route("/quotations/<int:quote_id>/convert", methods=["POST"])
    @login_required
    def quotation_convert(quote_id):
        q = db.get_or_404(Quotation, quote_id)
        existing = Project.query.filter_by(quotation_id=q.id).first()
        if existing:
            flash(f"Quotation already converted to project {existing.project_code}.", "info")
            return redirect(url_for("projects"))
        client_id = q.client_id
        if not client_id:
            c = Client(name=q.client_name, company_name=q.client_company, phone=q.client_phone, email=q.client_email)
            db.session.add(c)
            db.session.flush()
            client_id = c.id
            q.client_id = client_id

        seq = Project.query.count() + 1
        code = f"MT-PRJ-{seq:03d}"
        while Project.query.filter_by(project_code=code).first():
            seq += 1
            code = f"MT-PRJ-{seq:03d}"

        proj = Project(
            project_code=code,
            title=f"{q.client_company or q.client_name} - {q.title}",
            client_id=client_id,
            quotation_id=q.id,
            package_id=q.package_id,
            project_type=q.package_type,
            total_value=q.total_amount,
            status="Pending Advance",
            start_date=date.today(),
            target_date=date.today() + timedelta(days=20),
        )
        q.status = "Accepted"
        db.session.add(proj)
        db.session.commit()
        log_action("Converted Quotation to Project", "Project", proj.id, f"{q.quote_number} -> {proj.project_code}")
        flash(f"Project {proj.project_code} created from quotation!", "success")
        return redirect(url_for("projects"))

    @app.route("/quotations/<int:quote_id>/delete", methods=["POST"])
    @login_required
    def quotation_delete(quote_id):
        q = db.get_or_404(Quotation, quote_id)
        db.session.delete(q)
        db.session.commit()
        flash("Quotation deleted.", "info")
        return redirect(url_for("quotations"))

    # ---------- Projects / Orders ----------
    @app.route("/projects", methods=["GET", "POST"])
    @login_required
    def projects():
        if request.method == "POST":
            seq = Project.query.count() + 1
            code = f"MT-PRJ-{seq:03d}"
            while Project.query.filter_by(project_code=code).first():
                seq += 1
                code = f"MT-PRJ-{seq:03d}"
            proj = Project(
                project_code=code,
                title=request.form.get("title", "").strip(),
                client_id=request.form.get("client_id", type=int),
                package_id=request.form.get("package_id", type=int) or None,
                project_type=request.form.get("project_type", "website"),
                total_value=parse_float(request.form.get("total_value"), 0.0) or 0.0,
                status=request.form.get("status", "Pending Advance"),
                start_date=parse_date(request.form.get("start_date")) or date.today(),
                target_date=parse_date(request.form.get("target_date")),
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(proj)
            db.session.commit()
            log_action("Created Project", "Project", proj.id, f"{proj.project_code}: {proj.title}")
            flash(f"Project {proj.project_code} created.", "success")
            return redirect(url_for("projects"))

        all_projects = Project.query.order_by(Project.created_at.desc()).all()
        clients = Client.query.order_by(Client.name.asc()).all()
        packages = Package.query.filter_by(is_active=True).order_by(Package.name.asc()).all()
        return render_template("projects.html", projects=all_projects, clients=clients, packages=packages)

    @app.route("/projects/<int:proj_id>/edit", methods=["POST"])
    @login_required
    def project_edit(proj_id):
        proj = db.get_or_404(Project, proj_id)
        title = request.form.get("title", "").strip()
        if not title:
            flash("Project title is required.", "danger")
            return redirect(url_for("projects"))
        proj.title = title
        proj.project_type = request.form.get("project_type", proj.project_type)
        proj.total_value = parse_float(request.form.get("total_value"), proj.total_value) or 0.0
        proj.status = request.form.get("status", proj.status)
        proj.start_date = parse_date(request.form.get("start_date")) or proj.start_date
        proj.target_date = parse_date(request.form.get("target_date"))
        proj.notes = request.form.get("notes", "").strip()
        db.session.commit()
        log_action("Updated Project", "Project", proj.id, f"{proj.project_code}: {proj.title}")
        flash(f"Project {proj.project_code} updated.", "success")
        return redirect(url_for("projects"))

    @app.route("/projects/<int:proj_id>/status", methods=["POST"])
    @login_required
    def project_status(proj_id):
        proj = db.get_or_404(Project, proj_id)
        proj.status = request.form.get("status", proj.status)
        db.session.commit()
        log_action("Updated Project Status", "Project", proj.id, f"{proj.project_code} -> {proj.status}")
        flash(f"Project status updated to {proj.status}.", "success")
        return redirect(url_for("projects"))

    @app.route("/projects/<int:proj_id>/delete", methods=["POST"])
    @login_required
    def project_delete(proj_id):
        proj = db.get_or_404(Project, proj_id)
        code = proj.project_code
        db.session.delete(proj)
        db.session.commit()
        log_action("Deleted Project", "Project", proj_id, code)
        flash(f"Project {code} deleted.", "info")
        return redirect(url_for("projects"))

    # ---------- Payments ----------
    @app.route("/payments", methods=["GET", "POST"])
    @login_required
    def payments():
        if request.method == "POST":
            proj_id = request.form.get("project_id", type=int)
            proj = db.get_or_404(Project, proj_id)
            pay = Payment(
                project_id=proj.id,
                client_id=proj.client_id,
                milestone=request.form.get("milestone", "Advance (50%)"),
                amount=parse_float(request.form.get("amount"), 0.0) or 0.0,
                payment_date=parse_date(request.form.get("payment_date")) or date.today(),
                payment_mode=request.form.get("payment_mode", "UPI"),
                reference_no=request.form.get("reference_no", "").strip(),
                status=request.form.get("status", "Received"),
                notes=request.form.get("notes", "").strip(),
            )
            db.session.add(pay)
            db.session.commit()
            log_action("Recorded Payment", "Payment", pay.id, f"₹{pay.amount:,.0f} for {proj.project_code} ({pay.milestone})")
            flash(f"Payment of ₹{pay.amount:,.0f} recorded.", "success")
            return redirect(request.referrer or url_for("payments"))

        all_payments = Payment.query.order_by(Payment.payment_date.desc(), Payment.id.desc()).all()
        projects = Project.query.order_by(Project.created_at.desc()).all()
        total_received = sum(p.amount for p in all_payments if p.status == "Received")
        total_pending = sum(p.amount for p in all_payments if p.status == "Pending")
        return render_template("payments.html", payments=all_payments, projects=projects, total_received=total_received, total_pending=total_pending)

    @app.route("/payments/<int:pay_id>/delete", methods=["POST"])
    @login_required
    def payment_delete(pay_id):
        pay = db.get_or_404(Payment, pay_id)
        db.session.delete(pay)
        db.session.commit()
        flash("Payment deleted.", "info")
        return redirect(url_for("payments"))

    # ---------- Daily Sales Tracker ----------
    @app.route("/sales-tracker", methods=["GET", "POST"])
    @login_required
    def sales_tracker():
        if request.method == "POST":
            ldate = parse_date(request.form.get("log_date")) or date.today()
            entry = DailySalesLog.query.filter_by(log_date=ldate).first()
            if not entry:
                entry = DailySalesLog(log_date=ldate, user_id=current_user.id)
                db.session.add(entry)
            entry.calls_made = request.form.get("calls_made", type=int) or 0
            entry.vendor_calls = request.form.get("vendor_calls", type=int) or 0
            entry.interested_count = request.form.get("interested_count", type=int) or 0
            entry.demos_done = request.form.get("demos_done", type=int) or 0
            entry.quotes_sent = request.form.get("quotes_sent", type=int) or 0
            entry.advance_collected = parse_float(request.form.get("advance_collected"), 0.0) or 0.0
            entry.notes = request.form.get("notes", "").strip()
            db.session.commit()
            log_action("Updated Sales Tracker", "DailySalesLog", entry.id, f"Date {ldate}")
            flash(f"Daily sales log saved for {ldate}.", "success")
            return redirect(url_for("sales_tracker"))

        logs = DailySalesLog.query.order_by(DailySalesLog.log_date.desc()).limit(30).all()
        today_entry = DailySalesLog.query.filter_by(log_date=date.today()).first()
        targets = {"calls": 40, "vendor_calls": 10, "interested": 8, "demos": 4, "quotes": 3, "advance": 50000}
        return render_template("sales_tracker.html", logs=logs, today_entry=today_entry, targets=targets)

    # ---------- Users & Roles + Activity Logs ----------
    @app.route("/users", methods=["GET", "POST"])
    @login_required
    @admin_required
    def users():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            if User.query.filter_by(email=email).first():
                flash("A user with that email already exists.", "danger")
                return redirect(url_for("users"))
            u = User(
                name=request.form.get("name", "").strip(),
                email=email,
                role=request.form.get("role", "sales"),
                is_active=True,
            )
            u.set_password(request.form.get("password", "Welcome@123"))
            db.session.add(u)
            db.session.commit()
            log_action("Created User", "User", u.id, f"{u.email} ({u.role})")
            flash(f"User '{u.name}' created.", "success")
            return redirect(url_for("users"))
        all_users = User.query.order_by(User.created_at.asc()).all()
        return render_template("users.html", users=all_users)

    @app.route("/users/<int:user_id>/edit", methods=["POST"])
    @login_required
    @admin_required
    def user_edit(user_id):
        u = db.get_or_404(User, user_id)
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        if not name or not email:
            flash("Name and email are required.", "danger")
            return redirect(url_for("users"))
        u.name = name
        u.email = email
        u.role = request.form.get("role", u.role)
        u.is_active = bool(request.form.get("is_active"))
        new_pwd = request.form.get("password", "").strip()
        if new_pwd:
            u.set_password(new_pwd)
        db.session.commit()
        log_action("Updated User", "User", u.id, f"{u.email} ({u.role})")
        flash(f"User '{u.name}' updated.", "success")
        return redirect(url_for("users"))

    @app.route("/activity-logs")
    @login_required
    def activity_logs():
        logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(100).all()
        return render_template("activity_logs.html", logs=logs)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=os.environ.get("FLASK_ENV") != "production")
