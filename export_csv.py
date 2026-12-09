"""Export leads (contact info + latest estimate) to leads.csv.   Usage: python export_csv.py [visa.db]"""
import csv
import sqlite3
import sys

db = sqlite3.connect(sys.argv[1] if len(sys.argv) > 1 else "visa.db")
rows = db.execute("""
SELECT u.user_id, u.username, u.first_name, u.last_name, u.patronymic, u.sex, u.age, u.phone, u.email, u.city,
       u.lang, u.followup, u.help_interest, u.source,
       r.country, r.pct, r.rule_pct, r.ai_pct, r.outcome, datetime(r.created_at,'unixepoch')
FROM users u LEFT JOIN results r ON r.id = (SELECT MAX(id) FROM results WHERE user_id = u.user_id)
WHERE u.consent = 1 ORDER BY u.created_at DESC""").fetchall()
head = ["user_id", "telegram_username", "first_name", "last_name", "patronymic", "sex", "age", "phone", "email", "city",
        "lang", "ok_to_follow_up", "wants_help", "heard_from", "country", "final_pct", "rule_pct", "ai_pct", "outcome", "result_date"]
with open("leads.csv", "w", newline="", encoding="utf-8-sig") as f:   # utf-8-sig: Excel shows Armenian/Russian correctly
    w = csv.writer(f)
    w.writerow(head)
    w.writerows(rows)
print(f"{len(rows)} rows -> leads.csv")
