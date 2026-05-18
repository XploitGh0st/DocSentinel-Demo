"""
DocSentinel — Financial Rules Validator

Rule-based detection of anomalies in financial statements submitted during
loan underwriting. Violations are scored by severity and contribute to the
overall NLP anomaly score.

Rules: profit_exceeds_revenue, itr_bs_income_mismatch, negative_net_worth,
suspicious_round_numbers, revenue_growth_anomaly, zero_tax_on_high_income,
expense_ratio_anomaly
"""

import os
import re
from typing import Optional


class FinancialValidator:
    """
    Validates financial statement documents against domain-specific business rules.
    Runs only on documents with doc_type == "financial_statement".
    Severity mapping: critical → 1.0, high → 0.7, medium → 0.4, low → 0.2
    """

    RULES = [
        "profit_exceeds_revenue",
        "itr_bs_income_mismatch",
        "negative_net_worth",
        "suspicious_round_numbers",
        "revenue_growth_anomaly",
        "zero_tax_on_high_income",
        "expense_ratio_anomaly",
    ]

    SEVERITY_SCORES = {"critical": 1.0, "high": 0.7, "medium": 0.4, "low": 0.2}

    def validate(self, entities: dict, doc_text: str) -> list[dict]:
        """Run all financial validation rules against extracted entities and text."""
        violations = []
        amounts = entities.get("amounts", [])

        violations.extend(self._check_profit_exceeds_revenue(doc_text))
        violations.extend(self._check_itr_bs_income_mismatch(doc_text))
        violations.extend(self._check_negative_net_worth(doc_text))
        violations.extend(self._check_suspicious_round_numbers(amounts))
        violations.extend(self._check_revenue_growth_anomaly(doc_text))
        violations.extend(self._check_zero_tax_on_high_income(doc_text))
        violations.extend(self._check_expense_ratio_anomaly(doc_text))
        return violations

    def _check_profit_exceeds_revenue(self, doc_text: str) -> list[dict]:
        """Net profit cannot exceed gross revenue — basic accounting impossibility."""
        net_profit = self._find_amount(doc_text, ["net profit", "profit after tax", "PAT"])
        gross_revenue = self._find_amount(doc_text, ["gross revenue", "total income", "turnover"])
        if net_profit and gross_revenue and net_profit > gross_revenue:
            return [{"rule": "profit_exceeds_revenue", "severity": "critical",
                     "detail": f"Net profit Rs.{net_profit:,.0f} exceeds gross revenue Rs.{gross_revenue:,.0f}",
                     "values": {"net_profit": net_profit, "gross_revenue": gross_revenue}}]
        return []

    def _check_itr_bs_income_mismatch(self, doc_text: str) -> list[dict]:
        """ITR income vs balance sheet income should not deviate more than threshold."""
        itr_income = self._find_amount(doc_text, ["income as per ITR", "taxable income"])
        bs_income = self._find_amount(doc_text, ["income as per books", "book profit"])
        threshold = float(os.getenv("ITR_BS_DEVIATION_THRESHOLD", "0.10"))
        if itr_income and bs_income and itr_income > 0:
            deviation = abs(itr_income - bs_income) / itr_income
            if deviation > threshold:
                return [{"rule": "itr_bs_income_mismatch", "severity": "high",
                         "detail": f"ITR income vs balance sheet deviation: {deviation:.1%}",
                         "values": {"itr_income": itr_income, "bs_income": bs_income,
                                    "deviation_pct": round(deviation * 100, 1)}}]
        return []

    def _check_negative_net_worth(self, doc_text: str) -> list[dict]:
        """Negative net worth indicates potential insolvency."""
        net_worth = self._find_amount(doc_text, ["net worth", "shareholders equity", "net assets"])
        if net_worth is not None and net_worth < 0:
            return [{"rule": "negative_net_worth", "severity": "high",
                     "detail": f"Net worth is negative: Rs.{net_worth:,.0f}"}]
        return []

    def _check_suspicious_round_numbers(self, amounts: list[float]) -> list[dict]:
        """If >80% of major amounts are exact lakh multiples, likely fabricated."""
        major_amounts = [a for a in amounts if a > 100000]
        if len(major_amounts) >= 3:
            round_count = sum(1 for a in major_amounts if a % 100000 == 0)
            if round_count / len(major_amounts) > 0.8:
                return [{"rule": "suspicious_round_numbers", "severity": "medium",
                         "detail": f"{round_count}/{len(major_amounts)} major amounts are exact lakh multiples"}]
        return []

    def _check_revenue_growth_anomaly(self, doc_text: str) -> list[dict]:
        """YoY revenue growth exceeding 200% is a strong indicator of inflation."""
        current = self._find_amount(doc_text, ["current year revenue", "revenue FY2024", "revenue 2023-24"])
        previous = self._find_amount(doc_text, ["previous year revenue", "revenue FY2023", "revenue 2022-23"])
        if current and previous and previous > 0:
            growth = (current - previous) / previous
            if growth > 2.0:
                return [{"rule": "revenue_growth_anomaly", "severity": "high",
                         "detail": f"Revenue growth of {growth:.0%} YoY exceeds realistic bounds",
                         "values": {"current_revenue": current, "previous_revenue": previous,
                                    "growth_pct": round(growth * 100, 1)}}]
        return []

    def _check_zero_tax_on_high_income(self, doc_text: str) -> list[dict]:
        """If declared income > 10L but tax paid = 0, violates IT regulations."""
        income = self._find_amount(doc_text, ["total income", "gross income", "taxable income", "declared income"])
        tax = self._find_amount(doc_text, ["tax paid", "income tax", "tax payable", "TDS"])
        if income and income > 1000000 and tax is not None and tax == 0:
            return [{"rule": "zero_tax_on_high_income", "severity": "critical",
                     "detail": f"Declared income Rs.{income:,.0f} but tax paid is Rs.0",
                     "values": {"declared_income": income, "tax_paid": tax}}]
        return []

    def _check_expense_ratio_anomaly(self, doc_text: str) -> list[dict]:
        """If total expenses > 95% of revenue, suspicious minimal margin."""
        expenses = self._find_amount(doc_text, ["total expenses", "total expenditure", "operating expenses"])
        revenue = self._find_amount(doc_text, ["total revenue", "total income", "gross revenue", "turnover"])
        if expenses and revenue and revenue > 0:
            ratio = expenses / revenue
            if ratio > 0.95:
                year_refs = re.findall(r"(?:FY|fy|20)\s*(?:19|20|21|22|23|24)\s*[-]\s*(?:20|21|22|23|24|25)", doc_text)
                consecutive = len(year_refs) >= 3
                return [{"rule": "expense_ratio_anomaly",
                         "severity": "high" if consecutive else "medium",
                         "detail": (f"Expense ratio {ratio:.1%} of revenue"
                                    + (" across multiple consecutive years" if consecutive else "")
                                    + " — minimal operating margin"),
                         "values": {"total_expenses": expenses, "total_revenue": revenue,
                                    "expense_ratio_pct": round(ratio * 100, 1), "consecutive_years": consecutive}}]
        return []

    def _find_amount(self, text: str, keywords: list[str]) -> Optional[float]:
        """Find the first monetary amount following any of the given keywords."""
        text_lower = text.lower()
        pat = r"₹\s*([\d,]+(?:\.\d{2})?)|[Rr]s\.?\s*([\d,]+(?:\.\d{2})?)"
        for kw in keywords:
            idx = text_lower.find(kw.lower())
            if idx != -1:
                snippet = text[idx:idx + 100]
                match = re.search(pat, snippet)
                if match:
                    raw = match.group(1) or match.group(2)
                    return float(raw.replace(",", ""))
        return None
