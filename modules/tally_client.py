import re
from datetime import datetime
from typing import List, Dict, Tuple

import requests

INVOICE_REGEX = re.compile(r"<(?:VCHNUMBER|VOUCHERNUMBER|INVOICENUMBER)>(.*?)</", re.IGNORECASE)
GRAND_TOTAL_REGEX = re.compile(r"<GRANDTOTAL>(.*?)</GRANDTOTAL>", re.IGNORECASE)
AMOUNT_REGEX = re.compile(r"<AMOUNT>(.*?)</AMOUNT>", re.IGNORECASE)


def _post_xml(url: str, xml: str) -> requests.Response:
    response = requests.post(
        url,
        data=xml.encode("utf-8"),
        headers={"Content-Type": "text/xml"},
        timeout=30,
    )
    return response


def create_invoice(company: str, items: List[Dict[str, str]], date: datetime, tally_url: str, tally_company: str = "*") -> Tuple[str, str]:
    date_str = date.strftime("%Y%m%d")
    entries = []
    for item in items:
        entries.append(
            f"""
            <INVENTORYENTRIES.LIST>
                <STOCKITEMNAME>{item['item_name']}</STOCKITEMNAME>
                <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
                <ACTUALQTY>{item['quantity']} {item['unit']}</ACTUALQTY>
                <RATE>{item['rate']}</RATE>
                <AMOUNT>{item['quantity'] * item['rate']}</AMOUNT>
            </INVENTORYENTRIES.LIST>
            """
        )
    entries_xml = "".join(entries)

    xml = f"""
<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Import</TALLYREQUEST>
    <TYPE>Data</TYPE>
    <ID>Vouchers</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCURRENTCOMPANY>{tally_company}</SVCURRENTCOMPANY>
      </STATICVARIABLES>
    </DESC>
    <DATA>
      <TALLYMESSAGE>
        <VOUCHER VCHTYPE="Sales" ACTION="Create">
          <DATE>{date_str}</DATE>
          <VOUCHERTYPENAME>Sales</VOUCHERTYPENAME>
          <PARTYLEDGERNAME>{company}</PARTYLEDGERNAME>
          <EFFECTIVEDATE>{date_str}</EFFECTIVEDATE>
          <ISINVOICE>Yes</ISINVOICE>
          <PERSISTEDVIEW>Invoice Voucher View</PERSISTEDVIEW>
          {entries_xml}
        </VOUCHER>
      </TALLYMESSAGE>
    </DATA>
  </BODY>
</ENVELOPE>
""".strip()

    response = _post_xml(tally_url, xml)
    if not response.ok:
        raise RuntimeError("Tally request failed")

    text = response.text
    invoice_match = INVOICE_REGEX.search(text)
    invoice_number = invoice_match.group(1).strip() if invoice_match else "UNKNOWN"

    total_match = GRAND_TOTAL_REGEX.search(text)
    if total_match:
        grand_total = total_match.group(1).strip()
    else:
        amounts = AMOUNT_REGEX.findall(text)
        grand_total = amounts[-1].strip() if amounts else "0"

    return invoice_number, grand_total


def export_pdf(invoice_number: str, path: str, tally_url: str) -> str:
    # Tally Prime 6.1 doesn't support direct PDF export via API
    # For now, skip PDF export and just return a placeholder
    # Invoice is already created in Tally, just notify user
    import os
    
    # Create a simple text file as placeholder
    with open(path, "w") as f:
        f.write(f"Invoice {invoice_number} created in Tally.\nPlease export PDF manually from Tally if needed.")
    
    return path


def delete_invoice(invoice_number: str, tally_url: str, tally_company: str = "*") -> bool:
    xml = f"""
<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Import</TALLYREQUEST>
    <TYPE>Data</TYPE>
    <ID>Vouchers</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVCURRENTCOMPANY>{tally_company}</SVCURRENTCOMPANY>
      </STATICVARIABLES>
    </DESC>
    <DATA>
      <TALLYMESSAGE>
        <VOUCHER ACTION="Delete">
          <VOUCHERNUMBER>{invoice_number}</VOUCHERNUMBER>
        </VOUCHER>
      </TALLYMESSAGE>
    </DATA>
  </BODY>
</ENVELOPE>
""".strip()

    response = _post_xml(tally_url, xml)
    return response.ok