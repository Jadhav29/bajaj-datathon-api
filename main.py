from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from typing import List, Optional
import requests
from io import BytesIO
from PIL import Image
import pytesseract
import re

app = FastAPI(title="Bajaj Health Datathon API")

class DocumentRequest(BaseModel):
    document: HttpUrl

class BillItem(BaseModel):
    item_name: str
    item_amount: float
    item_rate: float
    item_quantity: float

class PageLineItems(BaseModel):
    page_no: str
    page_type: str  # "Bill Detail" | "Final Bill" | "Pharmacy"
    bill_items: List[BillItem]

class TokenUsage(BaseModel):
    total_tokens: int
    input_tokens: int
    output_tokens: int

class DataPayload(BaseModel):
    pagewise_line_items: List[PageLineItems]
    total_item_count: int

class ExtractBillResponse(BaseModel):
    is_success: bool
    token_usage: TokenUsage
    data: DataPayload

def download_image(url: str) -> Image.Image:
    resp = requests.get(url, timeout=20)
    if resp.status_code != 200:
        raise HTTPException(status_code=400, detail="Could not download document from URL")
    img = Image.open(BytesIO(resp.content))
    return img.convert("RGB")

def run_ocr(img: Image.Image) -> str:
    text = pytesseract.image_to_string(img)
    return text

def infer_page_type(text: str) -> str:
    lowered = text.lower()
    if "pharmacy" in lowered or "drug" in lowered or "medicine" in lowered:
        return "Pharmacy"
    if "final bill" in lowered or "grand total" in lowered or "bill summary" in lowered:
        return "Final Bill"
    return "Bill Detail"

def parse_items(text: str) -> List[BillItem]:
    """
    Very simple heuristic parser:
    - takes lines that contain at least 2 numbers
    - assumes pattern: <name> ... <qty> <rate> <amount>  (at end of line)
    This may not be perfect but respects the expected schema.
    """
    items: List[BillItem] = []
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if len(line) < 5:
            continue
        # ignore total lines
        if re.search(r"total", line, re.IGNORECASE):
            continue

        # Find numbers at the end of the line
        m = re.search(r"(.*?)[\s:]+([\d.,]+)\s+([\d.,]+)\s+([\d.,]+)$", line)
        if not m:
            continue

        name, qty_s, rate_s, amount_s = m.groups()
        name = name.strip(":- \t")
        if not name:
            continue

        def to_float(s: str) -> float:
            s = s.replace(",", "")
            try:
                return float(s)
            except ValueError:
                return 0.0

        qty = to_float(qty_s)
        rate = to_float(rate_s)
        amount = to_float(amount_s)

        # basic sanity check
        if amount == 0 and rate == 0 and qty == 0:
            continue

        items.append(BillItem(
            item_name=name,
            item_amount=amount,
            item_rate=rate,
            item_quantity=qty
        ))

    return items

@app.post("/extract-bill-data", response_model=ExtractBillResponse)
def extract_bill_data(payload: DocumentRequest):
    """
    Main datathon endpoint.
    """
    try:
        img = download_image(str(payload.document))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error downloading/reading document: {e}")

    text = run_ocr(img)
    page_type = infer_page_type(text)
    bill_items = parse_items(text)

    page = PageLineItems(
        page_no="1",
        page_type=page_type,
        bill_items=bill_items
    )

    resp = ExtractBillResponse(
        is_success=True,
        token_usage=TokenUsage(
            total_tokens=0,
            input_tokens=0,
            output_tokens=0
        ),
        data=DataPayload(
            pagewise_line_items=[page],
            total_item_count=len(bill_items)
        )
    )

    return resp