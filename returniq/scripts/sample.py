"""Generate fictional data in the nine source formats, exercising the real importer."""
import csv
from datetime import date, timedelta
from pathlib import Path
from .import_olist import FILES


def generate(folder: Path):
    categories = ['electronics', 'books', 'toys', 'fashion', 'furniture_decor', 'sports']
    cities = [('Campinas', 'SP'), ('Niteroi', 'RJ'), ('Recife', 'PE'), ('Curitiba', 'PR')]
    records = {name: [] for name in FILES}
    for i, category in enumerate(categories):
        records['category_translation'].append((f'cat{i}', category))
        records['products'].append((f'p{i}', f'cat{i}', 12, 80, 2, 300+i*1200, 20, 8, 10))
    for i, (city, state) in enumerate(cities):
        records['sellers'].append((f's{i}', 10000+i*800, city, state))
        records['geolocation'].append((10000+i*800, -22-i, -45+i, city, state))
    for i in range(1200):
        order = f'sample-{i:04d}'
        buyer = f'c{i}'
        city, state = cities[(i//7) % 4]
        purchase = date(2025, 1, 1) + timedelta(days=i % 365)
        day = lambda n: purchase + timedelta(days=n)
        records['customers'].append((buyer, buyer, 10000+i*2, city, state))
        records['orders'].append((order, buyer, 'delivered', purchase, day(1), day(2), day(4+i%5), day(7)))
        total = 0
        for item in range(1, 3 if i%5 == 0 else 2):
            price = 35+(i*17+item*3) % 310
            records['order_items'].append((order, item, f'p{(i+item)%6}', f's{i%4}', day(3), price, 10))
            total += price+10
        records['payments'].append((order, 1, 'credit_card', 1, total))
        records['reviews'].append((f'r{i}', order, 1+i%5, '', '', day(9), day(10)))
    for name, rows in records.items():
        with (folder / FILES[name]).open('w', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow([f'field_{i}' for i in range(len(rows[0]))])
            writer.writerows(rows)
