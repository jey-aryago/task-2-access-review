# Task 2: Quarterly User Access Review

**Company:** Ghatpath Coach Lines Pvt Ltd (fictional) · **Review date:** Monday 30 November 2026 (exports taken 09:00 IST)
**Prepared by:** Jey-ar Molina Yago · **Rulebook:** `policy/ACCESS-POLICY.md` v1.3

## How I checked

1. **The rule.** A leaver may keep access until 23:59:59 IST on their last working day (`exit_date`). A contractor may keep access until the end of their `access_end` day. After that, every account must be off. Any sign-in after that time is a possible security incident, which must be escalated the same day. An account left enabled must be disabled within 1 working day.
2. **Who left.** I read `hr/hr_roster.csv` and filtered `status` = Left: 26 rows. The dates come in two formats (`19-01-2026` and `2026-11-14`), so I read both. GCL-0060 (Komal Salunkhe) appears twice. The policy says the row with the latest `join_date` is current. Her newest row (joined 2026-02-02) is Active, so she is a current employee and not a leaver. That leaves **25 leavers**.
3. **Directory.** For each leaver, I found the account in `exports/directory_accounts.csv` by `employee_id` and checked `enabled` = TRUE. Where `employee_id` was blank, I matched by email or by exact name.
4. **VPN.** I checked `exports/vpn_accounts.csv` by username, and `exports/vpn_sessions.csv` for sessions after the exit. Session times are in UTC, so I converted them to IST (+5:30).
5. **Contractors.** In `hr/contractors.csv`, three contracts had ended before 30 Nov 2026: CTR-04, CTR-09 and CTR-12. CTR-07's contract ends on 30 Nov, the review day, so that contractor is still allowed.
6. I also checked the Booking Console and Finance System, because a leaver should have no account in any system. A Booking Console account that is `Locked` still counts as on, because any admin can unlock it in seconds.

The script that does all this is `review.py`. Run it with `python review.py` and it writes `leaver_findings.csv`.

## The list

| # | Person | System | Account | Problem | What to do |
|---|---|---|---|---|---|
| 1 | **Aarti Deshpande** (GCL-0181) | VPN | `aarti.deshpande` | **CRITICAL: used after leaving.** Left 14 Nov 2026. Two VPN sessions afterwards, both from 192.0.2.201: 15 Nov 00:35–03:18 IST (392 MB) and 21 Nov 22:10–23:32 IST (614 MB). The account is still enabled. | Escalate to the security lead today as a possible incident. Disable all her accounts. Keep all logs. Do not contact her. |
| 2 | **Aarti Deshpande** (GCL-0181) | Directory | `aarti.deshpande` | **CRITICAL: used after leaving.** Directory sign-in on 21 Nov 2026 22:11 IST, a week after her exit. The account is still enabled. | Same as row 1. |
| 3 | **Ashwini Ghorpade** (GCL-0138) | Booking Console | `ashwini.ghorpade@ghatpath.example` | **CRITICAL: used after leaving.** Left 31 Oct 2026. Signed in on 02 Nov 2026 10:12 IST. The account is still Active. | Escalate to the security lead today. Disable the account. Keep all logs. Do not contact her. |
| 4 | Harshad Shaikh (GCL-0182) | Directory | `harshad.shaikh` | Left 16 Oct 2026. The account is still enabled. | Disable within 1 working day. |
| 5 | Harshad Shaikh (GCL-0182) | VPN | `harshad.shaikh` | Left 16 Oct 2026. The VPN account is still enabled. | Disable within 1 working day. |
| 6 | Harshad Shaikh (GCL-0182) | Finance | `GCL0182` | Left 16 Oct 2026. The account is still active and can create payments (`payment_creator`). | Disable within 1 working day. |
| 7 | Madhuri Gavade (GCL-0037) | VPN | `madhuri.gavade` | Left 30 Sep 2026. Her directory account is off, but the VPN account is still enabled, in the **admin** group. | Disable within 1 working day. |
| 8 | Nikhil Ghorpade (GCL-0028) | Booking Console | `nikhil.ghorpade@ghatpath.example` | Left 14 Aug 2026. The account is still Active (counter_supervisor). | Disable within 1 working day. |
| 9 | Pallavi Hiremath (GCL-0049) | Booking Console | `pallavi.hiremath@ghatpath.example` | Left 30 Oct 2026. The status is `Locked`, which still counts as on, and the account keeps its refund role. | Disable within 1 working day. |
| 10 | Kailas Sawant (CTR-12, Kalpak Infotech) | VPN | `ext.kailas.sawant` | The contract ended 15 Nov 2026. The directory account is off, but the VPN account (vendor group) is still enabled. | Disable within 1 working day and tell the sponsor (GCL-0188). |
| 11 | Seema Pujari (CTR-04, Sahaj Callcare) | Directory | `ext.seema.pujari` | The contract ended 31 Oct 2026. The account is still enabled, and its `employee_id` is blank (I matched it by email). | Disable within 1 working day and tell the sponsor (GCL-0154). |
| 12 | Seema Pujari (CTR-04, Sahaj Callcare) | Booking Console | `ext.seema.pujari@ghatpath.example` | The contract ended 31 Oct 2026. The account is still Active. | Disable within 1 working day and tell the sponsor (GCL-0154). |

**Total:** 3 critical rows (post-exit use) and 12 accounts still switched on, belonging to 8 people (6 leavers and 2 expired contractors).
The other 19 leavers, plus expired contractor CTR-09, have no enabled account in any of the four systems.

---

## Message to the IT team

> Hi team,
>
> I've finished the leaver check for the 30 November access review. Most of it is in good shape, but one thing can't wait.
>
> **Most urgent, today: Aarti Deshpande (GCL-0181).** Her last day was 14 November, but her VPN account was used twice afterwards. The sessions were on 15 Nov at 00:35 IST and 21 Nov at 22:10 IST, both from IP 192.0.2.201, and moved about 1 GB in total. Her directory account also signed in on 21 Nov at 22:11 IST. Both accounts are still enabled. We don't know who was behind these sessions, so please treat it as a possible incident: tell the security lead now, disable all her accounts, and keep every log. Please don't contact her; the security lead will decide on next steps.
>
> **Also today:** Ashwini Ghorpade (GCL-0138) left on 31 October, but her Booking Console login was used on 2 November at 10:12 IST, and it's still Active. Same steps as above.
>
> **Within 1 working day:** these accounts are still on for people who have left:
> - Harshad Shaikh: directory, VPN and **Finance (he can still create payments)**
> - Madhuri Gavade: VPN in the admin group
> - Nikhil Ghorpade and Pallavi Hiremath: Booking Console (Pallavi's is "Locked", which can be unlocked in seconds)
> - Contractors Kailas Sawant (VPN) and Seema Pujari (directory and Booking Console). Please let their sponsors know.
>
> Why the first two come first: someone actually used those accounts after the people left, so it may already be a real incident. The others are open doors that nobody has used yet, as far as these exports show.
>
> The full table is attached. Thanks a lot!
