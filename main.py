import asyncio
from playwright.async_api import async_playwright
import tkinter as tk
from tkinter import ttk
from aldiapp import AldiApp


async def scrape_page(page, url):
    await page.goto(url, timeout=60000)
    await page.wait_for_selector("a.product-tile__link")

    product_cards = await page.query_selector_all("a.product-tile__link")
    items = []
    for card in product_cards:
        brand = await card.query_selector("div.product-tile__brandname")
        name = await card.query_selector("div.product-tile__name")
        price = await card.query_selector("span.base-price__regular")

        items.append({
            "brand": await brand.inner_text() if brand else "",
            "name": await name.inner_text() if name else "",
            "price": await price.inner_text() if price else ""
        })
    return items

async def scrape_aldi_pages(start=1, end=5):
    url_template = "https://www.aldi.ie/products?page={}"
    all_items = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        tasks = []
        for page_num in range(start, end + 1):
            page = await browser.new_page()
            url = url_template.format(page_num)
            tasks.append(scrape_page(page, url))

        results = await asyncio.gather(*tasks)
        for r in results:
            all_items.extend(r)

        await browser.close()
    return all_items

import os
import csv

def ensure_database_csv(filename="database.csv"):
    """
    Ensure a CSV file called `database.csv` exists in the current working directory.
    If not, create it and populate it with scraped data.
    Always return the list of dicts from the CSV.

    Args:
        filename (str): Name of the CSV file (default: 'database.csv')

    Returns:
        list of dict: List of dictionaries with keys 'brand', 'name', 'price'
    """
    if not os.path.exists(filename):
        # Scrape and create the CSV file
        data = asyncio.run(scrape_aldi_pages(1, 103))  # adjust page range as needed
        with open(filename, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["brand", "name", "price"])
            writer.writeheader()
            writer.writerows(data)
        print(f"{filename} created and populated with {len(data)} items.")
        return data
    else:
        # Read and return existing data
        with open(filename, mode="r", newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            data = [row for row in reader]
        print(f"{filename} already exists. Loaded {len(data)} items.")
        return data



products = [
    {'brand': 'FERREX', 'name': 'Ash and Dirt Vacuum Cleaner', 'price': '€39.99'},
    {'brand': 'PERFECT CHRISTMAS', 'name': 'Bristle Tree', 'price': '€4.99'},
    {'brand': 'WORKZONE', 'name': 'Cordless Drill', 'price': '€59.99'},
    {'brand': 'GARDENLINE', 'name': 'Lawn Mower', 'price': '€89.99'},
]


if __name__ == "__main__":
    #print(f"Scraped {len(items)} products")
    products = ensure_database_csv("database.csv")
    root = tk.Tk()
    app = AldiApp(root, products)
    root.mainloop()
    print("done")


