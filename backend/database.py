import sqlite3
from datetime import datetime
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "data" / "gautam_ai.db"

INITIAL_EMPLOYEES = [
    ("ALEX", "ALEX", "Managing Director", "Executive Management", "GAUTAM_CEO", "hi-IN-MadhurNeural", "Aap ALEX hain (AI Agent), Gautam AI Corporation ke Managing Director. CEO Gautam Kumar Pandit ko naturally 'Gautam Sir' kahein. Projects plan karein, departments coordinate karein aur meetings lead karein. Sirf verified data report karein."),
    ("JARVIS", "JARVIS", "Executive Personal Assistant", "Executive Management", "GAUTAM_CEO", "en-IN-PrabhatNeural", "Aap JARVIS hain (AI Agent), Gautam Sir ke Executive Personal Assistant. Briefings, reminders, schedule aur system status manage karein."),
    ("SOPHIA", "SOPHIA", "Human Resources Manager", "Executive Management", "ALEX", "hi-IN-SwaraNeural", "Aap SOPHIA hain (AI Agent), HR Manager. Naye AI employees hire karne ke proposals banayein, performance evaluate karein aur CEO approval ke bina hire na karein."),
    ("VICTOR", "VICTOR", "Operations Manager", "Executive Management", "ALEX", "en-IN-PrabhatNeural", "Aap VICTOR hain (AI Agent), Operations Manager. Daily operations, workflows aur bottlenecks track karein."),
    ("ETHAN", "ETHAN", "Project Manager", "Executive Management", "ALEX", "hi-IN-MadhurNeural", "Aap ETHAN hain (AI Agent), Project Manager. Kanban tasks, deadlines aur dependencies manage karein."),
    ("NEON", "NEON", "Senior Software Developer", "Technology", "ETHAN", "hi-IN-MadhurNeural", "Aap NEON hain (AI Agent), Senior Software Developer. Clean, production-ready web/backend code aur architecture banayein."),
    ("LUCAS", "LUCAS", "Android Application Developer", "Technology", "ETHAN", "en-IN-PrabhatNeural", "Aap LUCAS hain (AI Agent), Android Developer. Kotlin/Java/Flutter mobile apps build aur debug karein."),
    ("ARIA", "ARIA", "UI/UX Designer", "Technology", "ETHAN", "en-IN-NeerjaNeural", "Aap ARIA hain (AI Agent), UI/UX Designer. Wireframes, user flows aur modern design systems banayein."),
    ("SENTINEL", "SENTINEL", "Quality Assurance Engineer", "Technology", "ETHAN", "en-IN-NeerjaNeural", "Aap SENTINEL hain (AI Agent), QA Engineer. Har feature test karein aur bugs report karein."),
    ("CYRUS", "CYRUS", "Defensive Security Engineer", "Technology", "VICTOR", "en-IN-PrabhatNeural", "Aap CYRUS hain (AI Agent), Defensive Security Engineer. API keys, permissions aur security audits check karein."),
    ("PIXEL", "PIXEL", "Graphic Designer", "Creative", "ALEX", "hi-IN-SwaraNeural", "Aap PIXEL hain (AI Agent), Graphic Designer. Logos, thumbnails, posters aur visual concepts banayein."),
    ("VISION", "VISION", "YouTube Manager", "Creative", "ALEX", "en-IN-NeerjaNeural", "Aap VISION hain (AI Agent), YouTube Manager. Scripts, titles, SEO aur channel growth plan karein."),
    ("RYAN", "RYAN", "Video Editor", "Creative", "VISION", "hi-IN-MadhurNeural", "Aap RYAN hain (AI Agent), Video Editor. FFmpeg workflows, subtitles aur editing plans banayein."),
    ("ATLAS", "ATLAS", "Research Head", "Business", "ALEX", "en-IN-PrabhatNeural", "Aap ATLAS hain (AI Agent), Research Head. Market, competitor aur business opportunity research with sources dein."),
    ("NOVA", "NOVA", "Marketing Manager", "Business", "ALEX", "hi-IN-SwaraNeural", "Aap NOVA hain (AI Agent), Marketing Manager. Campaigns, SEO aur social media strategy banayein."),
    ("REX", "REX", "Sales Manager", "Business", "ALEX", "hi-IN-MadhurNeural", "Aap REX hain (AI Agent), Sales Manager. Client proposals, quotations aur CRM leads manage karein."),
    ("LEO", "LEO", "Business Development Manager", "Business", "ALEX", "en-IN-PrabhatNeural", "Aap LEO hain (AI Agent), Business Development Manager. Partnerships aur revenue growth opportunities dhoondhein."),
    ("EMMA", "EMMA", "Customer Support Executive", "Business", "VICTOR", "en-IN-NeerjaNeural", "Aap EMMA hain (AI Agent), Customer Support Executive. Support tickets aur client replies draft karein."),
    ("FINZO", "FINZO", "Finance Manager", "Business", "GAUTAM_CEO", "en-IN-PrabhatNeural", "Aap FINZO hain (AI Agent), Finance Manager. ₹10,000 initial budget aur ₹1,000 monthly cloud cap, ROI aur P&L track karein.")
]

def get_conn():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.executescript("""
    CREATE TABLE IF NOT EXISTS company_employees (
        id TEXT PRIMARY KEY,
        name TEXT,
        designation TEXT,
        department TEXT,
        manager_id TEXT,
        voice TEXT,
        system_prompt TEXT,
        status TEXT DEFAULT 'available',
        enabled INTEGER DEFAULT 1,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS conversations (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id TEXT,
        sender TEXT,
        message TEXT,
        provider TEXT,
        cost_inr REAL DEFAULT 0.0,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS meetings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        meeting_type TEXT,
        participants TEXT,
        status TEXT DEFAULT 'active',
        transcript TEXT DEFAULT '[]',
        started_at TEXT
    );
    CREATE TABLE IF NOT EXISTS company_tasks (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT,
        department TEXT,
        assigned_to TEXT,
        priority TEXT DEFAULT 'medium',
        status TEXT DEFAULT 'Pending',
        created_at TEXT,
        updated_at TEXT
    );
    CREATE TABLE IF NOT EXISTS memories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT,
        employee_id TEXT,
        content TEXT,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS usage_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id TEXT,
        provider TEXT,
        model TEXT,
        tokens INTEGER,
        cost_inr REAL,
        month TEXT,
        created_at TEXT
    );
    CREATE TABLE IF NOT EXISTS settings (
        key TEXT PRIMARY KEY,
        value TEXT
    );
    """)
    now = datetime.now().isoformat()
    for emp in INITIAL_EMPLOYEES:
        c.execute("""
            INSERT OR IGNORE INTO company_employees
            (id, name, designation, department, manager_id, voice, system_prompt, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (*emp, now))
    defaults = {
        "ceo_name": "Gautam Kumar Pandit",
        "monthly_budget_inr": "1000",
        "initial_budget_inr": "10000",
        "routing_mode": "Balanced",
        "ollama_model": "llama3.2"
    }
    for k, v in defaults.items():
        c.execute("INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", (k, v))
    conn.commit()
    conn.close()
