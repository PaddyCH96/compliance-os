"""Seed the Docker-based ComplianceOS instance with test data.

Usage:
    python3 scripts/seed_docker.py [--base-url=http://localhost:8000]

Idempotent — safe to re-run.
"""
import argparse
import json
import os
import sys
import urllib.request
import urllib.error
import urllib.parse

API_BASE = "http://localhost:8001"

TEST_USER = {
    "email": "admin@complianceos.local",
    "password": "admin123!",
    "full_name": "Admin User",
    "org_name": "ComplianceOS Demo Corp",
    "org_gstin": "27AAAAA0000A1Z5",
}

def api_post(path, data=None, token=None, files=False):
    url = f"{API_BASE}{path}"
    headers = {}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    if files:
        import http.client
        import mimetypes
        boundary = "----WebKitFormBoundary7MA4YWxkTrZu0gW"
        body = b""
        for name, (filename, content, mime) in data.items():
            body += f"--{boundary}\r\n".encode()
            body += f'Content-Disposition: form-data; name="{name}"; filename="{filename}"\r\n'.encode()
            body += f"Content-Type: {mime}\r\n\r\n".encode()
            body += content + b"\r\n"
        body += f"--{boundary}--\r\n".encode()
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    else:
        body = json.dumps(data).encode() if data else None
        if body:
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")

    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode()), resp.status
    except urllib.error.HTTPError as e:
        body = e.read().decode()
        try:
            return json.loads(body), e.code
        except json.JSONDecodeError:
            return {"detail": body}, e.code

def register_user():
    print(f"  Registering user {TEST_USER['email']}...")
    data, status = api_post("/auth/register", TEST_USER)
    if status == 200:
        print(f"  ✓ Registered (token received)")
        return data["access_token"]
    elif status == 400 and "already registered" in str(data):
        print(f"  ✓ Already registered — logging in instead")
        data, status = api_post("/auth/login", {"email": TEST_USER["email"], "password": TEST_USER["password"]})
        if status == 200:
            return data["access_token"]
        else:
            print(f"  ✗ Login failed: {data}")
            sys.exit(1)
    else:
        print(f"  ✗ Registration failed: {data}")
        sys.exit(1)

def upload_files(token):
    test_data_dir = os.path.join(os.path.dirname(__file__), "..", "test_data")
    if not os.path.isdir(test_data_dir):
        print("  ! test_data/ directory not found — run seed_data.py create_mock_files first")
        return

    files = sorted([f for f in os.listdir(test_data_dir) if f.endswith((".txt", ".csv"))])
    print(f"  Uploading {len(files)} files...")

    success = 0
    for filename in files:
        filepath = os.path.join(test_data_dir, filename)
        with open(filepath, "rb") as f:
            content = f.read()

        mime = "text/plain"
        if filename.endswith(".csv"):
            mime = "text/csv"
        elif filename.endswith(".pdf"):
            mime = "application/pdf"

        payload = {"file": (filename, content, mime)}
        result, status = api_post("/upload/", payload, token=token, files=True)
        symbol = "✓" if status == 200 else "✗"
        detail = result.get("detail", result.get("filename", ""))
        print(f"  {symbol} [{status}] {filename} — {detail}")
        if status == 200:
            success += 1

    print(f"\n  Uploaded {success}/{len(files)} files successfully.")

def verify():
    print("\n  Verifying seeded data...")
    try:
        req = urllib.request.Request(f"{API_BASE}/health/live")
        with urllib.request.urlopen(req) as resp:
            print(f"  ✓ Health check: {resp.status}")
    except Exception as e:
        print(f"  ✗ Health check failed: {e}")

def main():
    global API_BASE
    parser = argparse.ArgumentParser(description="Seed ComplianceOS Docker instance")
    parser.add_argument("--base-url", default=API_BASE, help="Backend URL")
    args = parser.parse_args()
    API_BASE = args.base_url.rstrip("/")

    print(f"\n=== Seeding ComplianceOS @ {API_BASE} ===\n")

    verify()
    token = register_user()
    upload_files(token)
    print("\n=== Seeding complete ===")
    print(f"  Login email: {TEST_USER['email']}")
    print(f"  Password:    {TEST_USER['password']}")

if __name__ == "__main__":
    main()
