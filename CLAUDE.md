# HRIS - Sistem Absensi

Final-year Industrial Engineering project (Universitas Sangga Buana YPKP): a web-based HR Information System with employee attendance management for an Indonesian small-to-medium business.

**Status: MVP for demo. Ship working software, not a polished product, unless told otherwise.**

## Tech stack (locked, do not deviate)

- Backend: Django 5.x, Python 3.11+
- Database: SQLite (no PostgreSQL for this timeline)
- Frontend: Django templates + the CSS copied from `docs/prototype.html` (copy it over, do not rewrite)
- PDF export: out of scope — browser print (`Ctrl+P`) is the substitute
- UI language: Bahasa Indonesia (all user-facing text)
- Code language: English (variables, function names, comments)
- Time zone: `Asia/Jakarta`

## Design source of truth

`docs/prototype.html` is a complete static HTML/CSS prototype of every screen, layout, color token, and typographic choice. Before building or changing any UI, read it. Reuse its CSS classes and structure as-is in Django templates — do not redesign.

Key tokens: paper/ink color system (`--paper`, `--ink`, `--ink-2/3/4`), status colors (`--present`, `--late`, `--alpha`, `--info`, `--pending`), fonts (Plus Jakarta Sans / JetBrains Mono / Crimson Pro), sidebar + topbar app shell, card-based layout, pill status badges.

## User roles

- **Karyawan** (employee) — check-in/out, leave requests, monthly recap
- **Manager** — approves/rejects leave requests for their team, sees team dashboard
- **HR & Admin** — company-wide dashboard, employee master list, also approves leave (ditembuskan/cc'd on all approvals)

Role-based routing after login: each role lands on its own dashboard and only sees its own sidebar nav.

## MVP scope (build exactly this, no more)

1. Login with 3 demo accounts (Karyawan, Manager, HR) — role-based routing
2. Karyawan: dashboard with check-in/out, leave request form (no file upload), monthly recap on screen
3. Manager: approval queue with approve/reject buttons (no real emails)
4. HR: dashboard + company-wide employee list with attendance stats
5. Seed data so all three views look populated

### Out of scope — do not build, even if it seems nice to have

- PDF export, Excel export, email notifications, file uploads
- Banner editor (the HR announcement banner is hardcoded)
- Profile editing (display only)
- HR master data CRUD (a read-only employee table is enough)
- Settings page, Rekap per Divisi, mobile responsive polish, deployment

## Business rules

- Jam kerja (work hours): **08:00–17:00**
- Toleransi telat (late tolerance): **15 menit** — check-in after 08:15 is marked "Telat"
- Cuti tahunan (annual leave): **12 hari/tahun**
- Approval flow: **Manager approves or rejects** leave requests for their team members; **HR is cc'd (ditembuskan)** automatically on every approved/rejected request — HR does not need to take action but can also approve directly from their own queue.

## Demo credentials (seed data)

Run `python manage.py seed_data --flush` to (re)populate. All demo accounts share password `demo1234`:

- Karyawan: `rey.aditya@perusahaan.co.id` — Rey Aditya Pratama, NIK 2024001, Operasional, reports to Sari
- Manager: `sari.wulandari@perusahaan.co.id` — Sari Wulandari, NIK 2019004, Operasional
- HR & Admin: `indah.permatasari@perusahaan.co.id` — Indah Permatasari, NIK 2018002, HR & Admin

Plus 7 more Operasional employees reporting to Sari (Andi Darmawan, Dina Maharani, Andika Nugroho, Fitri Handayani, Yoga Saputra, Bambang Suprapto, Nadia Larasati) — all named after `docs/prototype.html` for visual continuity.

Django admin superuser: `admin@hris.local` / `admin1234` (note: login is by full email, not just "admin", since `accounts.User` uses email as `USERNAME_FIELD`).

## Apps

- `accounts` — auth, custom user/role model
- `employees` — employee master data, departments, positions
- `attendance` — check-in/check-out records, monthly recap
- `leaves` — leave requests, approval flow, leave balance
- `core` — shared/cross-cutting concerns (e.g. dashboard routing, banner)
