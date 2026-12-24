# Mitradeep Technologies — Python Admin Panel

A full-featured Flask admin panel for **Mitradeep Technologies (Jaipur)** built from the Website & Software Packages Pricing specification.

## Features
- **Authentication & RBAC**: Secure login (`admin`, `manager`, `sales` roles) + activity logs
- **Dual Package Catalog**: Separate **Website Packages** (7 core + 5 industry-specific) and **Software Packages** (7 general tiers + 10 industry solutions) with dynamic DB-driven features (`PackageFeature` relational table), active/inactive toggles, and custom-quote / fixed pricing support
- **Categories, Add-on Services & Renewals (AMC)**: 14 pre-seeded add-on services and 4 annual maintenance tiers (`Basic`, `Standard`, `Premium`, `Advanced`)
- **Leads & Client CRM**: Track leads from Google Maps, IndiaMART, Justdial, LinkedIn, Instagram, Vendor referrals, and convert leads to clients
- **Quotation Builder & Printable Card**: Auto-loads package features and pricing with 50/30/20 payment terms, GST disclaimer, and one-click conversion to a project
- **Orders / Projects & Milestone Payments**: Track 50% Advance / 30% Design Approval / 20% Final Delivery payments
- **Daily Sales Tracker**: Track daily calls (40), vendor calls (10), interested (8), demos (4), quotes (3), and ₹50k advance target

## Local Setup
```bash
pip install -r requirements.txt
python app.py
```
Default credentials:
- Email: `admin@mitradeep.com`
- Password: `Admin@123`

(Override via `ADMIN_EMAIL` / `ADMIN_PASSWORD` environment variables.)

## Deploy on Render
Includes `render.yaml` and `Procfile` for one-click deployment using Gunicorn.
- Health check endpoint: `/health`
- Uses `DATABASE_URL` (PostgreSQL) automatically if provided; falls back to SQLite locally.
