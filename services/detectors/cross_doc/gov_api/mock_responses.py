# Mock responses for government API integrations
# In production, replace with live API calls to:
# - CERSAI: https://cersai.org.in (property encumbrance registry)
# - MCA21:  https://www.mca.gov.in (company ROC filings)
# - DigiLocker: https://digilocker.gov.in (Aadhaar-linked docs)
# - RERA: state-specific portals (property registration)
# Set GOV_API_MOCK=false in .env to enable live calls

"""
DocSentinel — Mock Government API Responses

Provides realistic mock data for development and demo environments.
Each response mirrors the actual API contract so that switching to
live endpoints requires only changing GOV_API_MOCK=false in .env.
"""

# ─── CERSAI: Central Registry of Securitisation Asset Reconstruction ──────────
# Checks whether a property (by survey number) is already pledged as collateral.

CERSAI_RESPONSES = {
    "SY/123/456": {
        "encumbered": True,
        "existing_lender": "SBI Housing Finance",
        "loan_amount": 4500000,
        "registration_date": "2023-06-15",
        "property_type": "residential_land",
        "status": "active",
    },
    "SY/789/012": {
        "encumbered": False,
        "existing_lender": None,
        "loan_amount": None,
        "registration_date": None,
        "property_type": "agricultural_land",
        "status": "clear",
    },
    "SY/456/789": {
        "encumbered": True,
        "existing_lender": "HDFC Bank Ltd",
        "loan_amount": 7800000,
        "registration_date": "2022-11-20",
        "property_type": "commercial_plot",
        "status": "active",
    },
    "SY/111/222": {
        "encumbered": False,
        "existing_lender": None,
        "loan_amount": None,
        "registration_date": None,
        "property_type": "residential_land",
        "status": "clear",
    },
    "SY/333/444": {
        "encumbered": False,
        "existing_lender": None,
        "loan_amount": None,
        "registration_date": None,
        "property_type": "agricultural_land",
        "status": "clear",
    },
}

# ─── MCA21: Ministry of Corporate Affairs — ROC Filings ──────────────────────
# Validates company registration details and financial filings.

MCA21_RESPONSES = {
    "U72900KA2015PTC082811": {
        "company_name": "DEMO TECH PVT LTD",
        "paid_up_capital": 1000000,
        "authorized_capital": 5000000,
        "status": "Active",
        "date_of_incorporation": "2015-03-22",
        "registered_office": "Bangalore, Karnataka",
        "directors": ["RAVI KUMAR", "ANITHA SHARMA"],
        "last_agm_date": "2023-09-30",
        "last_balance_sheet_date": "2024-03-31",
        "roc": "ROC-Bangalore",
    },
    "U45200MH2018PTC301456": {
        "company_name": "GREENFIELD REALTY LTD",
        "paid_up_capital": 25000000,
        "authorized_capital": 100000000,
        "status": "Active",
        "date_of_incorporation": "2018-07-10",
        "registered_office": "Mumbai, Maharashtra",
        "directors": ["SURESH PATEL", "MEENA IYER", "ANIL DESHMUKH"],
        "last_agm_date": "2023-09-28",
        "last_balance_sheet_date": "2024-03-31",
        "roc": "ROC-Mumbai",
    },
    "L01100DL1991GOI042934": {
        "company_name": "NATIONAL INFRA CORP",
        "paid_up_capital": 500000000,
        "authorized_capital": 1000000000,
        "status": "Strike Off",
        "date_of_incorporation": "1991-05-14",
        "registered_office": "New Delhi",
        "directors": ["RAJESH GUPTA"],
        "last_agm_date": "2019-09-30",
        "last_balance_sheet_date": "2020-03-31",
        "roc": "ROC-Delhi",
    },
}

# ─── DigiLocker: Aadhaar-linked Document Authenticity ─────────────────────────
# Verifies whether a PAN card / ITR is genuine and Aadhaar-linked.

DIGILOCKER_RESPONSES = {
    "ABCDE1234F": {
        "verified": True,
        "document_type": "ITR",
        "fiscal_year": "2023-24",
        "holder_name": "RAMESH KUMAR SHARMA",
        "aadhaar_linked": True,
        "issue_date": "2024-07-15",
    },
    "BCDEG5678H": {
        "verified": True,
        "document_type": "PAN_CARD",
        "fiscal_year": None,
        "holder_name": "ANITHA SHARMA",
        "aadhaar_linked": True,
        "issue_date": "2019-02-10",
    },
    "XYZAB9999Z": {
        "verified": False,
        "document_type": "ITR",
        "fiscal_year": "2023-24",
        "holder_name": "UNKNOWN",
        "aadhaar_linked": False,
        "issue_date": None,
        "error": "PAN not found in DigiLocker registry — possible fabrication",
    },
    "FGHIJ4321K": {
        "verified": True,
        "document_type": "ITR",
        "fiscal_year": "2022-23",
        "holder_name": "SURESH PATEL",
        "aadhaar_linked": True,
        "issue_date": "2023-08-01",
    },
}

# ─── RERA: Real Estate Regulatory Authority — Property Registration ───────────
# Validates whether a property is registered with the state RERA portal.

RERA_RESPONSES = {
    "RERA/KA/2023/001234": {
        "registered": True,
        "project_name": "Prestige Lakeside Habitat",
        "promoter": "Prestige Estates Projects Ltd",
        "district": "Bangalore Urban",
        "state": "Karnataka",
        "registration_date": "2023-01-15",
        "validity_date": "2028-01-14",
        "completion_status": "Under Construction",
    },
    "RERA/MH/2022/005678": {
        "registered": True,
        "project_name": "Lodha World Towers",
        "promoter": "Macrotech Developers Ltd",
        "district": "Mumbai",
        "state": "Maharashtra",
        "registration_date": "2022-06-01",
        "validity_date": "2027-05-31",
        "completion_status": "Completed",
    },
    "RERA/KA/INVALID/9999": {
        "registered": False,
        "project_name": None,
        "promoter": None,
        "district": None,
        "state": "Karnataka",
        "registration_date": None,
        "validity_date": None,
        "error": "Property ID not found in RERA registry — unregistered project",
    },
}
