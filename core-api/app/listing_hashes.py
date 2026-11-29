import hashlib
from decimal import Decimal


def build_url_hash(source: str, external_id: str) -> str:
    identity = f"{source}|{external_id}"
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def build_content_hash(
    *,
    city: str,
    country: str,
    address: str | None,
    rooms: int,
    area_m2: Decimal | None,
    deal_type: str,
) -> str:
    area = "" if area_m2 is None else format(area_m2, ".2f")
    content = "|".join((city, country, address or "", str(rooms), area, deal_type))
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
