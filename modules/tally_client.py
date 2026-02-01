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
    xml = f"""
<ENVELOPE>
  <HEADER>
    <VERSION>1</VERSION>
    <TALLYREQUEST>Export</TALLYREQUEST>
    <TYPE>Data</TYPE>
    <ID>Voucher Register</ID>
  </HEADER>
  <BODY>
    <DESC>
      <STATICVARIABLES>
        <SVEXPORTFORMAT>$$SysName:PDF</SVEXPORTFORMAT>
        <SVVOUCHERNUMBER>{invoice_number}</SVVOUCHERNUMBER>
      </STATICVARIABLES>
    </DESC>
  </BODY>
</ENVELOPE>
""".strip()

    response = _post_xml(tally_url, xml)
    if not response.ok:
        raise RuntimeError("PDF export failed")

    content_type = response.headers.get("Content-Type", "")
    if "application/pdf" not in content_type.lower():
        raise RuntimeError("Tally did not return PDF data")

    with open(path, "wb") as file_handle:
        file_handle.write(response.content)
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