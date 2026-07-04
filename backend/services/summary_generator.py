import json
import io
import csv
import logging
from sqlalchemy.orm import Session
from sqlalchemy import extract
import models
from datetime import datetime
from services.anomaly_service import calculate_compliance_score

logger = logging.getLogger(__name__)


def generate_monthly_summary(db: Session, org_id: str, month_str: str) -> dict:
    try:
        year, month = map(int, month_str.split("-"))
    except (ValueError, TypeError):
        logger.warning("Invalid month format '%s', defaulting to current month", month_str)
        now = datetime.utcnow()
        year, month = now.year, now.month

    txs = (
        db.query(models.Transaction)
        .filter(models.Transaction.org_id == org_id)
        .filter(extract("year", models.Transaction.date) == year)
        .filter(extract("month", models.Transaction.date) == month)
        .all()
    )

    total_sales = 0.0
    total_itc = 0.0
    all_anomalies = []
    b2b_sales = []
    b2c_sales = []

    for tx in txs:
        for anom in tx.anomalies:
            all_anomalies.append({"rule_id": anom.rule_id, "severity": anom.severity})

        if tx.transaction_type == models.TransactionType.SALE:
            total_sales += tx.total_amount
            if tx.gstin:
                b2b_sales.append(tx)
            else:
                b2c_sales.append(tx)
        elif tx.transaction_type == models.TransactionType.EXPENSE:
            total_itc += tx.gst_amount

    output_gst = sum(tx.gst_amount for tx in txs if tx.transaction_type == models.TransactionType.SALE)
    net_payable = output_gst - total_itc

    compliance_score = calculate_compliance_score(all_anomalies)

    return {
        "month": f"{year}-{month:02d}",
        "total_sales": total_sales,
        "total_input_tax_credit": total_itc,
        "net_payable_gst": net_payable,
        "transaction_count": len(txs),
        "compliance_score": compliance_score,
        "gstr1": {
            "b2b": [
                {
                    "gstin": tx.gstin,
                    "invoice_no": tx.invoice_no,
                    "date": tx.date.strftime("%Y-%m-%d") if tx.date else None,
                    "total_value": tx.total_amount,
                    "tax_value": tx.gst_amount,
                    "pos": tx.place_of_supply,
                }
                for tx in b2b_sales
            ],
            "b2c": [
                {
                    "invoice_no": tx.invoice_no,
                    "date": tx.date.strftime("%Y-%m-%d") if tx.date else None,
                    "total_value": tx.total_amount,
                    "tax_value": tx.gst_amount,
                    "pos": tx.place_of_supply,
                }
                for tx in b2c_sales
            ],
        },
    }


def export_gstr_data(data: dict, format: str = "json") -> str:
    if format == "json":
        return json.dumps(data, indent=2)

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Type", "GSTIN", "Invoice No", "Date", "Total Value", "Tax Value", "POS"])
    for tx in data.get("gstr1", {}).get("b2b", []):
        writer.writerow(
            ["B2B", tx.get("gstin", ""), tx.get("invoice_no", ""), tx.get("date", ""),
             tx.get("total_value", 0), tx.get("tax_value", 0), tx.get("pos", "")]
        )
    for tx in data.get("gstr1", {}).get("b2c", []):
        writer.writerow(
            ["B2C", "", tx.get("invoice_no", ""), tx.get("date", ""),
             tx.get("total_value", 0), tx.get("tax_value", 0), tx.get("pos", "")]
        )
    return output.getvalue()
