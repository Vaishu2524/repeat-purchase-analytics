"""Download the two public datasets into data/ (about 48 MB, not stored in git)."""
import pathlib
import urllib.request

DATA = pathlib.Path(__file__).parent / "data"
SOURCES = {
    "online_retail.csv": "https://raw.githubusercontent.com/databricks/Spark-The-Definitive-Guide/"
                         "master/data/retail-data/all/online-retail-dataset.csv",
    "cookie_cats.csv": "https://raw.githubusercontent.com/robguilarr/ab_testing_cookie_cats/"
                       "main/datasets/cookie_cats.csv",
}


def main():
    DATA.mkdir(exist_ok=True)
    for name, url in SOURCES.items():
        path = DATA / name
        if path.exists():
            print(f"{name}: already here")
            continue
        print(f"{name}: downloading ...")
        urllib.request.urlretrieve(url, path)
        print(f"{name}: {path.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
