# -*- coding: utf-8 -*-
import sqlite3
from pathlib import Path

conn = sqlite3.connect(Path("data/gautam_ai.db"))
cols = [r[1] for r in conn.execute("PRAGMA table_info(company_employees)").fetchall()]

new_cols = {
    "education": "TEXT DEFAULT 'B.Tech / MBA'",
    "hired_at": "TEXT DEFAULT '01 Dec 2026, 10:00 AM'",
    "shift_timing": "TEXT DEFAULT '24x7 AI Shift (IST)'",
    "salary_inr": "TEXT DEFAULT '₹0 (AI Agent - API Cost Only)'",
    "does_work": "TEXT DEFAULT ''",
    "does_not_work": "TEXT DEFAULT ''",
    "performance": "TEXT DEFAULT '4.9/5'"
}
for col, col_def in new_cols.items():
    if col not in cols:
        conn.execute(f"ALTER TABLE company_employees ADD COLUMN {col} {col_def}")

HR_DATA = {
    "ALEX":     ("MBA (IIM)", "01 Dec 2026, 09:00 AM", "24x7 Active", "₹150/mo API Share", "Poori company manage karna, team ko kaam baantna, CEO ko guide karna", "Direct coding ya graphic editing nahi karta", "4.9/5"),
    "JARVIS":   ("BBA + AI Ops", "01 Dec 2026, 09:05 AM", "24x7 Active", "₹80/mo API Share", "CEO schedule, laptop files check, daily briefing & reminders", "Budget approval ya hiring nahi karta", "4.9/5"),
    "SOPHIA":   ("MBA in HR", "01 Dec 2026, 09:10 AM", "09:00 AM - 09:00 PM", "₹60/mo API Share", "Hiring, employee directory, performance tracking & team culture", "Software coding ya video editing nahi karti", "4.8/5"),
    "VICTOR":   ("B.Tech + Operations", "02 Dec 2026, 10:00 AM", "24x7 Active", "₹50/mo API Share", "Daily operations, workflow automation & bottleneck solving", "Sales calls ya social media posts nahi karta", "4.7/5"),
    "ETHAN":    ("PMP Certified, B.Tech", "02 Dec 2026, 10:15 AM", "10:00 AM - 08:00 PM", "₹50/mo API Share", "Project deadlines, task tracking & sprint planning", "Finance audit ya graphic design nahi karta", "4.8/5"),
    "NEON":     ("B.Tech CS (IIT)", "03 Dec 2026, 11:00 AM", "24x7 Active", "₹120/mo API Share", "Full-stack websites, Python/React code, APIs & bug fixing", "Marketing ads ya HR hiring nahi karta", "5.0/5"),
    "LUCAS":    ("B.Tech IT", "03 Dec 2026, 11:30 AM", "10:00 AM - 10:00 PM", "₹80/mo API Share", "Android apps, APK/AAB builds & Play Store optimization", "Web backend ya finance accounting nahi karta", "4.8/5"),
    "ARIA":     ("B.Des (UI/UX)", "04 Dec 2026, 09:30 AM", "10:00 AM - 07:00 PM", "₹40/mo API Share", "App/Web UI design, wireframes & user experience", "Backend server code ya sales nahi karti", "4.8/5"),
    "SENTINEL": ("MCA (QA Specialist)", "04 Dec 2026, 10:00 AM", "24x7 Active", "₹40/mo API Share", "Software testing, bug finding & quality checks", "Naya feature design ya marketing nahi karta", "4.7/5"),
    "CYRUS":    ("M.Tech Cyber Security", "05 Dec 2026, 09:00 AM", "24x7 Active", "₹50/mo API Share", "API key security, data safety & vulnerability checks", "Content writing ya video editing nahi karta", "4.9/5"),
    "PIXEL":    ("BFA Graphic Design", "05 Dec 2026, 11:00 AM", "10:00 AM - 08:00 PM", "₹40/mo API Share", "Logos, YouTube thumbnails, posters & brand kit", "Coding ya finance management nahi karti", "4.8/5"),
    "VISION":   ("Mass Comm & Digital Media", "06 Dec 2026, 09:30 AM", "24x7 Active", "₹70/mo API Share", "YouTube scripts, viral titles, SEO tags & channel growth", "Software coding ya HR work nahi karta", "4.9/5"),
    "RYAN":     ("Diploma in Video & VFX", "06 Dec 2026, 10:30 AM", "11:00 AM - 09:00 PM", "₹40/mo API Share", "Video pacing, reel hooks, retention & editing plan", "Finance ya server deployment nahi karta", "4.7/5"),
    "ATLAS":    ("M.Sc Data & Research", "07 Dec 2026, 09:00 AM", "24x7 Active", "₹50/mo API Share", "Market research, competitor analysis & trend reports", "Direct coding ya customer support nahi karta", "4.8/5"),
    "NOVA":     ("MBA Marketing", "07 Dec 2026, 10:00 AM", "24x7 Active", "₹70/mo API Share", "Instagram posts, Meta Ads, captions & brand growth", "Backend coding ya security audit nahi karti", "4.9/5"),
    "REX":      ("MBA Sales", "08 Dec 2026, 09:30 AM", "09:00 AM - 09:00 PM", "₹40/mo API Share", "Client closing, pricing strategy & lead conversion", "App development ya video editing nahi karta", "4.8/5"),
    "LEO":      ("BBA Business Dev", "08 Dec 2026, 10:00 AM", "10:00 AM - 08:00 PM", "₹40/mo API Share", "New partnerships, B2B deals & revenue ideas", "Coding ya graphic design nahi karta", "4.7/5"),
    "EMMA":     ("BA Communication", "09 Dec 2026, 09:00 AM", "24x7 Active", "₹30/mo API Share", "Customer support, client queries & feedback handling", "Technical coding ya finance audit nahi karti", "4.8/5"),
    "FINZO":    ("CA / MBA Finance", "09 Dec 2026, 09:30 AM", "24x7 Active", "₹50/mo API Share", "₹1,000 monthly API budget, profit-loss & cost control", "Marketing ya software coding nahi karta", "4.9/5")
}

for emp_id, vals in HR_DATA.items():
    conn.execute("""
        UPDATE company_employees
        SET education=?, hired_at=?, shift_timing=?, salary_inr=?, does_work=?, does_not_work=?, performance=?
        WHERE id=?
    """, (*vals, emp_id))

conn.commit()
conn.close()
print("All 19 employees HR profiles updated!")
