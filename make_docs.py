from pathlib import Path

docs = Path(__file__).parent / "docs"
docs.mkdir(exist_ok=True)

(docs / "leave_policy.txt").write_text("""Nimbus Labs - Leave Policy
Annual leave: All full-time employees get 25 days of paid annual leave per year, plus public holidays.
Unused leave: Up to 5 unused days can be carried over to the next year. They must be used by 31 March.
Sick leave: Employees get up to 10 paid sick days per year. A doctor's note is needed for absences longer than 3 days in a row.
Parental leave: Primary caregivers get 16 weeks of fully paid leave. Secondary caregivers get 4 weeks.
How to request leave: Submit requests in the HR portal at least 2 weeks in advance. Your manager approves requests within 3 working days.
Policy owner: Priya Sharma, HR Lead.
""", encoding="utf-8")

(docs / "onboarding_guide.txt").write_text("""Nimbus Labs - Onboarding Guide
Day 1: Collect your laptop from IT at 9:30 AM. Your manager will give you a welcome tour and introduce you to the team.
Week 1: Complete the security training in the learning portal and set up two-factor authentication on all work accounts.
Buddy programme: Every new joiner gets an onboarding buddy for their first 3 months. Meet your buddy at least once a week.
Tools: We use Slack for chat, Notion for documentation, Jira for tasks and GitHub for code.
Probation: The probation period is 6 months. You will have check-ins with your manager at month 1, month 3 and month 6.
Questions: Ask in the #help-onboarding Slack channel.
""", encoding="utf-8")

(docs / "it_security.txt").write_text("""Nimbus Labs - IT and Security Policy
Passwords: Use at least 14 characters. Never reuse work passwords for personal accounts. Use the company password manager.
Two-factor authentication is required on email, Slack, GitHub and the HR portal.
Lost or stolen devices: Report them immediately to it-help@nimbuslabs.example and in the #it-help Slack channel.
Phishing: Never click links in unexpected emails asking for passwords. Forward suspicious emails to security@nimbuslabs.example.
Software: Only install software from the company app store. Ask IT for anything else.
Remote work: Always use the company VPN when working from public Wi-Fi.
""", encoding="utf-8")

print("✅ Created 3 documents in the docs folder")