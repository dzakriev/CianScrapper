import csv
import re
from typing import Dict, Iterable, List, Optional, Tuple


RAW_PATH = "cian_raw.csv"
CLEAN_PATH = "cian_clean.csv"

FIELDNAMES = [
    "offer_id",
    "title",
    "address",
    "district",
    "price",
    "total_area",
    "rooms",
    "floor",
    "floors_total",
    "house_type",
    "year_built",
    "description",
    "link",
]


def normalize_space(text: str) -> str:
    if text is None:
        return ""
    text = text.replace("\u00A0", " ")
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def clean_text(text: str) -> str:
    return normalize_space(text)


def only_digits(text: str) -> str:
    return re.sub(r"\D+", "", text or "")


def parse_int(text: str) -> Optional[int]:
    s = only_digits(text)
    if not s:
        return None
    try:
        return int(s)
    except Exception:
        return None


def parse_float(text: str) -> Optional[float]:
    if text is None:
        return None
    t = text.replace("\u00A0", " ")
    t = t.replace(",", ".")
    t = re.sub(r"[^\d.\-]", "", t)
    if not t or t == "." or t == "-":
        return None
    try:
        return float(t)
    except Exception:
        return None


def drop_symbols_area(text: str) -> str:
    if text is None:
        return ""
    return normalize_space(re.sub(r"(м²|м\.кв\.|мкв|кв\.м)", "", text, flags=re.IGNORECASE))


def clean_row(row: Dict[str, str]) -> Dict[str, object]:
    offer_id = normalize_space(row.get("offer_id", ""))
    title = clean_text(row.get("title", ""))
    address = clean_text(row.get("address", ""))
    district = clean_text(row.get("district", ""))
    price_str = row.get("price", "")
    price = parse_int(price_str)
    total_area_raw = drop_symbols_area(row.get("total_area", ""))
    total_area = parse_float(total_area_raw)
    rooms = parse_int(row.get("rooms", "")) or 1
    floor = parse_int(row.get("floor", ""))
    floors_total = parse_int(row.get("floors_total", ""))
    house_type = clean_text(row.get("house_type", ""))
    year_built = parse_int(row.get("year_built", ""))
    description = clean_text(row.get("description", ""))
    link = normalize_space(row.get("link", ""))

    return {
        "offer_id": offer_id,
        "title": title,
        "address": address,
        "district": district,
        "price": price if price is not None else "",
        "total_area": total_area if total_area is not None else "",
        "rooms": rooms,
        "floor": floor if floor is not None else "",
        "floors_total": floors_total if floors_total is not None else "",
        "house_type": house_type,
        "year_built": year_built if year_built is not None else "",
        "description": description,
        "link": link,
    }


def remove_duplicates(rows: List[Dict[str, object]]) -> List[Dict[str, object]]:
    seen = set()
    result: List[Dict[str, object]] = []
    for r in rows:
        key = (r.get("offer_id") or "", r.get("link") or "")
        if key in seen:
            continue
        seen.add(key)
        result.append(r)
    return result


def read_raw(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


def write_clean(path: str, rows: Iterable[Dict[str, object]]) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def clean_file(raw_path: str = RAW_PATH, out_path: str = CLEAN_PATH) -> None:
    raw_rows = read_raw(raw_path)
    cleaned = [clean_row(r) for r in raw_rows]
    deduped = remove_duplicates(cleaned)
    write_clean(out_path, deduped)


if __name__ == "__main__":
    clean_file()

