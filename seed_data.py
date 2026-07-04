import os
import requests
import json
import time

API_BASE = "http://localhost:8000"

def create_mock_files():
    os.makedirs("test_data", exist_ok=True)
    
    # 1. Standard B2B Invoice (Expense)
    with open("test_data/invoice_b2b_expense.txt", "w") as f:
        f.write("""
        TAX INVOICE - Tech Supplies Ltd
        GSTIN: 27ABCDE1234F1Z5 | Date: 2023-10-12 | No: TS-992
        Subtotal: 3000.00 | GST 18%: 540.00 | Total: 3540.00
        """)

    # 2. B2C Sales (Retail)
    with open("test_data/invoice_b2c_sale.txt", "w") as f:
        f.write("""
        RETAIL INVOICE - Our SME Shop
        GSTIN: 27AAAAA0000A1Z5 | Date: 2023-10-15 | No: RET-101
        CRAFT ITEM: 500.00 | GST 5%: 25.0 | Total: 525.0
        """)

    # 3. Duplicate Test
    with open("test_data/invoice_duplicate.txt", "w") as f:
        f.write("""
        TAX INVOICE - Tech Supplies Ltd
        GSTIN: 27ABCDE1234F1Z5 | Date: 2023-10-12 | No: TS-992
        Total: 3540.00
        """)

    # 4. Spike Test
    with open("test_data/invoice_spike.txt", "w") as f:
        f.write("""
        TAX INVOICE - Large Sale
        GSTIN: 27AAAAA0000A1Z5 | Date: 2023-10-20 | No: BIG-001
        Total: 600000.00 | GST: 108000.0 | Total: 708000.0
        """)

    # 5. Missing GSTIN
    with open("test_data/invoice_no_gstin.txt", "w") as f:
        f.write("""
        CASH MEMO - Local Stationery
        Date: 2023-10-05 | No: 55 | Amount: 200.00
        """)

    # 6. GST Mismatch (Rate is wrong)
    with open("test_data/invoice_gst_mismatch.txt", "w") as f:
        f.write("""
        INVOICE - Bad Math Vendor
        GSTIN: 27XYZ123451Z1 | Date: 2023-10-10
        Base: 1000.0 | GST: 500.0 | Total: 1500.0
        """)

    # 7-10. Batch B2C Sales
    for i in range(7, 11):
        with open(f"test_data/invoice_sale_{i}.txt", "w") as f:
            f.write(f"""
            SALE INVOICE - SME
            GSTIN: 27AAAAA0000A1Z5 | Date: 2023-10-{i+10} | No: S-{i}
            Amount: {100 * i}.0 | GST: {10 * i}.0
            """)

    # Bank Statement CSV
    with open("test_data/bank_statement.csv", "w") as f:
        f.write("""Date,Description,Withdrawal,Deposit,Balance
2023-10-01,Opening Balance,,,10000.00
2023-10-05,NEFT-TECH-SUPPLIES,3540.00,,6460.00
2023-10-15,UPI-PAYMENT-CRAFT,,525.00,6985.00
2023-10-25,CMS-SALES-COLLECTION,,15000.00,21985.00
""")

def upload_all():
    print("Uploading seed data (ensure backend is on port 8000)...")
    success = 0
    files = [f for f in os.listdir("test_data") if f.endswith(('.txt', '.csv'))]
    for filename in sorted(files):
        filepath = os.path.join("test_data", filename)
        with open(filepath, 'rb') as f:
            try:
                res = requests.post(f"{API_BASE}/upload/", files={'file': f})
                print(f"[{res.status_code}] {filename}")
                if res.status_code == 200: success += 1
            except Exception as e:
                print(f"Error {filename}: {e}")
    print(f"\nSeeding complete. {success}/{len(files)} files uploaded.")
    # Note: uvicorn must be running for upload_all() to work
    print("Mocks created in test_data/")

if __name__ == "__main__":
    create_mock_files()
    upload_all()

