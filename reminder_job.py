"""Sends the daily wind-down emails. Run every 15 minutes by GitHub Actions (see .github/workflows/remind.yml).
Needs these environment variables: DATABASE_URL, SMTP_USER, SMTP_PASSWORD."""
import os
import smtplib
from datetime import datetime
from email.message import EmailMessage
from zoneinfo import ZoneInfo

import psycopg2

WINDOW = 30  # minutes after the chosen time in which a reminder may still go out


def main():
    con = psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=15)
    cur = con.cursor()
    cur.execute("select id, username, name, remind_time, remind_tz, remind_msg, last_reminded from users "
                "where remind_on=1 and remind_time is not null and verified <> 0")
    rows = cur.fetchall()
    user, pw = os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"].replace(" ", "")
    sent = 0
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(user, pw)
        for uid, email, name, hm, tz, note, last in rows:
            try:
                now = datetime.now(ZoneInfo(tz or "Asia/Kolkata"))
                h, m = hm.split(":")
                diff = (now.hour * 60 + now.minute) - (int(h) * 60 + int(m))
                if not (0 <= diff < WINDOW) or last == now.date().isoformat():
                    continue
                msg = EmailMessage()
                msg["From"], msg["To"], msg["Subject"] = f"MindWell <{user}>", email, "🌙 Time to wind down"
                msg.set_content(f"Hi {name},\n\nIt is {hm}, your wind-down time.\n\n{note or 'Put the phone away, dim the lights and slow your breathing.'}"
                                "\n\nSleep well,\nMindWell\n\n(To stop these emails, turn the reminder off in the Sleep tab.)")
                smtp.send_message(msg)
                cur.execute("update users set last_reminded=%s where id=%s", (now.date().isoformat(), uid))
                con.commit()
                sent += 1
            except Exception as err:
                print("failed for user", uid, err)
                con.rollback()
    print("reminders sent:", sent)


if __name__ == "__main__":
    main()
