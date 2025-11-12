BASE_URL = "https://www.cian.ru/cat.php?bbox=55.776422829726%2C37.56500415457989%2C55.79388268060751%2C37.64740161551738&center=55.78515373740419%2C37.606202885048646&deal_type=sale&engine_version=2&offer_type=flat&region=1&zoom=15"

from scraper import scrape_offers_with_details, write_offer_csv
from cleaner import clean_file
from analyzer import analyze
from features import engineer_features

def main():
    print("Start")
    offers = scrape_offers_with_details(3, base_url=BASE_URL)
    write_offer_csv("cian_raw.csv", offers)
    print(f"Saved {len(offers)} rows to cian_raw.csv")
    clean_file()
    print("Saved cleaned data to cian_clean.csv")
    analyze()
    engineer_features()


