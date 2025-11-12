import csv
import random
import time
from dataclasses import dataclass, asdict
from typing import Iterable, List, Optional, Tuple
import re

import requests
from bs4 import BeautifulSoup


USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 13_6_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15",
]


@dataclass
class Listing:
    title: str
    price: str
    address: str
    details: str
    url: str


def parse_cookies_header(cookies_header: Optional[str]) -> dict:
    if not cookies_header:
        return {}
    cookie_pairs = [c.strip() for c in cookies_header.split(";") if c.strip()]
    cookies = {}
    for pair in cookie_pairs:
        if "=" in pair:
            k, v = pair.split("=", 1)
            cookies[k.strip()] = v.strip()
    return cookies


def get_soup_from_url(
    url: str,
    session: Optional[requests.Session] = None,
    cookies_header: Optional[str] = None,
) -> BeautifulSoup:
    sess = session or requests.Session()
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "ru,en;q=0.9",
        "Connection": "keep-alive",
        "Cache-Control": "no-cache",
        "Pragma": "no-cache",
        "Referer": "https://www.cian.ru/",
    }
    cookies = parse_cookies_header(cookies_header)
    response = sess.get(url, headers=headers, cookies=cookies or None, timeout=30)
    response.raise_for_status()
    return BeautifulSoup(response.text, "lxml")


def extract_text(el) -> str:
    return " ".join(el.get_text(" ", strip=True).split()) if el else ""


def parse_cards(soup: BeautifulSoup) -> List[Listing]:
    listings: List[Listing] = []
    card_candidates = soup.select('[data-name="CardComponent"], [data-name="OfferCard"], article')
    if not card_candidates:
        return listings
    for card in card_candidates:
        title_el = (
            card.select_one('[data-mark="OfferTitle"], [data-name="OfferTitle"]')
            or card.select_one("a[title]")
        )
        title = extract_text(title_el)
        price_el = card.select_one('[data-mark="MainPrice"], [data-testid="price"]')
        price = extract_text(price_el)
        address_el = card.select_one('[data-mark="Address"], [data-testid="address"]')
        address = extract_text(address_el)
        details_el = card.select_one('[data-mark="OfferSubtitle"], [data-testid="object-subtitle"]')
        details = extract_text(details_el)
        url = ""
        link_el = card.select_one('a[href*="cian.ru/"]') or card.select_one("a[href]")
        if link_el and link_el.has_attr("href"):
            href = link_el["href"]
            if href.startswith("//"):
                url = f"https:{href}"
            elif href.startswith("/"):
                url = f"https://www.cian.ru{href}"
            else:
                url = href
        if any([title, price, url]):
            listings.append(Listing(title=title, price=price, address=address, details=details, url=url))
    seen_urls = set()
    result: List[Listing] = []
    for lst in listings:
        key = lst.url or (lst.title, lst.price)
        if key in seen_urls:
            continue
        seen_urls.add(key)
        result.append(lst)
    return result


def looks_like_antibot_page(soup: BeautifulSoup) -> bool:
    text = soup.get_text(" ", strip=True)
    return "Подтвердите, что запросы отправляли вы" in text or "похожи на автоматические" in text


def scrape(n_pages: int = 3, base_url: Optional[str] = None, cookies_header: Optional[str] = None) -> List[Listing]:
    default_base = "https://www.cian.ru/cat.php?deal_type=sale&engine_version=2&offer_type=flat&region=1"
    base = (base_url or default_base).rstrip("&")
    listings: List[Listing] = []
    with requests.Session() as sess:
        for page in range(1, n_pages + 1):
            url = f"{base}&page={page}" if "?" in base else f"{base}?page={page}"
            soup = get_soup_from_url(url, session=sess, cookies_header=cookies_header)
            page_listings = parse_cards(soup)
            listings.extend(page_listings)
            time.sleep(random.uniform(1.0, 2.0))
    return listings


@dataclass
class Offer:
    offer_id: str
    title: str
    address: str
    district: str
    price: str
    total_area: str
    rooms: str
    floor: str
    floors_total: str
    house_type: str
    year_built: str
    description: str
    link: str


def extract_meta_content(soup: BeautifulSoup, name: Optional[str] = None, prop: Optional[str] = None) -> Optional[str]:
    if name:
        tag = soup.find("meta", attrs={"name": name})
        if tag and tag.get("content"):
            return tag["content"]
    if prop:
        tag = soup.find("meta", attrs={"property": prop})
        if tag and tag.get("content"):
            return tag["content"]
    return None


def parse_price_from_text(text: str) -> Optional[str]:
    numbers = re.findall(r"\d[\d\s\u00A0]*", text)
    if not numbers:
        return None
    def to_int(s: str) -> int:
        return int(re.sub(r"\D", "", s) or "0")
    best = max(numbers, key=to_int)
    return re.sub(r"\s+", " ", best).strip()


def parse_area_from_text(text: str) -> Optional[str]:
    m = re.search(r"(\d+[.,]?\d*)\s*(?:м²|м\.кв\.|мкв|кв\.м)", text, flags=re.IGNORECASE)
    return m.group(1).replace(",", ".") if m else None


def parse_rooms_from_text(text: str) -> Optional[str]:
    m = re.search(r"(\d+)\s*[- ]?\s*ком", text, flags=re.IGNORECASE)
    if m:
        return m.group(1)
    if "студ" in text.lower():
        return "студия"
    return None


def parse_floors_from_text(text: str) -> Tuple[Optional[str], Optional[str]]:
    m = re.search(r"этаж\s*(\d+)\s*/\s*(\d+)", text, flags=re.IGNORECASE)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r"(\d+)\s*/\s*(\d+)\s*этаж", text, flags=re.IGNORECASE)
    if m:
        return m.group(1), m.group(2)
    return None, None


def parse_offer_page(soup: BeautifulSoup, url: str) -> 'Offer':
    offer_id = extract_meta_content(soup, name="ca-offer-id") or ""
    if not offer_id:
        m = re.search(r"/(\d+)/?", url)
        offer_id = m.group(1) if m else ""
    og_title = extract_meta_content(soup, prop="og:title") or ""
    og_desc = extract_meta_content(soup, prop="og:description") or ""
    title = og_title or extract_text(soup.select_one('[data-name="OfferTitle"], h1'))
    address = extract_text(soup.select_one('[data-name="Address"], [data-testid="address"]')) or og_desc
    district = ""
    desc_lower = og_desc.lower()
    dm = re.search(r"р-н\s+([^.,;]+)", og_desc, flags=re.IGNORECASE)
    if dm:
        district = dm.group(1).strip()
    else:
        dm2 = re.search(r"\b([СВЮЦ]{1,2}З?АО)\b", og_desc)
        if dm2:
            district = dm2.group(1)
    price_el = soup.select_one('[data-mark="MainPrice"], [data-testid="price"]')
    price_text = extract_text(price_el) if price_el else None
    if not price_text:
        price_text = parse_price_from_text(og_title) or parse_price_from_text(og_desc) or ""
    price = price_text or ""
    total_area = parse_area_from_text(og_title) or parse_area_from_text(og_desc) or ""
    rooms = parse_rooms_from_text(og_title) or parse_rooms_from_text(title) or ""
    floor, floors_total = parse_floors_from_text(og_title)
    floor = floor or ""
    floors_total = floors_total or ""
    description_el = (
        soup.select_one('div[data-name="Description"]#description')
        or soup.select_one('#description[data-name="Description"]')
        or soup.select_one('[data-name="OfferDescription"], [data-testid="description"]')
    )
    description = extract_text(description_el)
    house_type = ""
    year_built = ""
    text_blob = soup.get_text(" ", strip=True)
    mt = re.search(r"(панел|монолит|кирпич|блок|деревян|сталинк)[\w-]*", text_blob, flags=re.IGNORECASE)
    if mt:
        house_type = mt.group(0)
    my = re.search(r"Год постройки[:\s]*([12][0-9]{3})", text_blob, flags=re.IGNORECASE)
    if my:
        year_built = my.group(1)
    return Offer(
        offer_id=offer_id,
        title=title,
        address=address,
        district=district,
        price=price,
        total_area=total_area,
        rooms=rooms,
        floor=floor,
        floors_total=floors_total,
        house_type=house_type,
        year_built=year_built,
        description=description,
        link=url,
    )


def write_offer_csv(path: str, rows: Iterable[Offer]) -> None:
    fieldnames = [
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
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))


def scrape_offers_with_details(n_pages: int = 3, base_url: Optional[str] = None, cookies_header: Optional[str] = None) -> List[Offer]:
    listings = scrape(n_pages=n_pages, base_url=base_url, cookies_header=cookies_header)
    offers: List[Offer] = []
    with requests.Session() as sess:
        for idx, lst in enumerate(listings, start=1):
            if not lst.url:
                continue
            try:
                print(f"Reading offer #{idx}: {lst.url}")
                soup = get_soup_from_url(lst.url, session=sess, cookies_header=cookies_header)
                if looks_like_antibot_page(soup):
                    print(f"Skipped offer #{idx}: anti-bot page detected")
                    continue
                offer = parse_offer_page(soup, lst.url)
                offers.append(offer)
                recap = f"{offer.offer_id} | {offer.title} | {offer.price} | {offer.address}"
                print(f"Saved offer #{idx}: {recap}")
                time.sleep(random.uniform(0.8, 1.6))
            except Exception:
                print(f"Failed offer #{idx}: {lst.url}")
                continue
    return offers


