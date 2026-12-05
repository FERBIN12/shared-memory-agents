import csv
import io


def products_to_csv(products) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["name", "price"])
    for p in products:
        w.writerow([p.name, p.price])
    return buf.getvalue()
