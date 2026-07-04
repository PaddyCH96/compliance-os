import json
import os
import re
import logging
from openai import OpenAI

logger = logging.getLogger(__name__)

VALID_HSN_PREFIXES = ["01", "02", "03", "04", "05", "06", "07", "08", "09", "10",
                       "11", "12", "13", "14", "15", "16", "17", "18", "19", "20",
                       "21", "22", "23", "24", "25", "26", "27", "28", "29", "30",
                       "31", "32", "33", "34", "35", "36", "37", "38", "39", "40",
                       "41", "42", "43", "44", "45", "46", "47", "48", "49", "50",
                       "51", "52", "53", "54", "55", "56", "57", "58", "59", "60",
                       "61", "62", "63", "64", "65", "66", "67", "68", "69", "70",
                       "71", "72", "73", "74", "75", "76", "77", "78", "79", "80",
                       "81", "82", "83", "84", "85", "86", "87", "88", "89", "90",
                       "91", "92", "93", "94", "95", "96", "97", "98", "99"]


def _get_openai_client():
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        return OpenAI(api_key=api_key)
    return None


def parse_invoice_text(text: str) -> dict:
    if not text.strip():
        return {}

    prompt = f"""
You are an expert Indian GST accountant. Parse the following OCR text from an invoice.
Return ONLY a JSON object with this exact schema:
{{
  "gstin": "string or null",
  "invoice_no": "string or null",
  "date": "YYYY-MM-DD or null",
  "vendor_name": "string or null",
  "total_amount": float,
  "gst_amount": float,
  "cgst_amount": float,
  "sgst_amount": float,
  "igst_amount": float,
  "classification": "B2B" or "B2C",
  "place_of_supply": "string or null",
  "hsn_sac_code": "string or null",
  "reverse_charge": true or false,
  "line_items": [
    {{
      "description": "string",
      "quantity": float,
      "rate": float,
      "tax_rate": float,
      "amount": float,
      "hsn_sac": "string or null"
    }}
  ],
  "confidence": float between 0.0 and 1.0
}}

Rules:
- gst_amount = cgst_amount + sgst_amount + igst_amount
- HSN codes are 4-8 digit numbers
- SAC codes start with 99
- CGST goes to central govt, SGST to state, IGST for inter-state
- B2B if buyer GSTIN present, B2C if absent

Raw text:
---
{text[:4000]}
---
"""

    client = _get_openai_client()
    if client:
        try:
            response = client.chat.completions.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
            )
            content = response.choices[0].message.content.strip()
            if content.startswith("```"):
                content = re.sub(r'^```(?:json)?\s*', '', content)
                content = re.sub(r'\s*```$', '', content)
            try:
                result = json.loads(content)
                return _post_process(result)
            except json.JSONDecodeError:
                json_match = re.search(r'\{[^{}]*\}', content, re.DOTALL)
                if json_match:
                    try:
                        return _post_process(json.loads(json_match.group(0)))
                    except json.JSONDecodeError:
                        pass
                logger.warning("Failed to parse LLM response as JSON")
        except Exception as e:
            logger.error("LLM extraction error: %s", str(e))

    logger.info("Using mock LLM extraction")
    return mock_extractor(text)


def _post_process(data: dict) -> dict:
    if not data.get("confidence"):
        data["confidence"] = 0.8

    cgst = float(data.get("cgst_amount", 0) or 0)
    sgst = float(data.get("sgst_amount", 0) or 0)
    igst = float(data.get("igst_amount", 0) or 0)
    total_gst = cgst + sgst + igst
    if total_gst > 0 and not float(data.get("gst_amount", 0) or 0):
        data["gst_amount"] = total_gst

    if data.get("hsn_sac_code"):
        data["hsn_sac_code"] = data["hsn_sac_code"].strip()
        if not data["hsn_sac_code"][:2].isdigit():
            data["hsn_sac_code"] = None

    return data


GSTIN_REGEX = re.compile(r'\d{2}[A-Z]{5}\d{4}[A-Z]{1}[A-Z\d]{1}[Z]{1}[A-Z\d]{1}')


def validate_gstin(gstin: str) -> bool:
    if not gstin or len(gstin) != 15:
        return False
    if not GSTIN_REGEX.fullmatch(gstin):
        return False
    return True


def mock_extractor(text: str) -> dict:
    gstin_match = GSTIN_REGEX.search(text)
    total_match = re.search(r'(?:Total|Amount|Grand Total)[^\d]*([\d,]+\.?\d*)', text, re.IGNORECASE)
    date_match = re.search(r'(\d{4}-\d{2}-\d{2})', text)
    inv_match = re.search(r'(?:No|Invoice|Inv|Bill)[.:\s]*#?([A-Z0-9][-A-Z0-9]{2,})', text, re.IGNORECASE)
    vendor_match = re.search(r'(?:INVOICE|Bill)\s*(?:from|by|of)?\s*[-–]\s*(.+)', text, re.IGNORECASE)

    total_amount = 0.0
    if total_match:
        try:
            total_amount = float(total_match.group(1).replace(',', ''))
        except (ValueError, AttributeError):
            pass

    gst_amount = total_amount * 0.1525 if total_amount else 180.0
    cgst = gst_amount / 2
    sgst = gst_amount / 2

    return {
        "gstin": gstin_match.group(0) if gstin_match else "27AAAAA0000A1Z5",
        "invoice_no": inv_match.group(1) if inv_match else "INV-" + str(os.getpid())[-6:],
        "date": date_match.group(1) if date_match else "2023-10-01",
        "vendor_name": vendor_match.group(1).strip() if vendor_match else "Mock Vendor Pvt Ltd",
        "total_amount": total_amount or 1180.0,
        "gst_amount": round(gst_amount, 2),
        "cgst_amount": round(cgst, 2),
        "sgst_amount": round(sgst, 2),
        "igst_amount": 0.0,
        "classification": "B2B" if gstin_match else "B2C",
        "place_of_supply": "Maharashtra",
        "hsn_sac_code": None,
        "reverse_charge": False,
        "confidence": 0.5,
        "line_items": [
            {"description": "Item 1", "quantity": 1, "rate": total_amount / 2 if total_amount else 500,
             "tax_rate": 18, "amount": round(total_amount / 2, 2) if total_amount else 590, "hsn_sac": None},
            {"description": "Item 2", "quantity": 1, "rate": total_amount / 2 if total_amount else 500,
             "tax_rate": 18, "amount": round(total_amount / 2, 2) if total_amount else 590, "hsn_sac": None},
        ],
    }
