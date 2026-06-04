from datetime import datetime, timedelta
from pathlib import Path
import random

from src.database import init_db, create_case, update_case_status, add_note, get_all_cases

SAMPLE_CASES = [
    ("Suspicious Wire Transfer - $45K", "Wire Fraud", "Critical", "Alice Chen", 45000.0, "CUST-001", "ACC-8821"),
    ("Account Takeover Attempt", "Account Takeover", "High", "Bob Martinez", 2300.0, "CUST-002", "ACC-4412"),
    ("Repeated Card-Not-Present Fraud", "Card Fraud", "High", "Alice Chen", 8750.0, "CUST-003", "ACC-6631"),
    ("Identity Theft - New Account Fraud", "Identity Theft", "Critical", "Dave Kim", 15000.0, "CUST-004", "ACC-9901"),
    ("Unusual Cash Deposits Pattern", "Money Laundering", "Medium", "Bob Martinez", 78000.0, "CUST-005", "ACC-3301"),
    ("Phishing Attack - Customer Reported", "Phishing", "Medium", "Alice Chen", 0.0, "CUST-006", "ACC-7721"),
    ("Insider Access to Restricted Records", "Insider Threat", "Critical", "Dave Kim", 0.0, "CUST-007", "EMP-112"),
    ("Check Kiting Scheme", "Check Fraud", "High", "Bob Martinez", 12500.0, "CUST-008", "ACC-5541"),
    ("Merchant Dispute - Possible Chargeback Fraud", "Payment Fraud", "Low", "Alice Chen", 450.0, "CUST-009", "ACC-2211"),
    ("Duplicate Transaction Report", "Payment Fraud", "Low", "", 120.0, "CUST-010", "ACC-8832"),
    ("Synthetic Identity Application", "Identity Theft", "High", "Dave Kim", 25000.0, "CUST-011", "ACC-6612"),
    ("Structuring - Multiple $9K Deposits", "Money Laundering", "Critical", "Bob Martinez", 63000.0, "CUST-012", "ACC-4421"),
]

STATUS_PROGRESSION = [
    ("CASE-00002", "Under Investigation"),
    ("CASE-00003", "Closed - Fraud"),
    ("CASE-00004", "Escalated"),
    ("CASE-00005", "Pending Review"),
    ("CASE-00006", "Closed - No Fraud"),
    ("CASE-00009", "Closed - No Fraud"),
]

SAMPLE_NOTES = [
    (1, "Alice Chen", "Initial review complete. Transaction log obtained from core banking system. Flagging for SAR review."),
    (1, "Alice Chen", "SAR filed with FinCEN. Awaiting feedback from BSA team."),
    (2, "Bob Martinez", "Customer confirmed they did not initiate the login. Password reset triggered. Monitoring account."),
    (3, "Alice Chen", "Chargeback filed with card network. Case closed as fraud confirmed."),
    (4, "Dave Kim", "SSN mismatch detected during onboarding review. Account frozen pending ID verification."),
    (5, "Bob Martinez", "Pattern consistent with smurfing. Escalating to AML team."),
    (7, "Dave Kim", "Access logs reviewed. Employee accessed 47 accounts outside their role. HR notified."),
    (8, "Bob Martinez", "Check images obtained. Same signature on multiple accounts. Escalating to law enforcement."),
]


def seed_sample_data(db_path: Path = Path("data/cases.db")) -> int:
    init_db(db_path)
    if get_all_cases(db_path=db_path):
        return 0

    for title, fraud_type, priority, analyst, amount, cust, acct in SAMPLE_CASES:
        create_case(title, fraud_type, priority, analyst, amount, cust, acct, db_path=db_path)

    for case_number, new_status in STATUS_PROGRESSION:
        from src.database import get_conn
        with get_conn(db_path) as conn:
            row = conn.execute("SELECT id FROM cases WHERE case_number=?", (case_number,)).fetchone()
            if row:
                update_case_status(row["id"], new_status, "System", db_path)

    for case_id, analyst, content in SAMPLE_NOTES:
        add_note(case_id, analyst, content, db_path)

    return len(SAMPLE_CASES)
