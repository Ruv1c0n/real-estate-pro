import httpx
from app.mock_data import generate_mock_listings

items = generate_mock_listings(550, 42)
created = dup = failed = 0
with httpx.Client(base_url="http://core-api:8000", timeout=15) as c:
    for it in items:
        body = {k: (str(v) if k in ("price", "area_m2") else v)
                for k, v in it.items()}
        r = c.post("/api/v1/listings", json=body)
        if r.status_code == 201:
            created += 1
        elif r.status_code == 200:
            dup += 1
        else:
            failed += 1
            if failed <= 3:
                print(r.status_code, r.text)
print(f"created={created} duplicates={dup} failed={failed}")
