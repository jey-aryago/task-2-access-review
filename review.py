"""Task 2: Quarterly User Access Review - leavers and expired contractors.

Follows policy/ACCESS-POLICY.md (review date 30 Nov 2026, IST = UTC+5:30).
Run from the kit folder:  python review.py
Writes: leaver_findings.csv
"""
import csv
import re
from datetime import datetime, date, timedelta, time

REVIEW_DATE = date(2026, 11, 30)
IST = timedelta(hours=5, minutes=30)


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def parse_day(s):
    """HR dates appear as DD-MM-YYYY and YYYY-MM-DD."""
    s = s.strip()
    if not s:
        return None
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        return datetime.strptime(s, "%Y-%m-%d").date()
    return datetime.strptime(s, "%d-%m-%Y").date()


def utc_to_ist(s):
    """'2026-11-14T19:05:33Z' or '2026-11-12 09:57:01 UTC' -> naive IST datetime."""
    s = s.strip().replace(" UTC", "").replace("Z", "").replace("T", " ")
    if not s:
        return None
    return datetime.strptime(s, "%Y-%m-%d %H:%M:%S") + IST


def booking_ist(s):
    s = s.strip()
    return datetime.strptime(s, "%d/%m/%Y %H:%M") if s else None


def norm_name(n):
    n = " ".join(n.split()).lower()
    if "," in n:
        last, first = [p.strip() for p in n.split(",", 1)]
        n = f"{first} {last}"
    return n


def norm_email(e):
    return e.strip().lower().replace("@ghatpathcoaches.example", "@ghatpath.example")


def fmt(dt):
    return dt.strftime("%d %b %Y %H:%M IST")


# ---------- people ----------
current = {}
for r in read("hr/hr_roster.csv"):
    r["join"] = parse_day(r["join_date"])
    r["exit"] = parse_day(r["exit_date"])
    old = current.get(r["employee_id"])
    if old is None or r["join"] > old["join"]:   # latest join_date is current
        current[r["employee_id"]] = r

people = {}  # id -> dict(name, kind, cutoff_day, problem)
for eid, r in current.items():
    people[eid] = dict(id=eid, name=" ".join(r["full_name"].split()), kind="employee",
                       title=r["job_title"], gone=False)
    if r["status"] == "Left" and r["exit"] and r["exit"] <= REVIEW_DATE:
        people[eid].update(gone=True, last_day=r["exit"], problem="Leaver",
                           why=f"left on {r['exit']:%d %b %Y}")
contractors = read("hr/contractors.csv")
for c in contractors:
    end = parse_day(c["access_end"])
    people[c["contractor_id"]] = dict(id=c["contractor_id"], name=c["full_name"], kind="contractor",
                                      title=c["contractor_role"], gone=False,
                                      email=norm_email(c["work_email"]), sponsor=c["sponsor_employee_id"])
    if end < REVIEW_DATE:   # access_end is the last allowed day
        people[c["contractor_id"]].update(gone=True, last_day=end, problem="Contractor expired",
                                          why=f"contract ended {end:%d %b %Y}")

by_name = {}
for p in people.values():
    by_name.setdefault(norm_name(p["name"]), []).append(p["id"])
by_cemail = {p["email"]: p["id"] for p in people.values() if p.get("email")}

# ---------- match accounts (policy section 6) ----------
directory = read("exports/directory_accounts.csv")
dir_by_user, dir_by_email = {}, {}
for a in directory:
    pid = a["employee_id"].strip()
    how = "employee_id"
    if not pid:
        if norm_email(a["email"]) in by_cemail:
            pid, how = by_cemail[norm_email(a["email"])], "contractor_email"
        elif len(by_name.get(norm_name(a["display_name"]), [])) == 1:
            pid, how = by_name[norm_name(a["display_name"])][0], "name"
    a["pid"] = pid or None
    dir_by_user[a["username"]] = a
    dir_by_email[norm_email(a["email"])] = a

sessions = {}
for s in read("exports/vpn_sessions.csv"):
    sessions.setdefault(s["username"], []).append(s)

accounts = []  # (system, account, pid, enabled, [activity datetimes IST], extra-evidence)
for a in directory:
    if a["account_type"] != "user" and not a["pid"]:
        continue
    acts = [utc_to_ist(a["last_logon_utc"])] if a["last_logon_utc"] else []
    accounts.append(("directory", a["username"], a["pid"], a["enabled"] == "TRUE", acts, {}))

for b in read("exports/booking_console_users.csv"):
    e = norm_email(b["login_email"])
    pid = dir_by_email[e]["pid"] if e in dir_by_email else by_cemail.get(e)
    acts = [booking_ist(b["last_login_ist"])] if b["last_login_ist"] else []
    accounts.append(("booking_console", b["login_email"], pid, b["status"] in ("Active", "Locked"),
                     acts, {"status": b["status"]}))

for f in read("exports/finance_users.csv"):
    if f["type"] != "named":
        continue
    pid = f["user_code"][:3] + "-" + f["user_code"][3:]
    acts = [utc_to_ist(f["last_login"])] if f["last_login"] else []
    accounts.append(("finance", f["user_code"], pid if pid in people else None, f["active"] == "Y", acts, {}))

for v in read("exports/vpn_accounts.csv"):
    d = dir_by_user.get(v["username"])
    sess = sessions.get(v["username"], [])
    acts = [utc_to_ist(s["start_utc"]) for s in sess]
    accounts.append(("vpn", v["username"], d["pid"] if d else None, v["enabled"] == "yes", acts,
                     {"sessions": sess}))

# ---------- findings ----------
ACTION_URGENT = ("URGENT - tell the security lead today as a possible incident. Disable all of this "
                 "person's accounts. Keep all logs. Do not contact the former employee.")
ACTION_LEAVER = "Disable within 1 working day."
ACTION_CTR = "Disable within 1 working day and tell the sponsor ({})."

rows = []
for system, acct, pid, enabled, acts, extra in accounts:
    p = people.get(pid)
    if not p or not p["gone"]:
        continue
    cutoff = datetime.combine(p["last_day"], time(23, 59, 59))
    after = sorted(t for t in acts if t and t > cutoff)
    if after:
        detail = ", ".join(fmt(t) for t in after)
        if system == "vpn":
            parts = []
            for s in extra["sessions"]:
                st = utc_to_ist(s["start_utc"])
                if st > cutoff:
                    mb = (int(s["bytes_in"]) + int(s["bytes_out"])) / 1e6
                    parts.append(f"{s['session_id']} {fmt(st)} to {fmt(utc_to_ist(s['end_utc']))} "
                                 f"from {s['client_ip']}, {mb:.0f} MB")
            detail = "; ".join(parts)
        rows.append(dict(severity="Critical", person=p["name"], person_id=pid, system=system, account=acct,
                         problem=f"Used AFTER leaving ({p['why']}): {detail}"
                                 + ("" if enabled else " (account now disabled)"),
                         action=ACTION_URGENT))
    if enabled:
        status = f" (status {extra['status']} - still counts as on)" if extra.get("status") == "Locked" else ""
        rows.append(dict(severity="High", person=p["name"], person_id=pid, system=system, account=acct,
                         problem=f"{p['problem']}: {p['why']} but account is still enabled{status}",
                         action=ACTION_LEAVER if p["kind"] == "employee"
                         else ACTION_CTR.format(p.get("sponsor"))))

order = {"Critical": 0, "High": 1}
rows.sort(key=lambda r: (order[r["severity"]], r["person"], r["system"]))
with open("leaver_findings.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=["severity", "person", "person_id", "system", "account", "problem", "action"])
    w.writeheader()
    w.writerows(rows)
for r in rows:
    print(f"{r['severity']:8} {r['person']:20} {r['system']:15} {r['account']:40} {r['problem']}")
print(len(rows), "rows")
