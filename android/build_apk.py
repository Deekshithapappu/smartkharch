"""
SmartKharch Android Build & Test Helper Script.
Allows testing Bank SMS parsing live or building the Android APK.
"""

import sys
import os

# Add parent directory to path to import sms_parser
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from backend import sms_parser

def test_sample_bank_sms():
    print("=" * 60)
    print("TESTING AUTOMATIC BANK SMS PARSER WITH REAL INDIAN BANKS")
    print("=" * 60)

    samples = [
        ("SBI", "Dear SBI User, your A/c X1234 debited by Rs.450.00 on 09Aug26 transfer to Swiggy Ref 623491."),
        ("HDFC", "Alert: You've spent Rs. 250.00 via HDFC Bank Card/UPI at UBER INDIA on 09-AUG-26."),
        ("ICICI", "ICICI Bank Acct XX5678 debited for Rs 1999.00 on 08-Aug-26; AMAZON PAY info."),
        ("Axis", "INR 350.00 debited from A/c no. XX9012 for VPA zomato@icici on 09-08-26."),
        ("GPay", "Paid Rs. 120.00 to Chai Point via UPI transaction id 891238912."),
        ("OTP (SECURITY TEST)", "Your SBI OTP for transaction of Rs 5000 is 891234. Do not share code with anyone.")
    ]

    for bank, sms in samples:
        print(f"\n[SMS] Bank: {bank}")
        print(f"      Raw SMS: {sms}")
        parsed = sms_parser.parse_bank_sms(sms)
        if parsed:
            print(f"      [SUCCESS] Amount: Rs. {parsed['amount']} | Merchant: {parsed['payee']} | Category: {parsed['category']}")
        else:
            print("      [DISCARDED] (OTP / Security / Non-debit message)")

    print("\n" + "=" * 60)

if __name__ == "__main__":
    test_sample_bank_sms()
