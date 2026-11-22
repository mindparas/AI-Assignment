"""Generate deterministic, clearly synthetic datasets for the exercises."""
from __future__ import annotations

import csv
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

EMAIL_TEMPLATES = {
    "High": [
        ("URGENT: payment failed for order {order}", "The payment has failed and the customer is waiting. Please investigate and resolve this today."),
        ("Production service outage {ticket}", "The production service is unavailable for multiple customers. Please take action immediately."),
        ("Security alert: unusual account access", "A login from an unknown device was detected. Please secure the account now."),
        ("Client escalation requires attention", "The client has escalated a critical issue and needs an update before close of business."),
        ("Deadline today: approve release {release}", "The release is blocked until this approval is completed today. Please review as soon as possible."),
        ("Data loss reported in customer workspace", "Important customer records appear to be missing. This is blocking business operations; investigate immediately."),
        ("Invoice overdue - service at risk", "The overdue invoice may cause service suspension. Please contact the account owner today."),
        ("Action required: failed security checks", "The latest security checks failed and the deployment must be stopped until fixed."),
    ],
    "Medium": [
        ("Please review the project report", "Could you review the latest project report and share your comments by Thursday?"),
        ("Approval needed for travel request", "Please check the attached travel request and approve it when you have time this week."),
        ("Meeting request: sprint planning", "Can we schedule a meeting to discuss the next sprint plan and assign owners?"),
        ("Updated budget for your feedback", "I have shared the updated budget. Please review the changes and send feedback."),
        ("Follow-up on onboarding documents", "Please share the remaining onboarding documents so we can complete the process."),
        ("Customer feedback summary", "Here is the weekly customer feedback summary for your review."),
        ("Please confirm next week's availability", "Let me know which slots work for you so I can arrange the discussion."),
        ("Request for revised project timeline", "Could you share the revised timeline and expected milestones by the end of the week?"),
    ],
    "Low": [
        ("Weekly team newsletter", "Sharing this week's newsletter and a few optional reading links for everyone."),
        ("Photos from the team lunch", "I uploaded the photos from lunch yesterday. Thanks to everyone who joined."),
        ("Optional webinar recording", "The recording is available for anyone who wants to watch it later. No action is needed."),
        ("Thank you for your help", "Thanks for sharing the information. This is just an acknowledgement; nothing else is required."),
        ("Office decoration ideas", "Here are a few ideas for the office decoration next month. Feel free to take a look."),
        ("FYI: new blog post", "A new blog post has been published on the company website for anyone interested."),
        ("Birthday celebration pictures", "The pictures from the birthday celebration are attached. Have a great day."),
        ("Optional learning resources", "A few optional learning resources are available in the shared folder whenever you have time."),
    ],
}

CUSTOMER_CENTERS = [
    # name, age, annual income, spend score, visits/month, avg order value, months since last purchase, tenure
    ("premium_active", 38, 125000, 88, 9.0, 220, 4, 34),
    ("frequent_budget", 30, 52000, 38, 11.0, 48, 8, 24),
    ("premium_at_risk", 45, 118000, 82, 1.8, 235, 92, 40),
    ("low_engagement", 27, 36000, 18, 1.0, 32, 125, 12),
    ("occasional_mid", 35, 76000, 55, 3.2, 105, 28, 20),
]

BENCHMARK = [
    {"id": "math_01", "prompt": "What is 19 + 23? Return only the number.", "expected": "42"},
    {"id": "math_02", "prompt": "What is 144 divided by 12? Return only the number.", "expected": "12"},
    {"id": "math_03", "prompt": "A product costs 800 and has a 10 percent discount. What is the final price? Return only the number.", "expected": "720"},
    {"id": "math_04", "prompt": "What is the average of 12, 18, and 24? Return only the number.", "expected": "18"},
    {"id": "math_05", "prompt": "A team completes 15 tasks on Monday and 17 on Tuesday. How many tasks total? Return only the number.", "expected": "32"},
    {"id": "math_06", "prompt": "What is 7 multiplied by 8? Return only the number.", "expected": "56"},
    {"id": "math_07", "prompt": "A bill of 1,250 is split equally among 5 people. How much does each pay? Return only the number.", "expected": "250"},
    {"id": "math_08", "prompt": "What is 15 percent of 200? Return only the number.", "expected": "30"},
    {"id": "math_09", "prompt": "A car travels 180 km in 3 hours. What is the average speed in km/h? Return only the number.", "expected": "60"},
    {"id": "math_10", "prompt": "What is 125 minus 47? Return only the number.", "expected": "78"},
]


def main() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261117)

    email_path = DATA / "email_priority.csv"
    rows = []
    for label, templates in EMAIL_TEMPLATES.items():
        for index in range(180):
            subject, body = templates[index % len(templates)]
            order = f"ORD-{rng.randint(10000, 99999)}"
            ticket = f"INC-{rng.randint(1000, 9999)}"
            release = f"R{rng.randint(1, 9)}.{rng.randint(0, 9)}"
            subject = subject.format(order=order, ticket=ticket, release=release)
            body = body + f" Reference: {rng.choice(['North', 'West', 'Central', 'Enterprise'])} team, case {rng.randint(100, 9999)}."
            rows.append({"subject": subject, "body": body, "priority": label})
    rng.shuffle(rows)
    with email_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["subject", "body", "priority"])
        writer.writeheader()
        writer.writerows(rows)

    customer_path = DATA / "customer_data.csv"
    customer_rows = []
    customer_id = 10001
    for group_name, age, income, spend, visits, aov, recency, tenure in CUSTOMER_CENTERS:
        for _ in range(100):
            customer_rows.append({
                "customer_id": customer_id,
                "age": round(max(18, rng.gauss(age, 5))),
                "annual_income": round(max(18000, rng.gauss(income, income * 0.10)), 2),
                "spending_score": round(min(100, max(1, rng.gauss(spend, 7))), 1),
                "visits_per_month": round(max(0.1, rng.gauss(visits, 1.0)), 1),
                "avg_order_value": round(max(8, rng.gauss(aov, max(5, aov * 0.12))), 2),
                "months_since_last_purchase": round(max(0, rng.gauss(recency, 8 if recency > 20 else 2)), 1),
                "customer_tenure_months": round(max(1, rng.gauss(tenure, 5)), 1),
            })
            customer_id += 1
    rng.shuffle(customer_rows)
    with customer_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(customer_rows[0]))
        writer.writeheader()
        writer.writerows(customer_rows)

    import json
    (DATA / "llm_benchmark.json").write_text(json.dumps(BENCHMARK, indent=2), encoding="utf-8")
    print(f"Generated {len(rows)} email rows and {len(customer_rows)} customer rows in {DATA}")


if __name__ == "__main__":
    main()
