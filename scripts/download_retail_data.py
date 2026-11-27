"""
Reproducible downloader for the Official UCI Online Retail II Multi-Sheet Excel Dataset
Source: UCI Machine Learning Repository (ID 502) — 1,067,371 real UK e-commerce transactions
across 2 native Excel sheets: 'Year 2009-2010' (525,461 rows) and 'Year 2010-2011' (541,910 rows).
"""

from pathlib import Path
import zipfile
import io
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUT_XLSX = RAW_DIR / "online_retail_II.xlsx"

URLS = [
    "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip",
    "https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx",
]


def download_dataset() -> Path:
    if OUT_XLSX.exists() and OUT_XLSX.stat().st_size > 20_000_000:
        print(f"Already present: {OUT_XLSX} ({OUT_XLSX.stat().st_size / 1024 / 1024:.2f} MB)")
        return OUT_XLSX

    for url in URLS:
        print(f"Trying {url} ...")
        try:
            r = requests.get(url, timeout=120, stream=True)
            r.raise_for_status()
            data = r.content
            if url.endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(data)) as zf:
                    xlsx_names = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
                    if not xlsx_names:
                        raise RuntimeError(f"No .xlsx found inside zip: {zf.namelist()}")
                    OUT_XLSX.write_bytes(zf.read(xlsx_names[0]))
            else:
                OUT_XLSX.write_bytes(data)
            print(f"Downloaded {OUT_XLSX} ({OUT_XLSX.stat().st_size / 1024 / 1024:.2f} MB)")
            return OUT_XLSX
        except Exception as e:
            print(f"  Failed ({url}): {e}")

    raise RuntimeError("Could not download UCI Online Retail II dataset from any mirror.")


if __name__ == "__main__":
    download_dataset()
