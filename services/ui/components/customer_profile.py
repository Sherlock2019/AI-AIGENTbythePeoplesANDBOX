# services/ui/components/customer_profile.py
"""
Customer 360 / Single Customer View for the Credit Appraisal stage.

Ten MOCK customer master records (CIF) keyed by application_id APP_0001..APP_0010.
Layout follows core-banking conventions (CIF header, field grids, Accounts,
Arrangements, Limits, Collateral, KYC/Compliance). All data is synthetic.

Live application metrics (income, DTI, LTV, score, decision, …) are always taken
from the scored row so the profile matches the decisions table.
"""
from __future__ import annotations

import html
import hashlib
from datetime import date, timedelta
from typing import Any, Dict, List, Optional

import pandas as pd
import streamlit as st

# ─────────────────────────────────────────────────────────────
# MOCK CUSTOMER MASTER (CIF) — 10 records
# ─────────────────────────────────────────────────────────────
MOCK_CUSTOMERS: Dict[str, Dict[str, Any]] = {
    "APP_0001": {
        "cif": "100245871", "mnemonic": "LTHANH01", "title": "Mr", "name": "Le Van Thanh",
        "gender": "Male", "dob": "1984-03-12", "marital": "Married", "dependants": 2,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "079084001234", "legal_exp": "2029-03-12",
        "address": "45 Nguyen Hue, Ben Nghe Ward, District 1, Ho Chi Minh City",
        "phone": "+84 90 123 4567", "email": "thanh.le@example.com",
        "sector": "1001 – Individual", "industry": "4711 – Retail Trade", "target": "Mass Retail",
        "segment": "Mass", "officer": "RO-112 · Pham Thi Mai", "branch": "HCM-001 District 1",
        "since": "2012-06-04",
        "employer": "Saigon Mart JSC", "position": "Store Supervisor", "emp_type": "Permanent – Full Time",
        "kyc_risk": "Low", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2026-02-10",
        "bureau": "CIC", "enquiries_6m": 3,
        "accounts": [("Current Account", 0.18), ("Savings Account", 0.35)],
        "loans": [("Personal Loan", 0.40, 13.5, 36), ("Motorbike Loan", 0.15, 11.9, 24)],
        "cards": [("Visa Classic", 0.10, 0.82)],
        "collateral": [("Vehicle", "Honda SH 2022 – Reg. 59X1-234.56", 0.30)],
        "purpose": "Home renovation", "product": "Unsecured Personal Loan", "term": 48,
    },
    "APP_0002": {
        "cif": "100245902", "mnemonic": "NHLINH02", "title": "Ms", "name": "Nguyen Hoai Linh",
        "gender": "Female", "dob": "1990-11-25", "marital": "Single", "dependants": 0,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "001190004567", "legal_exp": "2030-11-25",
        "address": "12 Tran Hung Dao, Hoan Kiem District, Hanoi",
        "phone": "+84 91 234 5678", "email": "linh.nguyen@example.com",
        "sector": "1001 – Individual", "industry": "6201 – Software Development", "target": "Affluent Professionals",
        "segment": "Affluent", "officer": "RO-207 · Tran Quoc Bao", "branch": "HAN-003 Hoan Kiem",
        "since": "2015-09-18",
        "employer": "FPT Software", "position": "Senior Solution Architect", "emp_type": "Permanent – Full Time",
        "kyc_risk": "Low", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2025-12-01",
        "bureau": "CIC", "enquiries_6m": 1,
        "accounts": [("Current Account", 0.25), ("Savings Account", 0.90), ("Term Deposit 12M", 1.20)],
        "loans": [("Mortgage Loan", 3.20, 8.9, 240), ("Car Loan", 0.60, 9.5, 60)],
        "cards": [("Visa Platinum", 0.30, 0.25), ("Mastercard World", 0.20, 0.10)],
        "collateral": [("Residential Property", "Apartment 1802, Vinhomes Metropolis, Ba Dinh", 5.50),
                       ("Vehicle", "Mazda CX-5 2023 – Reg. 30K-567.89", 0.75)],
        "purpose": "Purchase of second property", "product": "Home Equity Loan", "term": 180,
    },
    "APP_0003": {
        "cif": "100246033", "mnemonic": "DMKHOA03", "title": "Mr", "name": "Dang Minh Khoa",
        "gender": "Male", "dob": "1978-07-02", "marital": "Married", "dependants": 3,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "048078007788", "legal_exp": "2028-07-02",
        "address": "88 Bach Dang, Hai Chau District, Da Nang",
        "phone": "+84 93 345 6789", "email": "khoa.dang@example.com",
        "sector": "1002 – Sole Proprietor", "industry": "5510 – Hotels & Accommodation", "target": "SME Owners",
        "segment": "Business Banking", "officer": "RO-318 · Vo Thi Hanh", "branch": "DAN-001 Hai Chau",
        "since": "2009-02-27",
        "employer": "Khoa Riverside Homestay (Owner)", "position": "Proprietor", "emp_type": "Self-Employed",
        "kyc_risk": "Medium", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2025-08-14",
        "bureau": "CIC", "enquiries_6m": 4,
        "accounts": [("Business Current Account", 0.45), ("Savings Account", 0.20)],
        "loans": [("SME Working Capital", 1.10, 10.5, 12), ("Commercial Property Loan", 2.40, 9.8, 120)],
        "cards": [("Business Visa Gold", 0.25, 0.64)],
        "collateral": [("Commercial Property", "Homestay, 22 An Thuong 4, Ngu Hanh Son", 4.20)],
        "purpose": "Business expansion – 6 new rooms", "product": "SME Term Loan", "term": 84,
    },
    "APP_0004": {
        "cif": "100246157", "mnemonic": "PTLAN04", "title": "Mrs", "name": "Pham Thi Lan",
        "gender": "Female", "dob": "1987-01-19", "marital": "Married", "dependants": 1,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "031187002345", "legal_exp": "2027-01-19",
        "address": "27 Lach Tray, Ngo Quyen District, Hai Phong",
        "phone": "+84 94 456 7890", "email": "lan.pham@example.com",
        "sector": "1001 – Individual", "industry": "8510 – Education", "target": "Public Sector Employees",
        "segment": "Mass", "officer": "RO-421 · Hoang Van Duc", "branch": "HPH-002 Ngo Quyen",
        "since": "2018-05-11",
        "employer": "Hai Phong Dept. of Education", "position": "High School Teacher", "emp_type": "Civil Servant",
        "kyc_risk": "Low", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2026-04-22",
        "bureau": "CIC", "enquiries_6m": 6,
        "accounts": [("Payroll Account", 0.08)],
        "loans": [("Consumer Loan", 0.30, 16.0, 36), ("BNPL Facility", 0.05, 22.0, 12),
                  ("Personal Loan", 0.25, 14.5, 48)],
        "cards": [("Visa Classic", 0.12, 0.97)],
        "collateral": [],
        "purpose": "Debt consolidation", "product": "Consolidation Loan", "term": 60,
    },
    "APP_0005": {
        "cif": "100246290", "mnemonic": "TQHUY05", "title": "Mr", "name": "Tran Quang Huy",
        "gender": "Male", "dob": "1993-09-08", "marital": "Single", "dependants": 0,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "Passport", "legal_id": "C4567890", "legal_exp": "2031-09-08",
        "address": "210 Vo Van Tan, Ward 5, District 3, Ho Chi Minh City",
        "phone": "+84 96 567 8901", "email": "huy.tran@example.com",
        "sector": "1001 – Individual", "industry": "5320 – Courier / Ride-hailing", "target": "Gig Economy",
        "segment": "Emerging", "officer": "RO-115 · Pham Thi Mai", "branch": "HCM-004 District 3",
        "since": "2021-03-30",
        "employer": "Grab Vietnam (Partner Driver)", "position": "Driver-Partner", "emp_type": "Contract / Gig",
        "kyc_risk": "Medium", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2025-10-05",
        "bureau": "CIC", "enquiries_6m": 5,
        "accounts": [("Current Account", 0.05), ("e-Wallet Linked Account", 0.03)],
        "loans": [("Vehicle Loan", 0.55, 12.9, 48)],
        "cards": [("Debit Mastercard", 0.00, 0.00)],
        "collateral": [("Vehicle", "Toyota Vios 2021 – Reg. 51H-321.45", 0.60)],
        "purpose": "Vehicle upgrade (EV)", "product": "Auto Loan", "term": 60,
    },
    "APP_0006": {
        "cif": "100246412", "mnemonic": "BTNGOC06", "title": "Ms", "name": "Bui Thanh Ngoc",
        "gender": "Female", "dob": "1982-04-30", "marital": "Divorced", "dependants": 1,
        "nationality": "VN", "residence": "SG", "language": "English",
        "legal_doc": "Passport", "legal_id": "C1239876", "legal_exp": "2030-04-30",
        "address": "8 Marina View #23-05, Singapore 018960",
        "phone": "+65 8123 4567", "email": "ngoc.bui@example.com",
        "sector": "1003 – Non-Resident Individual", "industry": "6419 – Banking & Finance", "target": "Overseas Vietnamese",
        "segment": "Private", "officer": "PB-010 · Nguyen Duc Anh", "branch": "HCM-PB Private Banking",
        "since": "2011-01-15",
        "employer": "DBS Bank Ltd", "position": "VP, Treasury & Markets", "emp_type": "Permanent – Full Time",
        "kyc_risk": "Medium", "pep": "No", "aml": "Clear", "fatca": "Non-US Person · CRS: SG", "kyc_review": "2026-01-18",
        "bureau": "CIC", "enquiries_6m": 2,
        "accounts": [("USD Current Account", 0.40), ("Savings Account", 1.50), ("Term Deposit 24M", 2.80)],
        "loans": [("Mortgage Loan", 2.10, 8.2, 180)],
        "cards": [("Visa Infinite", 0.60, 0.15)],
        "collateral": [("Residential Property", "Villa 14, Thao Dien, Thu Duc City", 6.80),
                       ("Term Deposit Lien", "TD 24M – pledged 50%", 1.40)],
        "purpose": "Investment property – Phu Quoc", "product": "Property Investment Loan", "term": 120,
    },
    "APP_0007": {
        "cif": "100246538", "mnemonic": "VDNAM07", "title": "Mr", "name": "Vu Duc Nam",
        "gender": "Male", "dob": "1998-12-14", "marital": "Single", "dependants": 0,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "036098009911", "legal_exp": "2038-12-14",
        "address": "5 Ly Thuong Kiet, Ninh Kieu District, Can Tho",
        "phone": "+84 97 678 9012", "email": "nam.vu@example.com",
        "sector": "1001 – Individual", "industry": "4520 – Vehicle Repair", "target": "Young Professionals",
        "segment": "Emerging", "officer": "RO-502 · Le Thi Thu", "branch": "CTH-001 Ninh Kieu",
        "since": "2022-08-09",
        "employer": "Mekong Auto Service Co.", "position": "Technician", "emp_type": "Permanent – Full Time",
        "kyc_risk": "Low", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2026-05-03",
        "bureau": "CIC", "enquiries_6m": 2,
        "accounts": [("Payroll Account", 0.06), ("Savings Account", 0.10)],
        "loans": [],
        "cards": [("Visa Debit", 0.00, 0.00)],
        "collateral": [],
        "purpose": "Workshop equipment purchase", "product": "Unsecured Personal Loan", "term": 36,
    },
    "APP_0008": {
        "cif": "100246671", "mnemonic": "HTMAI08", "title": "Dr", "name": "Hoang Thi Mai",
        "gender": "Female", "dob": "1975-06-21", "marital": "Married", "dependants": 2,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "046075003322", "legal_exp": "2027-06-21",
        "address": "33 Le Loi, Vinh Ninh Ward, Hue City",
        "phone": "+84 98 789 0123", "email": "mai.hoang@example.com",
        "sector": "1001 – Individual", "industry": "8610 – Hospital Activities", "target": "Medical Professionals",
        "segment": "Affluent", "officer": "RO-611 · Ngo Minh Tuan", "branch": "HUE-001 Le Loi",
        "since": "2005-10-03",
        "employer": "Hue Central Hospital", "position": "Head of Cardiology", "emp_type": "Civil Servant",
        "kyc_risk": "Low", "pep": "Yes – Domestic (Provincial Council)", "aml": "Clear – EDD on file",
        "fatca": "Non-US Person", "kyc_review": "2025-11-27",
        "bureau": "CIC", "enquiries_6m": 1,
        "accounts": [("Current Account", 0.30), ("Savings Account", 1.10)],
        "loans": [("Mortgage Loan", 1.40, 8.5, 180), ("Education Loan", 0.35, 9.0, 60)],
        "cards": [("Visa Platinum", 0.25, 0.42)],
        "collateral": [("Residential Property", "Townhouse, 17 Nguyen Hue, Hue City", 3.10)],
        "purpose": "Private clinic fit-out", "product": "Professional Loan", "term": 72,
    },
    "APP_0009": {
        "cif": "100246804", "mnemonic": "NGTUAN09", "title": "Mr", "name": "Ngo Gia Tuan",
        "gender": "Male", "dob": "1969-02-05", "marital": "Married", "dependants": 2,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "075069005544", "legal_exp": "2029-02-05",
        "address": "102 Dong Khoi, Bien Hoa City, Dong Nai",
        "phone": "+84 90 890 1234", "email": "tuan.ngo@example.com",
        "sector": "1002 – Sole Proprietor", "industry": "0150 – Mixed Farming", "target": "Agri Business",
        "segment": "Business Banking", "officer": "RO-705 · Dinh Van Long", "branch": "DNA-002 Bien Hoa",
        "since": "2003-04-16",
        "employer": "Gia Tuan Durian Farm (Owner)", "position": "Proprietor", "emp_type": "Self-Employed",
        "kyc_risk": "Low", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2025-07-09",
        "bureau": "CIC", "enquiries_6m": 2,
        "accounts": [("Business Current Account", 0.50), ("Savings Account", 0.70)],
        "loans": [("Agri Seasonal Loan", 0.90, 9.2, 12), ("Equipment Loan", 0.45, 10.0, 48)],
        "cards": [("Business Visa Gold", 0.20, 0.30)],
        "collateral": [("Agricultural Land", "4.2 ha farmland, Long Khanh, Dong Nai", 5.00),
                       ("Machinery", "Kubota L5018 tractor + irrigation system", 0.40)],
        "purpose": "Cold-storage facility", "product": "Agri Investment Loan", "term": 96,
    },
    "APP_0010": {
        "cif": "100246937", "mnemonic": "DTHOA10", "title": "Ms", "name": "Do Thu Hoa",
        "gender": "Female", "dob": "1995-08-17", "marital": "Engaged", "dependants": 0,
        "nationality": "VN", "residence": "VN", "language": "Vietnamese",
        "legal_doc": "National ID", "legal_id": "027095006677", "legal_exp": "2035-08-17",
        "address": "56 Hung Vuong, Ha Long City, Quang Ninh",
        "phone": "+84 92 901 2345", "email": "hoa.do@example.com",
        "sector": "1001 – Individual", "industry": "7310 – Advertising & Marketing", "target": "Young Professionals",
        "segment": "Mass", "officer": "RO-808 · Tran Thi Yen", "branch": "QNI-001 Ha Long",
        "since": "2019-12-02",
        "employer": "Sun Group – Ha Long Complex", "position": "Marketing Executive", "emp_type": "Permanent – Full Time",
        "kyc_risk": "Low", "pep": "No", "aml": "Clear", "fatca": "Non-US Person", "kyc_review": "2026-03-15",
        "bureau": "CIC", "enquiries_6m": 4,
        "accounts": [("Payroll Account", 0.07), ("Savings Account", 0.22)],
        "loans": [("Personal Loan", 0.20, 13.0, 24)],
        "cards": [("Mastercard Gold", 0.15, 0.58)],
        "collateral": [],
        "purpose": "Wedding & household setup", "product": "Unsecured Personal Loan", "term": 36,
    },
}

DPD_COLORS = {"0": "#1f9d55", "30": "#e3a008", "60": "#e8590c", "90": "#c81e1e"}


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────
def _seed(text: str) -> int:
    return int(hashlib.md5(text.encode()).hexdigest()[:8], 16)


def _num(row: Dict[str, Any], *keys, default=None):
    for k in keys:
        if k in row and pd.notna(row[k]):
            try:
                return float(row[k])
            except (TypeError, ValueError):
                continue
    return default


def _money(v: Optional[float], ccy: str) -> str:
    if v is None:
        return "—"
    return f"{ccy} {v:,.2f}"


def _e(v: Any) -> str:
    return html.escape("—" if v is None or v == "" else str(v))


def _status_chip(text: str, kind: str) -> str:
    return f'<span class="c360-chip c360-{kind}">{_e(text)}</span>'


def _grid(fields: List[tuple]) -> str:
    cells = "".join(
        f'<div class="c360-f"><div class="c360-l">{_e(k)}</div><div class="c360-v">{v if isinstance(v, _Raw) else _e(v)}</div></div>'
        for k, v in fields
    )
    return f'<div class="c360-grid">{cells}</div>'


class _Raw(str):
    """Marker for pre-built HTML inside a field grid."""


def _table(headers: List[str], rows: List[List[Any]], num_cols: tuple = ()) -> str:
    if not rows:
        return '<div class="c360-empty">No records</div>'
    th = "".join(f'<th class="{"r" if i in num_cols else ""}">{_e(h)}</th>' for i, h in enumerate(headers))
    body = ""
    for r in rows:
        tds = "".join(
            f'<td class="{"r" if i in num_cols else ""}">{c if isinstance(c, _Raw) else _e(c)}</td>'
            for i, c in enumerate(r)
        )
        body += f"<tr>{tds}</tr>"
    return f'<table class="c360-t"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table>'


def _section(title: str, ref: str, inner: str) -> str:
    return (f'<div class="c360-sec"><div class="c360-sh"><span>{_e(title)}</span>'
            f'<span class="c360-ref">{_e(ref)}</span></div><div class="c360-sb">{inner}</div></div>')


_CSS = """
<style>
.c360{font-family:"Segoe UI",Roboto,Arial,sans-serif;font-size:12.5px;color:#1c2b39;background:#eef1f5;
      border:1px solid #c5ced8;border-radius:4px;overflow:hidden}
.c360-hdr{background:#0b2545;color:#fff;padding:10px 14px;display:flex;justify-content:space-between;align-items:center}
.c360-hdr .n{font-size:17px;font-weight:600;letter-spacing:.2px}
.c360-hdr .s{font-size:11.5px;color:#b8c7dc;margin-top:2px}
.c360-hdr .k{text-align:right;font-size:11.5px;color:#b8c7dc}
.c360-hdr .k b{color:#fff;font-size:14px}
.c360-bar{background:#13315c;color:#dbe4f0;font-size:11px;padding:5px 14px;display:flex;gap:22px;flex-wrap:wrap}
.c360-bar b{color:#fff;font-weight:600}
.c360-kpis{display:grid;grid-template-columns:repeat(6,1fr);gap:1px;background:#c5ced8;border-bottom:1px solid #c5ced8}
.c360-kpi{background:#fff;padding:8px 12px}
.c360-kpi .l{font-size:10.5px;text-transform:uppercase;color:#5b6b7c;letter-spacing:.4px}
.c360-kpi .v{font-size:15px;font-weight:600;color:#0b2545;margin-top:2px}
.c360-body{padding:10px}
.c360-sec{background:#fff;border:1px solid #c5ced8;border-radius:3px;margin-bottom:10px}
.c360-sh{background:#dde5ee;border-bottom:1px solid #c5ced8;padding:5px 10px;font-weight:600;font-size:12px;
         text-transform:uppercase;letter-spacing:.5px;color:#0b2545;display:flex;justify-content:space-between}
.c360-ref{font-weight:400;color:#5b6b7c;text-transform:none;letter-spacing:0}
.c360-sb{padding:8px 10px}
.c360-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:0 18px}
.c360-f{display:flex;border-bottom:1px dotted #d5dce4;padding:4px 0}
.c360-l{width:46%;color:#5b6b7c;font-size:11.5px}
.c360-v{width:54%;font-weight:500;color:#1c2b39}
.c360-t{width:100%;border-collapse:collapse;font-size:12px}
.c360-t th{background:#f3f6f9;color:#3d4f61;text-align:left;font-weight:600;padding:5px 8px;border-bottom:1px solid #c5ced8;
           font-size:11px;text-transform:uppercase;letter-spacing:.3px}
.c360-t td{padding:5px 8px;border-bottom:1px solid #e6ebf0;color:#1c2b39}
.c360-t tr:hover td{background:#f7fafc}
.c360-t .r{text-align:right;font-variant-numeric:tabular-nums}
.c360-chip{display:inline-block;padding:1px 8px;border-radius:2px;font-size:10.5px;font-weight:600;letter-spacing:.3px}
.c360-ok{background:#e3f4ea;color:#11663a;border:1px solid #9fd6b5}
.c360-warn{background:#fff5e0;color:#8a5a00;border:1px solid #f0cf86}
.c360-bad{background:#fde8e8;color:#9b1c1c;border:1px solid #f3b0b0}
.c360-info{background:#e6effa;color:#1b4f8a;border:1px solid #a9c5e8}
.c360-empty{color:#7a8896;font-style:italic;padding:4px 0}
.c360-dpd{display:flex;gap:3px;flex-wrap:wrap;margin-top:4px}
.c360-dpd div{width:30px;text-align:center;font-size:9.5px;color:#fff;padding:3px 0;border-radius:2px}
.c360-dpdm{display:flex;gap:3px;flex-wrap:wrap}
.c360-dpdm div{width:30px;text-align:center;font-size:9px;color:#5b6b7c}
.c360-foot{font-size:10.5px;color:#7a8896;padding:6px 12px;border-top:1px solid #c5ced8;background:#f7f9fb}
</style>
"""


# ─────────────────────────────────────────────────────────────
# Build profile (mock CIF + live application row)
# ─────────────────────────────────────────────────────────────
def build_profile(app_id: str, row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    base = MOCK_CUSTOMERS.get(app_id)
    if base is None:
        return None
    p = dict(base)
    seed = _seed(app_id)
    income = _num(row, "income", default=60000.0)
    monthly = income / 12.0
    p["annual_income"] = income
    p["monthly_income"] = monthly
    p["emp_years"] = int(_num(row, "employment_years", default=5))
    p["joined_employer"] = (date.today() - timedelta(days=365 * p["emp_years"])).isoformat()
    ref = date(2026, 11, 6)

    # Accounts (balances scale with income)
    accts = []
    for i, (prod, mult) in enumerate(p["accounts"]):
        bal = round(income * mult * (0.85 + (seed >> i) % 30 / 100), 2)
        opened = date.fromisoformat(p["since"]) + timedelta(days=200 * i)
        accts.append({
            "no": f"{1000 + seed % 9000:04d}{i:02d}{(seed >> 4) % 10000:04d}",
            "product": prod, "ccy": "USD" if prod.startswith("USD") else None,
            "working": bal, "available": round(bal * (0.97 if "Term" not in prod else 0.0), 2),
            "opened": opened.isoformat(), "status": "Active" if "Term" not in prod else "Active – Locked",
        })
    p["acct_rows"] = accts

    # Existing arrangements — match count with application 'current_loans' when available
    loans = list(p["loans"])
    n_cur = _num(row, "current_loans")
    if n_cur is not None:
        n_cur = int(n_cur)
        extra_pool = [("Consumer Loan", 0.12, 18.0, 24), ("Overdraft Facility", 0.08, 15.0, 12),
                      ("Instalment Plan", 0.05, 0.0, 12), ("BNPL Facility", 0.04, 22.0, 6)]
        k = 0
        while len(loans) < n_cur:
            loans.append(extra_pool[k % len(extra_pool)])
            k += 1
        loans = loans[:n_cur] if n_cur >= 0 else loans
    delinq = int(_num(row, "num_delinquencies", default=0))
    arr = []
    total_emi = 0.0
    for i, (prod, mult, rate, term) in enumerate(loans):
        orig = round(income * mult, 2)
        elapsed = min(term - 1, 6 + (seed >> (i + 2)) % max(term, 1))
        outstanding = round(orig * max(0.05, 1 - elapsed / term), 2)
        r = rate / 1200.0
        emi = orig * r / (1 - (1 + r) ** -term) if r > 0 else orig / term
        total_emi += emi
        start = ref - timedelta(days=30 * elapsed)
        dpd = 0
        if delinq >= 3 and i == 0:
            dpd = 30 if delinq < 4 else 60
        arr.append({
            "id": f"AA{25 - (elapsed // 12):02d}{(seed + i * 7919) % 100000:05d}",
            "product": prod, "orig": orig, "out": outstanding, "rate": rate, "term": term,
            "start": start.isoformat(), "maturity": (start + timedelta(days=30 * term)).isoformat(),
            "emi": emi, "dpd": dpd,
        })
    p["arr_rows"] = arr
    p["total_emi"] = total_emi
    p["total_exposure"] = sum(a["out"] for a in arr)

    # Cards / limits
    p["card_rows"] = [{"product": c, "limit": round(income * m, 2), "bal": round(income * m * u, 2), "util": u}
                      for c, m, u in p["cards"]]

    # Collateral
    p["coll_rows"] = [{"id": f"COLL.{p['cif']}.{i + 1}", "type": t, "desc": d,
                       "mv": round(income * m, 2), "lv": round(income * m * (0.7 if "Property" in t or "Land" in t else 0.5), 2)}
                      for i, (t, d, m) in enumerate(p["collateral"])]

    # Banking behaviour (12M)
    p["avg_credit"] = monthly * (1.05 + seed % 20 / 100)
    p["avg_debit"] = monthly * (0.78 + seed % 25 / 100)
    p["salary_credit"] = "Yes – via payroll" if "Self" not in p["emp_type"] and "Gig" not in p["emp_type"] else "No – irregular inflows"
    p["returned_items"] = max(0, delinq - 2)
    p["od_days"] = delinq * 3 + seed % 4

    # 24-month payment history (DPD buckets), deterministic from delinquencies
    hist = ["0"] * 24
    for j in range(min(delinq, 24)):
        pos = (seed >> (j * 3)) % 24
        hist[pos] = "30" if j < 3 else ("60" if j < 4 else "90")
    p["dpd_hist"] = hist
    p["months"] = [(ref.replace(day=1) - timedelta(days=30 * (23 - m))).strftime("%b") for m in range(24)]

    # Bureau
    cs = _num(row, "credit_score")
    p["bureau_score"] = int(cs) if cs is not None else None
    p["bureau_grade"] = ("A" if cs and cs >= 750 else "B" if cs and cs >= 700 else "C" if cs and cs >= 650 else "D") if cs else "—"
    p["hist_len"] = int(_num(row, "credit_history_length", default=0))
    p["worst_24m"] = max((int(h) for h in hist), default=0)
    return p


# ─────────────────────────────────────────────────────────────
# Render
# ─────────────────────────────────────────────────────────────
def _decision_chip(dec: str) -> str:
    d = (dec or "").lower()
    return _status_chip(dec.upper() if dec else "PENDING", "ok" if d == "approved" else "bad" if d == "denied" else "warn")


def render_profile_html(app_id: str, row: Dict[str, Any], ccy: str = "USD") -> str:
    p = build_profile(app_id, row)
    dec = str(row.get("decision", "") or "")
    req = _num(row, "loan_amount")
    dti = _num(row, "DTI", "dti", "debt_to_income")
    ltv = _num(row, "LTV", "ltv")
    score = _num(row, "score")
    conf = _num(row, "confidence")
    cust_id = row.get("customer_id", "—")

    if p is None:
        inner = _section("Loan Application", app_id, _grid([
            ("Application ID", app_id), ("Customer ID", cust_id),
            ("Requested Amount", _money(req, ccy)), ("Annual Income", _money(_num(row, "income"), ccy)),
            ("DTI", f"{dti:.1%}" if dti is not None else "—"), ("LTV", f"{ltv:.1%}" if ltv is not None else "—"),
            ("AI Score", f"{score:.4f}" if score is not None else "—"), ("Decision", _Raw(_decision_chip(dec))),
            ("Top Feature", row.get("top_feature")),
        ]) + f'<div class="c360-empty">No customer master record (CIF) on file for {html.escape(app_id)}. '
              f'Mock CIF records exist for APP_0001 – APP_0010.</div>')
        return f'{_CSS}<div class="c360"><div class="c360-body">{inner}</div></div>'

    kyc_kind = "ok" if p["kyc_risk"] == "Low" else "warn" if p["kyc_risk"] == "Medium" else "bad"
    age = (date(2026, 11, 6) - date.fromisoformat(p["dob"])).days // 365

    header = f"""
    <div class="c360-hdr">
      <div><div class="n">{_e(p['title'])} {_e(p['name'])}</div>
           <div class="s">CIF {_e(p['cif'])} · Mnemonic {_e(p['mnemonic'])} · {_e(p['segment'])} · {_e(p['branch'])}</div></div>
      <div class="k">Application <b>{_e(app_id)}</b><br/>Customer ID {_e(cust_id)} &nbsp; {_decision_chip(dec)}</div>
    </div>
    <div class="c360-bar">
      <span>Account Officer <b>{_e(p['officer'])}</b></span>
      <span>Customer Since <b>{_e(p['since'])}</b></span>
      <span>KYC Risk <b>{_e(p['kyc_risk'])}</b></span>
      <span>PEP <b>{_e(p['pep'])}</b></span>
      <span>Status <b>ACTIVE</b></span>
    </div>
    <div class="c360-kpis">
      <div class="c360-kpi"><div class="l">Requested</div><div class="v">{_money(req, ccy)}</div></div>
      <div class="c360-kpi"><div class="l">Total Exposure</div><div class="v">{_money(p['total_exposure'], ccy)}</div></div>
      <div class="c360-kpi"><div class="l">Deposits</div><div class="v">{_money(sum(a['working'] for a in p['acct_rows']), ccy)}</div></div>
      <div class="c360-kpi"><div class="l">Bureau Score</div><div class="v">{_e(p['bureau_score'])} <small>({_e(p['bureau_grade'])})</small></div></div>
      <div class="c360-kpi"><div class="l">DTI / LTV</div><div class="v">{f"{dti:.1%}" if dti is not None else "—"} / {f"{ltv:.1%}" if ltv is not None else "—"}</div></div>
      <div class="c360-kpi"><div class="l">AI Score / Conf.</div><div class="v">{f"{score:.3f}" if score is not None else "—"} / {f"{conf:.2f}" if conf is not None else "—"}</div></div>
    </div>"""

    customer = _section("Customer Details", f"CUSTOMER {p['cif']}", _grid([
        ("Full Name", f"{p['title']} {p['name']}"), ("Gender", p["gender"]), ("Date of Birth", f"{p['dob']} (Age {age})"),
        ("Marital Status", p["marital"]), ("Dependants", p["dependants"]), ("Language", p["language"]),
        ("Nationality", p["nationality"]), ("Residence", p["residence"]), ("Sector", p["sector"]),
        ("Industry", p["industry"]), ("Target Market", p["target"]), ("Segment", p["segment"]),
        ("Address", p["address"]), ("Mobile", p["phone"]), ("Email", p["email"]),
    ]))
    kyc = _section("KYC & Compliance", "CUSTOMER.KYC", _grid([
        ("Legal Doc Type", p["legal_doc"]), ("Legal ID", p["legal_id"]), ("Doc Expiry", p["legal_exp"]),
        ("KYC Risk Rating", _Raw(_status_chip(p["kyc_risk"], kyc_kind))), ("Last KYC Review", p["kyc_review"]),
        ("Next KYC Review", f"{int(p['kyc_review'][:4]) + (1 if p['kyc_risk'] != 'Low' else 3)}{p['kyc_review'][4:]}"),
        ("PEP Status", _Raw(_status_chip(p["pep"], "warn" if p["pep"].startswith("Yes") else "ok"))),
        ("AML / Sanctions", _Raw(_status_chip(p["aml"], "ok"))), ("FATCA / CRS", p["fatca"]),
    ]))
    employment = _section("Employment & Income", "CUSTOMER.EMPLOYMENT", _grid([
        ("Employer", p["employer"]), ("Occupation", p["position"]), ("Employment Type", p["emp_type"]),
        ("Years in Employment", p["emp_years"]), ("Employed Since", p["joined_employer"]),
        ("Income Verification", "Payslips + Bank Stmt" if "Self" not in p["emp_type"] else "Tax Returns + Bank Stmt"),
        ("Annual Gross Income", _money(p["annual_income"], ccy)), ("Monthly Gross Income", _money(p["monthly_income"], ccy)),
        ("Monthly Debt Service", _money(p["total_emi"], ccy)),
    ]))
    accounts = _section("Accounts", f"{len(p['acct_rows'])} record(s)", _table(
        ["Account No", "Product", "Ccy", "Working Balance", "Available", "Opened", "Status"],
        [[a["no"], a["product"], a["ccy"] or ccy, f"{a['working']:,.2f}", f"{a['available']:,.2f}", a["opened"],
          _Raw(_status_chip(a["status"], "ok" if a["status"] == "Active" else "info"))] for a in p["acct_rows"]],
        num_cols=(3, 4)))
    behaviour = _section("Account Conduct (12M)", "STMT.ENTRY summary", _grid([
        ("Avg Monthly Credits", _money(p["avg_credit"], ccy)), ("Avg Monthly Debits", _money(p["avg_debit"], ccy)),
        ("Net Monthly Flow", _money(p["avg_credit"] - p["avg_debit"], ccy)),
        ("Salary Credited", p["salary_credit"]), ("Returned Items", p["returned_items"]), ("Days in Overdraft", p["od_days"]),
    ]))
    arrangements = _section("Lending Arrangements", f"{len(p['arr_rows'])} active", _table(
        ["Arrangement", "Product", "Original", "Outstanding", "Rate %", "Term", "Start", "Maturity", "Instalment", "DPD"],
        [[a["id"], a["product"], f"{a['orig']:,.2f}", f"{a['out']:,.2f}", f"{a['rate']:.2f}", f"{a['term']}M",
          a["start"], a["maturity"], f"{a['emi']:,.2f}",
          _Raw(_status_chip(str(a["dpd"]), "ok" if a["dpd"] == 0 else "warn" if a["dpd"] <= 30 else "bad"))]
         for a in p["arr_rows"]], num_cols=(2, 3, 4, 8)))
    limits = _section("Card & Revolving Limits", "LIMIT", _table(
        ["Product", "Limit", "Outstanding", "Utilisation"],
        [[c["product"], f"{c['limit']:,.2f}", f"{c['bal']:,.2f}",
          _Raw(_status_chip(f"{c['util']:.0%}", "ok" if c["util"] < 0.5 else "warn" if c["util"] < 0.8 else "bad"))]
         for c in p["card_rows"]], num_cols=(1, 2)))
    collateral = _section("Collateral", "COLLATERAL", _table(
        ["Collateral ID", "Type", "Description", "Market Value", "Lending Value"],
        [[c["id"], c["type"], c["desc"], f"{c['mv']:,.2f}", f"{c['lv']:,.2f}"] for c in p["coll_rows"]],
        num_cols=(3, 4)))

    dpd_cells = "".join(f'<div style="background:{DPD_COLORS[h]}">{h}</div>' for h in p["dpd_hist"])
    month_cells = "".join(f"<div>{m}</div>" for m in p["months"])
    bureau = _section("Credit Bureau", p["bureau"], _grid([
        ("Bureau Score", p["bureau_score"]), ("Grade", p["bureau_grade"]), ("Credit History", f"{p['hist_len']} yrs"),
        ("Enquiries (6M)", p["enquiries_6m"]), ("Delinquencies", int(_num(row, "num_delinquencies", default=0))),
        ("Worst Status (24M)", _Raw(_status_chip(f"{p['worst_24m']} DPD", "ok" if p["worst_24m"] == 0 else "warn" if p["worst_24m"] <= 30 else "bad"))),
    ]) + f'<div style="margin-top:8px;font-size:11px;color:#5b6b7c">Repayment history – last 24 months (DPD)</div>'
         f'<div class="c360-dpd">{dpd_cells}</div><div class="c360-dpdm">{month_cells}</div>')

    application = _section("Loan Application & AI Assessment", app_id, _grid([
        ("Product", p["product"]), ("Purpose", p["purpose"]), ("Requested Amount", _money(req, ccy)),
        ("Requested Term", f"{p['term']} months"), ("Proposed DTI", f"{dti:.1%}" if dti is not None else "—"),
        ("Proposed LTV", f"{ltv:.1%}" if ltv is not None else "—"),
        ("AI Score", f"{score:.4f}" if score is not None else "—"), ("Confidence", f"{conf:.3f}" if conf is not None else "—"),
        ("Decision", _Raw(_decision_chip(dec))), ("Top Feature", row.get("top_feature")),
        ("Proposed Option", row.get("proposed_loan_option")), ("Consolidation", row.get("proposed_consolidation_loan")),
    ]) + (f'<div style="margin-top:6px"><span class="c360-l">Explanation:</span> {_e(row.get("explanation"))}</div>'
          if row.get("explanation") else ""))

    body = (application + customer + kyc + employment + accounts + behaviour
            + arrangements + limits + collateral + bureau)
    foot = (f'<div class="c360-foot">Single Customer View · generated {date.today().isoformat()} · '
            f'SYNTHETIC MOCK DATA – for demonstration only</div>')
    return f'{_CSS}<div class="c360">{header}<div class="c360-body">{body}</div>{foot}</div>'


@st.dialog("Customer 360 — Single Customer View", width="large")
def _profile_dialog(app_id: str, row: Dict[str, Any], ccy: str):
    raw = render_profile_html(app_id, row, ccy)
    # Flatten: indented lines would otherwise be parsed as markdown code blocks
    st.markdown("".join(line.strip() for line in raw.splitlines()), unsafe_allow_html=True)


def render_decisions_table_with_profiles(df_view: pd.DataFrame, key: str) -> None:
    """Decisions table with row selection → opens the Customer 360 dialog."""
    ccy = st.session_state.get("currency_code") or "USD"
    st.caption("👉 Select a row (checkbox on the left of the application) to open the customer profile. "
               "Mock CIF records: APP_0001 – APP_0010.")
    event = st.dataframe(
        df_view, use_container_width=True, key=key,
        on_select="rerun", selection_mode="single-row",
    )
    rows = (event.selection.rows if event is not None and hasattr(event, "selection") else []) or []
    last_key = f"{key}__last_profile"
    if not rows:
        st.session_state[last_key] = None
        return
    rec = df_view.iloc[rows[0]].to_dict()
    app_id = str(rec.get("application_id", ""))
    # Open only when the selection changes, so closing the dialog doesn't reopen it on every rerun
    reopen = st.button(f"📇 Open customer profile — {app_id}", key=f"{key}__reopen")
    if reopen or st.session_state.get(last_key) != app_id:
        st.session_state[last_key] = app_id
        _profile_dialog(app_id, rec, ccy)
