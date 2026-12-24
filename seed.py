from datetime import date, timedelta
import os
from models import (
    db,
    User,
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
    ActivityLog,
)


def seed_database():
    """Populate initial Mitradeep Technologies data if the database is empty."""
    if User.query.first() is not None:
        return

    # 1. Default Users
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@mitradeep.com")
    admin_password = os.environ.get("ADMIN_PASSWORD", "Admin@123")
    admin = User(name="Mitradeep Admin", email=admin_email, role="admin", is_active=True)
    admin.set_password(admin_password)

    sales_user = User(name="Sales Executive", email="sales@mitradeep.com", role="sales", is_active=True)
    sales_user.set_password("Sales@123")

    db.session.add_all([admin, sales_user])
    db.session.flush()

    # 2. Package Categories
    categories_data = [
        ("Startup Website Packages", "website", "Affordable packages for small businesses & new startups", 1),
        ("Business Website Packages", "website", "Established businesses, hospitals, institutes, and companies", 2),
        ("Advanced Website Packages", "website", "E-commerce, custom functionality, and enterprise projects", 3),
        ("Industry-Specific Websites", "website", "Tailored websites for hospitals, institutes, real estate & corporate", 4),
        ("Custom Software Tiers", "software", "Tiered custom software development packages", 1),
        ("Industry Software Solutions", "software", "Ready-made & customizable industry software categories", 2),
    ]
    cats = {}
    for name, ptype, desc, order in categories_data:
        c = PackageCategory(name=name, package_type=ptype, description=desc, sort_order=order)
        db.session.add(c)
        db.session.flush()
        cats[name] = c

    # 3. Website Packages (7 Core + 5 Industry)
    website_packages = [
        {
            "name": "Basic Website",
            "category": "Startup Website Packages",
            "price": 4999,
            "price_label": "₹4,999",
            "num_pages": "1–3 Pages",
            "support_duration": "1 Month",
            "admin_panel": False,
            "badge": "Entry level",
            "target_audience": "Individuals & small businesses",
            "description": "Clean entry-level website to establish your online presence quickly.",
            "features": [
                "1–3 pages (Home, About, Contact)",
                "Mobile responsive design",
                "WhatsApp integration",
                "Contact enquiry form",
                "Google Maps integration",
                "Social media links",
                "Basic on-page SEO",
                "Basic speed optimization",
                "1 month technical support",
            ],
        },
        {
            "name": "Starter Website",
            "category": "Startup Website Packages",
            "price": 7999,
            "price_label": "₹7,999",
            "num_pages": "4–5 Pages",
            "support_duration": "1 Month",
            "admin_panel": False,
            "target_audience": "Shops & new startups",
            "description": "Professional starter website with image gallery and analytics.",
            "features": [
                "4–5 custom pages",
                "Premium responsive design",
                "WhatsApp chat integration",
                "Enquiry form",
                "Google Maps integration",
                "Image gallery",
                "Social media integration",
                "Basic SEO setup",
                "Google Analytics setup",
                "1 month technical support",
            ],
        },
        {
            "name": "Silver Website",
            "category": "Startup Website Packages",
            "price": 11999,
            "price_label": "₹11,999",
            "num_pages": "5–7 Pages",
            "support_duration": "2 Months",
            "admin_panel": False,
            "target_audience": "Growing businesses",
            "description": "Dynamic business website designed to convert enquiries into leads.",
            "features": [
                "5–7 pages",
                "Professional UI/UX design",
                "Dynamic content sections",
                "WhatsApp integration",
                "Advanced enquiry form",
                "Image gallery",
                "Testimonials section",
                "Google Maps integration",
                "Basic SEO optimization",
                "Google Analytics setup",
                "Social media integration",
                "2 months technical support",
            ],
        },
        {
            "name": "Gold Website",
            "category": "Business Website Packages",
            "price": 17999,
            "discount_price": 15999,
            "price_label": "₹17,999",
            "num_pages": "8–10 Pages",
            "support_duration": "3 Months",
            "admin_panel": True,
            "is_featured": True,
            "badge": "Popular choice",
            "target_audience": "Professional companies & institutes",
            "description": "Dynamic business website with Admin Panel / CMS to manage content and enquiries.",
            "features": [
                "8–10 pages",
                "Premium UI/UX",
                "Dynamic website",
                "Admin panel / CMS (manage content & enquiries)",
                "WhatsApp integration",
                "Advanced contact forms",
                "Blog / News section",
                "Basic SEO setup",
                "Google Analytics",
                "Google Maps",
                "3 months technical support",
            ],
        },
        {
            "name": "Premium Website",
            "category": "Business Website Packages",
            "price": 24999,
            "price_label": "₹24,999",
            "num_pages": "10–15 Pages",
            "support_duration": "6 Months",
            "admin_panel": True,
            "target_audience": "Established businesses",
            "description": "Custom UI/UX website with advanced admin panel, blog management, and security backup.",
            "features": [
                "10–15 pages",
                "Premium custom UI/UX",
                "Dynamic website",
                "Advanced admin panel (dashboard, pages, enquiries, media & docs)",
                "WhatsApp integration",
                "Blog management",
                "SEO optimization",
                "Analytics integration",
                "Security & backup setup",
                "6 months technical support",
            ],
        },
        {
            "name": "Business Pro Website",
            "category": "Advanced Website Packages",
            "price": 39999,
            "price_label": "₹39,999",
            "num_pages": "15–20 Pages",
            "support_duration": "6 Months",
            "admin_panel": True,
            "is_featured": True,
            "target_audience": "Companies with advanced requirements",
            "description": "Fully customized web platform with role-based access, lead management, and reporting.",
            "features": [
                "15–20 pages",
                "Fully customized design",
                "Advanced admin dashboard",
                "User management & role-based access",
                "Dynamic content management",
                "Lead management system",
                "Email notifications",
                "WhatsApp integration",
                "Blog & portfolio management",
                "Advanced SEO setup",
                "Analytics & reporting",
                "6 months technical support",
            ],
        },
        {
            "name": "Enterprise Website",
            "category": "Advanced Website Packages",
            "price": 69999,
            "price_label": "₹69,999+",
            "is_custom_price": True,
            "num_pages": "Agreed Scope",
            "support_duration": "12 Months",
            "admin_panel": True,
            "badge": "Advanced",
            "target_audience": "Large businesses & custom projects",
            "description": "Custom enterprise website development with custom modules, API integrations, and automation.",
            "features": [
                "Custom website development (defined project scope)",
                "Advanced admin panel",
                "Multiple user roles",
                "Custom modules",
                "API integrations",
                "Database management",
                "Advanced lead management",
                "Automated notifications",
                "Custom reports",
                "Security implementation",
                "Performance optimization",
                "12 months technical support",
            ],
        },
        # Industry-Specific Websites
        {
            "name": "Hospital Website Package",
            "category": "Industry-Specific Websites",
            "price": 19999,
            "price_label": "₹19,999–₹34,999",
            "is_custom_price": True,
            "num_pages": "10–15 Pages",
            "support_duration": "6 Months",
            "admin_panel": True,
            "badge": "Industry Special",
            "target_audience": "Hospitals, clinics & healthcare centers",
            "description": "Dedicated healthcare website with doctor profiles, department pages, and appointment enquiries.",
            "features": [
                "Doctor profiles",
                "Department pages",
                "Appointment enquiry form",
                "WhatsApp integration",
                "Patient enquiry management",
                "Admin panel",
            ],
        },
        {
            "name": "Institute Website Package",
            "category": "Industry-Specific Websites",
            "price": 14999,
            "price_label": "₹14,999–₹29,999",
            "is_custom_price": True,
            "num_pages": "8–12 Pages",
            "support_duration": "3 Months",
            "admin_panel": True,
            "badge": "Industry Special",
            "target_audience": "Coaching institutes, colleges & schools",
            "description": "Education-focused website with course management, notices, and admission enquiries.",
            "features": [
                "Course management",
                "Admission enquiry form",
                "Faculty profiles",
                "Student enquiry form",
                "Gallery & notices",
                "Admin panel",
            ],
        },
        {
            "name": "E-Commerce Website Package",
            "category": "Industry-Specific Websites",
            "price": 24999,
            "price_label": "₹24,999–₹59,999",
            "is_custom_price": True,
            "num_pages": "Custom",
            "support_duration": "6 Months",
            "admin_panel": True,
            "badge": "Industry Special",
            "target_audience": "Retail brands, wholesalers & online stores",
            "description": "Complete online store with cart, customer accounts, orders, and payment gateway.",
            "features": [
                "Product management",
                "Shopping cart",
                "Customer registration",
                "Order management",
                "Payment gateway integration",
                "Admin dashboard",
            ],
        },
        {
            "name": "Real Estate Website Package",
            "category": "Industry-Specific Websites",
            "price": 19999,
            "price_label": "₹19,999–₹39,999",
            "is_custom_price": True,
            "num_pages": "Custom",
            "support_duration": "6 Months",
            "admin_panel": True,
            "badge": "Industry Special",
            "target_audience": "Builders, brokers & property consultants",
            "description": "Property portal website with listings, search filters, galleries, and lead capture.",
            "features": [
                "Property listings",
                "Property details pages",
                "Search & filters",
                "Enquiry management",
                "Image galleries",
                "Admin panel",
            ],
        },
        {
            "name": "Corporate Website Package",
            "category": "Industry-Specific Websites",
            "price": 24999,
            "price_label": "₹24,999–₹49,999",
            "is_custom_price": True,
            "num_pages": "10–18 Pages",
            "support_duration": "6 Months",
            "admin_panel": True,
            "badge": "Industry Special",
            "target_audience": "Corporate firms, manufacturers & exporters",
            "description": "High-trust corporate site highlighting services, portfolio, team, and careers.",
            "features": [
                "Company profile",
                "Services & portfolio",
                "Team profiles",
                "Career section",
                "Lead generation forms",
                "Admin panel",
            ],
        },
    ]

    created_pkgs = {}
    for idx, p in enumerate(website_packages, start=1):
        pkg = Package(
            name=p["name"],
            package_type="website",
            category_id=cats[p["category"]].id,
            price=p.get("price"),
            discount_price=p.get("discount_price"),
            price_label=p.get("price_label", ""),
            is_custom_price=p.get("is_custom_price", False),
            duration="One Time",
            num_pages=p.get("num_pages", ""),
            description=p.get("description", ""),
            target_audience=p.get("target_audience", ""),
            support_duration=p.get("support_duration", "1 Month"),
            domain_included=False,
            hosting_included=False,
            admin_panel=p.get("admin_panel", False),
            is_active=True,
            is_featured=p.get("is_featured", False),
            badge=p.get("badge", ""),
            sort_order=idx,
        )
        db.session.add(pkg)
        db.session.flush()
        for f_idx, feat in enumerate(p["features"], start=1):
            db.session.add(PackageFeature(package_id=pkg.id, feature_text=feat, sort_order=f_idx))
        created_pkgs[p["name"]] = pkg

    # 4. Software Packages (7 General + 10 Industry)
    software_packages = [
        {
            "name": "Basic Software",
            "category": "Custom Software Tiers",
            "price": 9999,
            "price_label": "₹9,999+",
            "is_custom_price": True,
            "support_duration": "1 Month",
            "target_audience": "Small businesses starting digitization",
            "description": "Entry custom software with CRUD management, search, and basic reporting.",
            "features": [
                "Admin login",
                "Basic dashboard",
                "CRUD records management",
                "Basic data management",
                "Search functionality",
                "Basic reports",
                "Database integration",
                "1 month technical support",
            ],
        },
        {
            "name": "Starter Software",
            "category": "Custom Software Tiers",
            "price": 14999,
            "price_label": "₹14,999+",
            "is_custom_price": True,
            "support_duration": "2 Months",
            "target_audience": "Growing shops & offices",
            "description": "Multi-form business software with PDF reports and Excel exports.",
            "features": [
                "All Basic Software features",
                "Multiple data entry forms",
                "Category management",
                "Data filtering",
                "PDF reports",
                "Excel export",
                "Dashboard summary",
                "2 months technical support",
            ],
        },
        {
            "name": "Silver Software",
            "category": "Custom Software Tiers",
            "price": 24999,
            "price_label": "₹24,999+",
            "is_custom_price": True,
            "support_duration": "3 Months",
            "target_audience": "Teams needing role-based access",
            "description": "Multi-module software with user management, permissions, and date-wise reports.",
            "features": [
                "Multiple modules",
                "User management",
                "Role-based permissions",
                "Advanced & date-wise reports",
                "Print functionality",
                "Automated calculations",
                "3 months technical support",
            ],
        },
        {
            "name": "Gold Software",
            "category": "Custom Software Tiers",
            "price": 39999,
            "price_label": "₹39,999+",
            "is_custom_price": True,
            "is_featured": True,
            "badge": "Popular choice",
            "support_duration": "3 Months",
            "target_audience": "Mid-sized businesses",
            "description": "Advanced multi-user business software with notifications, transactions, and backups.",
            "features": [
                "Advanced admin dashboard",
                "Multi-user login",
                "User-wise permissions",
                "Transaction management",
                "Notification system",
                "PDF & Excel reports",
                "Backup functionality",
                "3 months technical support",
            ],
        },
        {
            "name": "Premium Software",
            "category": "Custom Software Tiers",
            "price": 59999,
            "price_label": "₹59,999+",
            "is_custom_price": True,
            "support_duration": "6 Months",
            "target_audience": "Scaling enterprises",
            "description": "Automated custom modules with email and WhatsApp API integrations.",
            "features": [
                "Custom modules",
                "Advanced reporting",
                "Workflow automation",
                "Email notifications",
                "WhatsApp API integration",
                "Data import / export",
                "Advanced user management",
                "6 months technical support",
            ],
        },
        {
            "name": "Business Pro Software",
            "category": "Custom Software Tiers",
            "price": 99999,
            "price_label": "₹99,999+",
            "is_custom_price": True,
            "is_featured": True,
            "support_duration": "6 Months",
            "target_audience": "Multi-branch organizations",
            "description": "Fully customized multi-branch platform with analytics, APIs, and activity logs.",
            "features": [
                "Fully customized solution",
                "Multi-branch management",
                "Advanced role permissions",
                "API integrations",
                "Multiple dashboards",
                "Advanced analytics",
                "Automated workflows",
                "Activity logs",
                "6 months technical support",
            ],
        },
        {
            "name": "Enterprise Software",
            "category": "Custom Software Tiers",
            "price": 199999,
            "price_label": "₹1,99,999+",
            "is_custom_price": True,
            "badge": "Enterprise",
            "support_duration": "12 Months",
            "target_audience": "Large enterprises & groups",
            "description": "Multi-company ERP architecture with dedicated deployment and enterprise security.",
            "features": [
                "Custom enterprise architecture",
                "Multi-company & multi-branch",
                "Advanced ERP modules",
                "Third-party integrations",
                "Advanced security",
                "Custom reports",
                "Dedicated deployment",
                "12 months technical support",
            ],
        },
        # 10 Industry Software Solutions
        {
            "name": "Billing & Invoice Software",
            "category": "Industry Software Solutions",
            "price": 9999,
            "price_label": "₹9,999–₹24,999",
            "is_custom_price": True,
            "support_duration": "3 Months",
            "features": ["GST / Non-GST invoices", "Customer management", "Product catalog", "Payment records", "Sales reports"],
        },
        {
            "name": "Inventory Management Software",
            "category": "Industry Software Solutions",
            "price": 14999,
            "price_label": "₹14,999–₹39,999",
            "is_custom_price": True,
            "support_duration": "3 Months",
            "features": ["Stock management", "Purchase & sales tracking", "Supplier management", "Low stock alerts", "Inventory reports"],
        },
        {
            "name": "CRM Software",
            "category": "Industry Software Solutions",
            "price": 19999,
            "price_label": "₹19,999–₹49,999",
            "is_custom_price": True,
            "support_duration": "3 Months",
            "features": ["Lead & customer management", "Follow-up reminders", "Sales pipeline", "Staff assignment", "Sales reports"],
        },
        {
            "name": "ERP Software",
            "category": "Industry Software Solutions",
            "price": 49999,
            "price_label": "₹49,999–₹1,99,999+",
            "is_custom_price": True,
            "support_duration": "6 Months",
            "features": ["Purchase & sales", "Inventory management", "Accounts module", "Employee management", "Business reports"],
        },
        {
            "name": "HR & Payroll Software (HRMS)",
            "category": "Industry Software Solutions",
            "price": 19999,
            "price_label": "₹19,999–₹59,999",
            "is_custom_price": True,
            "support_duration": "3 Months",
            "features": ["Employee records", "Attendance tracking", "Leave management", "Salary calculation", "Payslips & HR reports"],
        },
        {
            "name": "School Management Software",
            "category": "Industry Software Solutions",
            "price": 29999,
            "price_label": "₹29,999–₹79,999",
            "is_custom_price": True,
            "support_duration": "6 Months",
            "features": ["Student registration", "Fees management", "Attendance", "Staff management", "Exams & student reports"],
        },
        {
            "name": "Hospital Management Software",
            "category": "Industry Software Solutions",
            "price": 49999,
            "price_label": "₹49,999–₹1,49,999+",
            "is_custom_price": True,
            "support_duration": "6 Months",
            "features": ["Patient registration", "Doctor profiles & schedule", "Appointments", "Billing", "Pharmacy inventory & reports"],
        },
        {
            "name": "Real Estate Management Software",
            "category": "Industry Software Solutions",
            "price": 24999,
            "price_label": "₹24,999–₹69,999",
            "is_custom_price": True,
            "support_duration": "6 Months",
            "features": ["Property management", "Client & broker records", "Site visit tracking", "Payment tracking", "Reports"],
        },
        {
            "name": "Restaurant POS Software",
            "category": "Industry Software Solutions",
            "price": 19999,
            "price_label": "₹19,999–₹49,999",
            "is_custom_price": True,
            "support_duration": "3 Months",
            "features": ["Table management", "Order management", "KOT / kitchen orders", "Billing", "Menu & sales reports"],
        },
        {
            "name": "Transport Management Software",
            "category": "Industry Software Solutions",
            "price": 29999,
            "price_label": "₹29,999–₹89,999",
            "is_custom_price": True,
            "support_duration": "6 Months",
            "features": ["Vehicle records", "Driver management", "Trip tracking", "Expenses management", "Payments & reports"],
        },
    ]

    for idx, p in enumerate(software_packages, start=1):
        pkg = Package(
            name=p["name"],
            package_type="software",
            category_id=cats[p["category"]].id,
            price=p.get("price"),
            price_label=p.get("price_label", ""),
            is_custom_price=p.get("is_custom_price", True),
            duration="One Time",
            num_pages="Custom Modules",
            description=p.get("description", ""),
            target_audience=p.get("target_audience", "Businesses & Enterprises"),
            support_duration=p.get("support_duration", "3 Months"),
            domain_included=False,
            hosting_included=False,
            admin_panel=True,
            is_active=True,
            is_featured=p.get("is_featured", False),
            badge=p.get("badge", ""),
            sort_order=idx,
        )
        db.session.add(pkg)
        db.session.flush()
        for f_idx, feat in enumerate(p["features"], start=1):
            db.session.add(PackageFeature(package_id=pkg.id, feature_text=feat, sort_order=f_idx))
        created_pkgs[p["name"]] = pkg

    # 5. Add-on Services (14 items)
    addons = [
        ("Extra website page", "₹500–₹1,000", 500, "Additional designed & responsive page"),
        ("Logo design", "₹999–₹2,499", 999, "Custom brand logo with source files"),
        ("WhatsApp integration", "₹999", 999, "Click-to-chat floating button & quick links"),
        ("Enquiry form", "₹999", 999, "Custom lead capture form with notifications"),
        ("Admin panel", "₹5,000–₹15,000", 5000, "Dynamic CMS / dashboard to manage content"),
        ("Payment gateway integration", "₹2,999–₹5,999", 2999, "Razorpay / PhonePe / Stripe integration"),
        ("SEO basic setup", "₹2,999", 2999, "Meta tags, sitemap, robots & basic on-page SEO"),
        ("Google Analytics setup", "₹999", 999, "GA4 tracking and conversion setup"),
        ("Google Business Profile setup", "₹1,999–₹3,999", 1999, "Local listing setup & optimization"),
        ("Live chat integration", "₹1,499", 1499, "Tawk.to / WhatsApp live widget"),
        ("Email integration", "₹999", 999, "SMTP / business email enquiry delivery"),
        ("API integration", "₹2,999+", 2999, "Third-party REST API integration"),
        ("Website redesign", "₹4,999+", 4999, "Modern UI overhaul of existing website"),
        ("Extra month maintenance", "₹999–₹2,999", 999, "Extended technical support & minor edits"),
    ]
    for idx, (name, label, base, desc) in enumerate(addons, start=1):
        db.session.add(AddonService(name=name, price_label=label, base_price=base, description=desc, sort_order=idx))

    # 6. Annual Renewal / Maintenance Plans
    renewals = [
        ("Basic", 2999, "Essential yearly care for small websites", "Bug fixing\nMinor content updates\nRegular backups\nTechnical assistance"),
        ("Standard", 4999, "Recommended for growing business sites", "Bug fixing\nMinor content updates\nRegular backups\nSecurity updates\nTechnical assistance\nWebsite monitoring"),
        ("Premium", 8999, "Priority support for dynamic & CMS websites", "Everything in Standard\nPriority response\nMonthly performance check\nCMS & plugin updates"),
        ("Advanced", 14999, "Dedicated care for e-commerce & custom software", "Everything in Premium\nDatabase optimization\nSecurity audits\nMinor feature tweaks\nDedicated monitoring"),
    ]
    created_plans = {}
    for idx, (name, price, desc, feats) in enumerate(renewals, start=1):
        rp = RenewalPlan(name=name, annual_price=price, description=desc, features_text=feats, sort_order=idx)
        db.session.add(rp)
        db.session.flush()
        created_plans[name] = rp

    # 7. Sample Clients
    c1 = Client(
        name="Dr. Rajesh Verma",
        company_name="Apex Care Hospital",
        phone="9829012345",
        email="info@apexcarejaipur.com",
        city="Jaipur",
        address="Malviya Nagar, Jaipur",
        notes="Interested in Hospital Website & future HMS upgrade.",
    )
    c2 = Client(
        name="Anil Agarwal",
        company_name="Sitapura Steel Works",
        phone="9829054321",
        email="anil@sitapurasteel.in",
        city="Jaipur",
        address="Sitapura Industrial Area, Jaipur",
        notes="Requires GST Billing & Inventory software.",
    )
    db.session.add_all([c1, c2])
    db.session.flush()

    # 8. Sample Leads
    leads = [
        Lead(
            name="Suresh Sharma",
            company_name="Bright Future Coaching",
            phone="9785011223",
            email="suresh@brightfuture.in",
            source="Google Maps",
            interest_type="website",
            package_id=created_pkgs["Institute Website Package"].id,
            estimated_value=19999,
            status="Interested",
            follow_up_date=date.today() + timedelta(days=1),
            notes="Mansarovar branch; wants admission form & course page.",
            assigned_to_id=admin.id,
        ),
        Lead(
            name="Neha Gupta",
            company_name="VKI Logistics Pvt Ltd",
            phone="9928033445",
            email="neha@vkilogistics.com",
            source="IndiaMART",
            interest_type="software",
            package_id=created_pkgs["Transport Management Software"].id,
            estimated_value=45000,
            status="Quotation Sent",
            follow_up_date=date.today() + timedelta(days=2),
            notes="Asked for vehicle & trip tracking demo.",
            assigned_to_id=admin.id,
        ),
        Lead(
            name="Vikas Jain",
            company_name="Jain Print & Design",
            phone="9414099887",
            source="LinkedIn",
            interest_type="both",
            estimated_value=25000,
            status="Contacted",
            follow_up_date=date.today() + timedelta(days=3),
            notes="Potential white-label vendor partner (10% commission model).",
            assigned_to_id=sales_user.id,
        ),
        Lead(
            name="Pooja Mehta",
            company_name="Vaishali Estates",
            phone="9602077889",
            source="Justdial",
            interest_type="website",
            package_id=created_pkgs["Real Estate Website Package"].id,
            estimated_value=24999,
            status="New",
            follow_up_date=date.today(),
            notes="Needs property listings with search & filter.",
            assigned_to_id=admin.id,
        ),
    ]
    db.session.add_all(leads)
    db.session.flush()

    # 9. Sample Quotation (Gold Website Quotation Card)
    q1 = Quotation(
        quote_number="MT-QT-2026-001",
        client_id=c1.id,
        client_name=c1.name,
        client_company=c1.company_name,
        client_phone=c1.phone,
        client_email=c1.email,
        title="Gold Website Package",
        subtitle="Dynamic business website with Admin Panel / CMS & 3 months support",
        package_type="website",
        package_id=created_pkgs["Gold Website"].id,
        subtotal=17999,
        discount=0,
        gst_extra=True,
        total_amount=17999,
        included_features="\n".join(
            [
                "8–10 pages",
                "Premium UI/UX",
                "Dynamic website",
                "Admin panel / CMS",
                "WhatsApp integration",
                "Advanced contact forms",
                "Blog / News section",
                "Basic SEO setup & Google Analytics",
                "3 months technical support",
            ]
        ),
        terms_text=(
            "Payment Terms: 50% advance before project start, 30% after design approval / milestone, "
            "20% before final delivery/handover.\n"
            "Domain, hosting, premium plugins & paid APIs billed separately as applicable.\n"
            "GST extra as applicable. Written scope and revision limits apply."
        ),
        status="Sent",
        valid_until=date.today() + timedelta(days=15),
        created_by_id=admin.id,
    )
    db.session.add(q1)
    db.session.flush()
    db.session.add_all(
        [
            QuotationItem(quotation_id=q1.id, item_type="package", description="Gold Website Development Charges", amount=17999, sort_order=1),
            QuotationItem(quotation_id=q1.id, item_type="addon", description="Domain & Hosting", note="As applicable", amount=0, is_as_applicable=True, sort_order=2),
        ]
    )

    # 10. Sample Project & 50/30/20 Payments
    proj1 = Project(
        project_code="MT-PRJ-001",
        title="Apex Care Hospital Website",
        client_id=c1.id,
        quotation_id=q1.id,
        package_id=created_pkgs["Gold Website"].id,
        project_type="website",
        total_value=17999,
        status="In Progress",
        start_date=date.today() - timedelta(days=10),
        target_date=date.today() + timedelta(days=15),
        support_end_date=date.today() + timedelta(days=105),
        notes="Homepage approved; working on doctor profiles & appointment form.",
    )
    proj2 = Project(
        project_code="MT-PRJ-002",
        title="Sitapura Steel Billing Software",
        client_id=c2.id,
        package_id=created_pkgs["Billing & Invoice Software"].id,
        project_type="software",
        total_value=24999,
        status="Design Review",
        start_date=date.today() - timedelta(days=5),
        target_date=date.today() + timedelta(days=25),
        support_end_date=date.today() + timedelta(days=115),
        notes="GST invoice template finalized.",
    )
    db.session.add_all([proj1, proj2])
    db.session.flush()

    db.session.add_all(
        [
            Payment(project_id=proj1.id, client_id=c1.id, milestone="Advance (50%)", amount=9000, payment_date=date.today() - timedelta(days=10), payment_mode="UPI", reference_no="UPI-MT-1001", status="Received"),
            Payment(project_id=proj2.id, client_id=c2.id, milestone="Advance (50%)", amount=12500, payment_date=date.today() - timedelta(days=5), payment_mode="Bank Transfer", reference_no="NEFT-SSW-442", status="Received"),
        ]
    )

    # 11. Sample Renewal Record
    db.session.add(
        RenewalRecord(
            client_id=c1.id,
            project_id=proj1.id,
            renewal_plan_id=created_plans["Standard"].id,
            item_name="Apex Care Annual Maintenance",
            renewal_date=date.today() + timedelta(days=355),
            amount=4999,
            status="Active",
            notes="Domain/hosting billed separately.",
        )
    )

    # 12. Sample Daily Sales Log
    db.session.add(
        DailySalesLog(
            log_date=date.today(),
            calls_made=28,
            vendor_calls=6,
            interested_count=5,
            demos_done=2,
            quotes_sent=2,
            advance_collected=12500,
            notes="Focused on Sitapura & Malviya Nagar prospects.",
            user_id=admin.id,
        )
    )

    # 13. Activity Log
    db.session.add(
        ActivityLog(
            user_id=admin.id,
            user_name=admin.name,
            action="System Initialized",
            entity_type="System",
            details="Seeded Mitradeep Technologies website & software catalogs, add-ons, renewals, and sample pipeline.",
        )
    )

    db.session.commit()
