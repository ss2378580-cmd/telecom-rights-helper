"""Collect the dataset, chunk it, embed it and store it in ChromaDB. Run: python ingest.py"""
import datetime
import json
import pathlib
import re

import pypdf
import requests
from bs4 import BeautifulSoup

import rag

DATA = pathlib.Path(__file__).parent / "data"
BASE = "https://www.trai.gov.in"
CATEGORIES = [
    "bill", "broadband", "clip", "complaint", "miscellaneous", "mobile-number-portability",
    "plans-tariff", "postpaid", "prepaid", "recharge-coupons-top-ups",
    "redressal-consumer-grievances", "roaming", "sms", "trai-apps",
    "unsolicited-commercial-communicationsucc", "vas", "wireless-internet",
]
HANDBOOK = "trai_consumer_handbook_2018.pdf"
# Porting rules changed after 2018 (e.g. the charge), so the current FAQ replaces these pages.
SUPERSEDED_PAGES = {23, 24, 25, 47}
HANDBOOK_URL = BASE + "/sites/default/files/2024-09/TRAI_Handbook_2018_Eng.pdf"


def clean(text):
    return re.sub(r"\s+", " ", text).strip()


def fetch_faqs():
    """Download TRAI FAQ pages once; later runs reuse data/trai_faqs.json."""
    cache = DATA / "trai_faqs.json"
    if cache.exists():
        return json.loads(cache.read_text(encoding="utf-8"))
    rows, seen = [], set()
    for category in CATEGORIES:
        url = f"{BASE}/faqcategory/{category}"
        response = requests.get(url, timeout=60)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        before = len(rows)
        for dt in soup.find_all("dt"):
            dd = dt.find_next_sibling("dd")
            if not dd:
                continue
            question = re.sub(r"^Q\s*\.?\s*\d+\s*[.):]?\s*", "", clean(dt.get_text(" ")))
            answer = clean(dd.get_text(" "))
            key = (question.lower(), answer.lower())
            if question and answer and key not in seen:  # drop exact duplicates across pages
                seen.add(key)
                rows.append({"category": category, "question": question, "answer": answer,
                             "url": url, "fetched": datetime.date.today().isoformat()})
        print(f"{category}: {len(rows) - before} Q&A")
    cache.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")
    return rows


def split(text, size=rag.CHUNK_SIZE, overlap=rag.CHUNK_OVERLAP):
    """Split on word boundaries into pieces of about `size` characters."""
    words, pieces, current = text.split(), [], []
    length = 0
    for word in words:
        if length + len(word) + 1 > size and current:
            pieces.append(" ".join(current))
            tail, tail_length = [], 0
            for w in reversed(current):
                if tail_length + len(w) + 1 > overlap:
                    break
                tail.insert(0, w)
                tail_length += len(w) + 1
            current, length = tail, tail_length
        current.append(word)
        length += len(word) + 1
    if current:
        pieces.append(" ".join(current))
    return pieces


def build_chunks():
    chunks = []
    for row in fetch_faqs():
        # The question is repeated on every piece so long answers keep their topic.
        for piece in split(row["answer"]):
            chunks.append({"text": f"Q: {row['question']}\nA: {piece}",
                           "source": f"TRAI FAQ: {row['category']}", "url": row["url"],
                           "category": row["category"], "dated": f"fetched {row['fetched']}"})
    reader = pypdf.PdfReader(DATA / HANDBOOK)
    for number, page in enumerate(reader.pages, start=1):
        if number in SUPERSEDED_PAGES:
            continue
        text = clean(page.extract_text() or "")
        if number == 46:  # the porting section starts part-way down this page
            text = text.split("Mobile Number Portability")[0]
        if len(text) < 200 or text.count("....") > 5:  # covers and contents pages
            continue
        for piece in split(text):
            chunks.append({"text": piece, "source": f"TRAI Consumer Handbook, PDF page {number}",
                           "url": f"{HANDBOOK_URL}#page={number}", "category": "handbook",
                           "dated": "published 2018"})
    return chunks


if __name__ == "__main__":
    chunks = build_chunks()
    rag.build_index(chunks)
    print(f"Indexed {len(chunks)} chunks")
