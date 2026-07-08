import urllib.request, json, ssl

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

body = json.dumps({
    "key": "6A34C-YS7HQ-G36G9-AXW56",
    "machine_id": "test123",
    "secret": "TCM_MANOR_2025_SECRET_XK9"
}).encode()

req = urllib.request.Request(
    "https://torrescustommanor.com/manor/api/activate.php",
    data=body, method="POST",
    headers={"Content-Type": "application/json", "User-Agent": "ManorArcade/1.0", "Accept": "application/json"}
)

try:
    with urllib.request.urlopen(req, timeout=8, context=ctx) as r:
        print("OK:", r.read().decode())
except Exception as e:
    print("ERROR:", type(e).__name__, str(e))