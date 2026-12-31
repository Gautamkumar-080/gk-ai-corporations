# -*- coding: utf-8 -*-
import sqlite3
from pathlib import Path

conn = sqlite3.connect(Path("data/gautam_ai.db"))
TEAM = [
    ("ALEX", "Arjun (अर्जुन)"),
    ("JARVIS", "Kabir (कबीर)"),
    ("SOPHIA", "Priya (प्रिया)"),
    ("VICTOR", "Vikram (विक्रम)"),
    ("ETHAN", "Rohan (रोहन)"),
    ("NEON", "Aditya (आदित्य)"),
    ("LUCAS", "Rahul (राहुल)"),
    ("ARIA", "Ananya (अनन्या)"),
    ("SENTINEL", "Siddharth (सिद्धार्थ)"),
    ("CYRUS", "Dev (देव)"),
    ("PIXEL", "Kavya (काव्या)"),
    ("VISION", "Aryan (आर्यन)"),
    ("RYAN", "Varun (वरुण)"),
    ("ATLAS", "Vivek (विवेक)"),
    ("NOVA", "Neha (नेहा)"),
    ("REX", "Karan (करण)"),
    ("LEO", "Nikhil (निखिल)"),
    ("EMMA", "Meera (मीरा)"),
    ("FINZO", "Amit (अमित)")
]
for emp_id, name in TEAM:
    conn.execute("UPDATE company_employees SET name = ? WHERE id = ?", (name, emp_id))
conn.commit()
conn.close()
print("All 19 names fixed cleanly!")
