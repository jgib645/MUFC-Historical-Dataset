"""Curated inputs for the share, market value and dividend tables (Part 15).

Every figure is transcribed from a cited source; nothing is estimated. Where a
value is worked out from sourced figures (market value = price x shares, a
pounds figure converted from dollars), the build marks it ``calculated``.

Money rules (owner): pounds only, nominal, no inflation adjustment. US-dollar
figures keep the dollar original next to the pounds value, converted at that
day's Federal Reserve H.10 noon buying rate (FRED series DEXUSUK, US dollars
per pound; public domain).

Sources (all allow reuse with attribution):
- Companies House filings (UK public register): Manchester United PLC
  (02570509) annual reports 1991-2005, Red Football Shareholder Ltd (05321162)
  group accounts 2006-2025. Scanned PDFs, read with OCR; figures checked
  against the accounts' own totals.
- SEC EDGAR filings of Manchester United plc (CIK 1549107): Form 20-F cover
  pages, IPO prospectus (424B4), selling-shareholder prospectus supplements
  (424B7) and earnings releases (6-K). US government site; filings are public.
- Wikipedia (CC BY-SA), only for figures the filings above do not give.
"""

CH_DOCS = {  # (company number, accounts made up to) -> Companies House filing PDF
    ("05321162", "2025-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzUxMDEwMjI4OWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2024-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzQ2MDQyODEyNmFkaXF6a2N4/document?format=pdf",
    ("05321162", "2023-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzQxMDkwODc5OWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2022-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzM2OTkyMzA4NGFkaXF6a2N4/document?format=pdf",
    ("05321162", "2021-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzMyNjY5MDcxOGFkaXF6a2N4/document?format=pdf",
    ("05321162", "2020-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzI4NzQzMTc1NmFkaXF6a2N4/document?format=pdf",
    ("05321162", "2019-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzI1NDE3NjU1M2FkaXF6a2N4/document?format=pdf",
    ("05321162", "2018-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzIyNzU3MTk5NWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2017-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzE5MzA4ODM3N2FkaXF6a2N4/document?format=pdf",
    ("05321162", "2016-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzE2NTExODQ1NmFkaXF6a2N4/document?format=pdf",
    ("05321162", "2015-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzEzNzcxNDM2OWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2014-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzExNDkyNDUwNWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2013-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzA4OTI1MjA2MWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2012-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzA3NDk2NDkzNmFkaXF6a2N4/document?format=pdf",
    ("05321162", "2011-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzA0OTQxNzU2NGFkaXF6a2N4/document?format=pdf",
    ("05321162", "2010-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzAzNDA1NjY5NGFkaXF6a2N4/document?format=pdf",
    ("05321162", "2009-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MzAwNzE2OTg1MGFkaXF6a2N4/document?format=pdf",
    ("05321162", "2008-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MjAyOTkwNzE3NWFkaXF6a2N4/document?format=pdf",
    ("05321162", "2007-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MjAwNDMyNTIwMGFkaXF6a2N4/document?format=pdf",
    ("05321162", "2006-06-30"): "https://find-and-update.company-information.service.gov.uk/company/05321162/filing-history/MTgwNDkxMjY2YWRpcXprY3g/document?format=pdf",
    ("02570509", "2005-06-30"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NTI3MzcyMjhhZGlxemtjeA/document?format=pdf",
    ("02570509", "2004-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/ODcyMjAzNjZhZGlxemtjeA/document?format=pdf",
    ("02570509", "2003-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NTM4NTkzNzRhZGlxemtjeA/document?format=pdf",
    ("02570509", "2002-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/ODg5MjA3MTlhZGlxemtjeA/document?format=pdf",
    ("02570509", "2001-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NDUzNTUyNDdhZGlxemtjeA/document?format=pdf",
    ("02570509", "2000-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NTkzMzEwMzhhZGlxemtjeA/document?format=pdf",
    ("02570509", "1999-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/MTMxMjk0NjQxYWRpcXprY3g/document?format=pdf",
    ("02570509", "1998-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NzA2MTU3OTFhZGlxemtjeA/document?format=pdf",
    ("02570509", "1997-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/MTA3MjgzNTU1YWRpcXprY3g/document?format=pdf",
    ("02570509", "1996-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NTMzNzkwODFhZGlxemtjeA/document?format=pdf",
    ("02570509", "1995-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/OTUwOTY0OTVhZGlxemtjeA/document?format=pdf",
    ("02570509", "1994-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/MTIwODQxNjA4YWRpcXprY3g/document?format=pdf",
    ("02570509", "1993-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/MzI4NjIxNzBhZGlxemtjeA/document?format=pdf",
    ("02570509", "1992-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/MTMzNDc5NjY4YWRpcXprY3g/document?format=pdf",
    ("02570509", "1991-07-31"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NTYxNDIyODNhZGlxemtjeA/document?format=pdf",
    ("02570509", "1991-05-15"): "https://find-and-update.company-information.service.gov.uk/company/02570509/filing-history/NjU3MTc2MjRhZGlxemtjeA/document?format=pdf",
}


def ch(co: str, made_up_to: str) -> str:
    return CH_DOCS[(co, made_up_to)]


PLC = "02570509"   # Manchester United PLC (LSE-listed 1991-2005)
RFSL = "05321162"  # Red Football Shareholder Ltd (top UK company of the Glazer group)

SEC = "https://www.sec.gov/Archives/edgar/data/1549107/"
F20 = {  # fiscal year -> Form 20-F
    2013: SEC + "000104746913009876/a2217035z20-f.htm",
    2014: SEC + "000104746914008570/a2221547z20-f.htm",
    2015: SEC + "000104746915007881/a2225776z20-f.htm",
    2016: SEC + "000104746916015489/a2229659z20-f.htm",
    2017: SEC + "000104746917006366/a2233228z20-f.htm",
    2018: SEC + "000104746918006489/a2236485z20-f.htm",
    2019: SEC + "000104746919005426/a2239626z20-f.htm",
    2020: SEC + "000110465920117718/tm2023793-1_20f.htm",
    2021: SEC + "000110465921117363/manu-20210630x20f.htm",
    2022: SEC + "000110465922102671/manu-20220630x20f.htm",
    2023: SEC + "000110465923112170/manu-20230630x20f.htm",
    2024: SEC + "000110465924099826/manu-20240630x20f.htm",
    2025: SEC + "000110465925091251/manu-20250630x20f.htm",
}
IPO = SEC + "000104746912008161/a2210672z424b4.htm"
S2021A = SEC + "000110465921036289/tm219125-6_424b7.htm"
S2021B = SEC + "000110465921124198/tm2129150-5_424b7.htm"
Q4_17 = SEC + "000110465917058185/a17-22319_1ex99d1.htm"
Q4_19 = SEC + "000110465919051098/a19-18880_3ex99d1.htm"
Q4_21 = SEC + "000110465921116655/tm2127771d1_ex99-1.htm"
Q4_23 = SEC + "000110465923111594/tm2329078d1_ex99-1.htm"
Q4_26 = ("https://www.businesswire.com/news/home/20260923900811/en/"
         "Manchester-United-PLC-Reports-Fourth-Quarter-and-Full-Year-Fiscal-2026-Results")
W_GLZ = "https://en.wikipedia.org/wiki/Glazer_ownership_of_Manchester_United"
W_HIST = "https://en.wikipedia.org/wiki/History_of_Manchester_United_F.C._(1986%E2%80%932013)"
FRED = "https://fred.stlouisfed.org/series/DEXUSUK"

# Day's USD per GBP (FRED DEXUSUK, Federal Reserve H.10 noon buying rate in New York).
FX = {
    "2012-08-10": 1.5679,
    "2021-03-10": 1.3899,
    "2021-03-11": 1.3980,
    "2021-10-04": 1.3602,
    "2021-10-05": 1.3640,
    "2024-02-20": 1.2645,
    "2024-12-18": 1.2696,
}

# ---------------------------------------------------------------- listings
# listing_id|listed_entity|entity_register_id|exchange|ticker|share_classes|quote_currency|
# start_date|start_date_precision|end_date|end_reason|note|source_url
LISTINGS = [
    ("SL01", "Manchester United PLC", "Companies House 02570509", "London Stock Exchange", "",
     "ordinary shares of 10p, one vote each", "GBP", "1991-06", "month", "2005-06-22",
     "delisted_after_takeover",
     "Placing and offer for sale at 385p agreed 22 May 1991; dealings began June 1991. "
     "Ticker not given in the sources used.",
     ch(PLC, "1991-07-31") + " ; " + W_HIST),
    ("SL02", "Red Football group (private; Manchester United PLC a subsidiary)",
     "Companies House 05321162", "none", "", "private holding companies", "GBP",
     "2005-06-22", "day", "2012-08-10", "relisted_on_nyse",
     "Unlisted gap: no share price exists. Owned through Red Football Shareholder Ltd by "
     "Red Football LLC / Red Football Limited Partnership (Glazer family trusts).",
     ch(RFSL, "2011-06-30") + " ; " + W_GLZ),
    ("SL03", "Manchester United plc (Cayman Islands)", "SEC CIK 1549107", "New York Stock Exchange",
     "MANU", "Class A (listed, 1 vote) and Class B (unlisted, 10 votes)", "USD",
     "2012-08-10", "day", "", "",
     "Class B shares convert to Class A on transfer to anyone outside the Glazer family group.",
     IPO + " ; " + W_GLZ),
]

# ---------------------------------------------------------------- share capital
# obs_date|listing_id|share_class|shares_outstanding|basis|needs_review|note|source_url
SHARE_CAPITAL = [
    ("1991-07-31", "SL01", "ordinary", 12163402, "issued_at_year_end", False, "", ch(PLC, "1991-07-31")),
    ("1992-07-31", "SL01", "ordinary", 12163402, "issued_at_year_end", False, "", ch(PLC, "1992-07-31")),
    ("1993-07-31", "SL01", "ordinary", 12163402, "issued_at_year_end", False, "", ch(PLC, "1993-07-31")),
    ("1994-07-31", "SL01", "ordinary", 12163402, "issued_at_year_end", False, "", ch(PLC, "1994-07-31")),
    ("1995-07-31", "SL01", "ordinary", 60817010, "issued_at_year_end", False,
     "After the 4-for-1 bonus issue of 1 Dec 1994", ch(PLC, "1995-07-31")),
    ("1996-07-31", "SL01", "ordinary", 61942010, "issued_at_year_end", False,
     "Called-up capital £6,194,201 at 10p", ch(PLC, "1996-07-31")),
    ("1997-07-31", "SL01", "ordinary", 64942010, "issued_at_year_end", False,
     "Called-up capital £6,494,201 at 10p", ch(PLC, "1997-07-31")),
    ("1998-07-31", "SL01", "ordinary", 259768040, "issued_at_year_end", False,
     "After the 3-for-1 capitalisation issue of 28 Nov 1997", ch(PLC, "1998-07-31")),
    ("1999-07-31", "SL01", "ordinary", 259768040, "issued_at_year_end", False, "", ch(PLC, "1999-07-31")),
    ("2000-07-31", "SL01", "ordinary", 259768040, "issued_at_year_end", False, "", ch(PLC, "2000-07-31")),
    ("2001-07-31", "SL01", "ordinary", 259768040, "issued_at_year_end", False, "", ch(PLC, "2001-07-31")),
    ("2002-07-31", "SL01", "ordinary", 259768040, "issued_at_year_end", False, "", ch(PLC, "2002-07-31")),
    ("2003-07-31", "SL01", "ordinary", 259768040, "issued_at_year_end", False, "", ch(PLC, "2003-07-31")),
    ("2004-07-31", "SL01", "ordinary", 262187628, "issued_at_year_end", False, "", ch(PLC, "2004-07-31")),
    ("2005-06-30", "SL01", "ordinary", 265192483, "issued_at_year_end", False,
     "Eleven-month year; delisted 22 Jun 2005", ch(PLC, "2005-06-30")),
    ("2012-08-10", "SL03", "A", 39685700, "after_ipo", False, "", IPO),
    ("2012-08-10", "SL03", "B", 124000000, "after_ipo", False, "", IPO),
]
NYSE_COVERS = {  # fiscal year -> (Class A, Class B) on the 20-F cover, as of 30 June
    2013: (39825595, 124000000), 2014: (39777957, 124000000), 2015: (39873074, 124000000),
    2016: (40025280, 124000000), 2017: (40194754, 124000000), 2018: (40526390, 124000000),
    2019: (40570967, 124000000), 2020: (38939193, 124000000), 2021: (43286805, 119707613),
    2022: (54537360, 110207613), 2023: (54537360, 110207613), 2024: (55016448, 114301320),
    2025: (56080686, 116348173),
}
NYSE_COVER_REVIEW = {
    2019: "Class A fell from 40,570,967 (FY2019) to 38,939,193 (FY2020); the fetched filing text does not explain why",
    2023: "Class A count identical to FY2022 on the cover; check against the FY2023 equity note",
    2024: "Class A is below FY2023 plus the 1,966,899 shares issued to Trawlers; check the FY2024 equity note",
}
for _fy, (_a, _b) in NYSE_COVERS.items():
    _rev = NYSE_COVER_REVIEW.get(_fy, "")
    SHARE_CAPITAL.append((f"{_fy}-06-30", "SL03", "A", _a, "20f_cover", bool(_rev), _rev, F20[_fy]))
    SHARE_CAPITAL.append((f"{_fy}-06-30", "SL03", "B", _b, "20f_cover", False, "", F20[_fy]))
SHARE_CAPITAL += [
    ("2021-03-10", "SL03", "A", 38939193, "prospectus_before_offering", False, "", S2021A),
    ("2021-03-10", "SL03", "B", 124000000, "prospectus_before_offering", False, "", S2021A),
    ("2021-03-11", "SL03", "A", 43231580, "prospectus_after_offering", False, "", S2021A),
    ("2021-03-11", "SL03", "B", 119707613, "prospectus_after_offering", False, "", S2021A),
    ("2021-10-04", "SL03", "A", 43295150, "prospectus_before_offering", False, "", S2021B),
    ("2021-10-04", "SL03", "B", 119707613, "prospectus_before_offering", False, "", S2021B),
    ("2021-10-05", "SL03", "A", 52795150, "prospectus_after_offering", False, "", S2021B),
    ("2021-10-05", "SL03", "B", 110207613, "prospectus_after_offering", False, "", S2021B),
]
VOTES_PER_SHARE = {"ordinary": 1, "A": 1, "B": 10}

# ---------------------------------------------------------------- prices
# obs_date|period_start|listing_id|share_class|price_type|price|currency|
# split_factor (shares then -> shares on the latest basis of that listing)|note|source_url
PRICES = [
    ("1991-05-22", "", "SL01", "ordinary", "flotation_offer_price", 3.85, "GBP", 20,
     "Placing and offer for sale of 2,077,922 new and 2,597,404 existing shares", ch(PLC, "1991-07-31")),
    ("1995-07-31", "", "SL01", "ordinary", "year_end_price", 1.55, "GBP", 4,
     "'Trading price at 31 July 1995'", ch(PLC, "1995-07-31")),
    ("1996-03-26", "", "SL01", "ordinary", "market_price_on_date", 2.82, "GBP", 4,
     "Market price on the day options were exercised", ch(PLC, "1996-07-31")),
    ("1996-12-10", "", "SL01", "ordinary", "placing_price", 5.58, "GBP", 4,
     "Placing of 3,000,000 shares through Merrill Lynch International", ch(PLC, "1997-07-31")),
]
LSE_YEAR_END = {  # FY -> (price at 31 July, low, high during the year), £, after the 1997 split
    1998: (1.65, 1.25, 1.70), 1999: (2.16, 1.57, 2.40), 2000: (3.21, 1.74, 4.12),
    2001: (1.75, 1.46, 3.30), 2002: (1.04, 1.04, 1.83), 2003: (1.6275, 0.93, 1.6275),
    2004: (2.535, 1.60, 2.795),
}
for _fy, (_c, _lo, _hi) in LSE_YEAR_END.items():
    _src = ch(PLC, f"{_fy}-07-31")
    PRICES.append((f"{_fy}-07-31", "", "SL01", "ordinary", "year_end_price", _c, "GBP", 1,
                   "Market price at 31 July from the remuneration report", _src))
    PRICES.append((f"{_fy}-07-31", f"{_fy - 1}-08-01", "SL01", "ordinary", "year_low", _lo, "GBP", 1, "", _src))
    PRICES.append((f"{_fy}-07-31", f"{_fy - 1}-08-01", "SL01", "ordinary", "year_high", _hi, "GBP", 1, "", _src))
PRICES += [
    ("2005-05-23", "", "SL01", "ordinary", "takeover_offer_price", 3.00, "GBP", 1,
     "Red Football unconditional mandatory cash offer", ch(PLC, "2005-06-30")),
    ("2012-08-10", "", "SL03", "A", "ipo_offer_price", 14.00, "USD", 1, "", IPO),
    ("2012-08-10", "", "SL03", "A", "close", 14.00, "USD", 1,
     "First day: rose to $14.05 then closed at the offer price", W_GLZ),
    ("2021-03-10", "", "SL03", "A", "last_reported_sale", 19.94, "USD", 1, "", S2021A),
    ("2021-03-11", "", "SL03", "A", "secondary_offering_price", 19.13, "USD", 1,
     "Price the underwriter paid the selling shareholder", S2021A),
    ("2021-10-04", "", "SL03", "A", "last_reported_sale", 19.67, "USD", 1, "", S2021B),
    ("2021-10-05", "", "SL03", "A", "secondary_offering_price", 16.98, "USD", 1,
     "Price the underwriter paid the selling shareholders", S2021B),
    ("2024-02-20", "", "SL03", "A", "tender_offer_price", 33.00, "USD", 1,
     "Trawlers (Jim Ratcliffe) tender offer accepted; same price for Class B bought from the Glazers",
     F20[2024]),
]

# ---------------------------------------------------------------- reported valuations
# obs_date|precision|listing_id|value_gbp|value_usd|value_type|note|source_url
REPORTED_VALUES = [
    ("1991-06", "month", "SL01", 18000000, None, "flotation_valuation",
     "As reported (Dobson & Goddard 2004 via Wikipedia); far below offer price x shares "
     "(about £47m), so the basis is unclear", W_HIST),
    ("1998-09-09", "day", "SL01", 623000000, None, "takeover_offer_value",
     "BSkyB offer, recommended by the board; blocked in 1999", ch(PLC, "1998-07-31")),
    ("2004-02-12", "day", "SL01", 741000000, None, "market_value_reported",
     "Share price up 5% on takeover talk", W_GLZ),
    ("2005-06-28", "day", "SL01", 790000000, None, "takeover_value",
     "Final valuation of the Glazer takeover ('almost £790 million')", W_GLZ),
    ("2012-08-10", "day", "SL03", None, 2300000000, "market_value_reported",
     "Close on the first day of trading valued the club at $2.3bn", W_GLZ),
]

# ---------------------------------------------------------------- dividends
# fiscal_year_id|period_end_date|listing_id|paying_entity|dividend_type|per_share|currency|
# per_share_gbp_reported|split_factor|total_gbp|total_basis|payment_date|note|source_url
_E_PLC = "Manchester United PLC"
DIVIDENDS = []
LSE_DIVIDENDS = {  # FY -> [(type, pence, total £000)]; FY1991 had no dividend for the part-year
    1992: [("interim", 6.0, 730), ("final", 12.0, 1459)],
    1993: [("interim", 6.0, 739), ("final", 13.5, 1642)],
    1994: [("interim", 6.5, 790), ("final", 14.5, 1764)],
    1995: [("interim", 1.4, 851), ("final", 3.1, 1886)],
    1996: [("interim", 1.6, 991), ("final", 3.6, 2230)],
    1997: [("interim", 1.9, 1234), ("final", 4.3, 2792)],
    1998: [("interim", 0.52, 1351), ("final", 1.18, 3065)],
    1999: [("interim", 0.55, 1429), ("final", 1.25, 3247)],
    2000: [("interim", 0.58, 1507), ("final", 1.32, 3429)],
    2001: [("interim", 0.61, 1585), ("final", 1.39, 3610)],
    2002: [("interim", 0.64, 1663), ("final", 1.46, 3792), ("special", 1.00, 2598)],
    2003: [("interim", 0.67, 1741), ("final", 1.83, 4754), ("special", 1.50, 3896)],
    2004: [("interim", 1.25, 3277), ("final", 1.40, 3697)],
    2005: [("interim", 1.325, 3439), ("final", 0.0, 0)],
}
LSE_PAY_DATES = {
    (2000, "final"): "2000-11-23", (2002, "final"): "2002-11-22", (2002, "special"): "2002-11-22",
    (2003, "interim"): "2003-05-16", (2003, "final"): "2003-11-21", (2003, "special"): "2003-11-21",
    (2004, "interim"): "2004-05-14", (2004, "final"): "2004-11-19", (2005, "interim"): "2005-05-13",
}


def _lse_split_factor(fy: int, kind: str) -> int:
    # Dividends declared before the 4-for-1 bonus issue (1 Dec 1994) or the
    # 3-for-1 capitalisation issue (28 Nov 1997) are on the old share basis.
    if fy <= 1994:
        return 20
    if fy < 1998:
        return 4
    return 1


for _fy, _rows in LSE_DIVIDENDS.items():
    _end = "2005-06-30" if _fy == 2005 else f"{_fy}-07-31"
    for _kind, _p, _tot in _rows:
        _note = "Restated per-share figures in later reports divide this by the split factor" \
            if _lse_split_factor(_fy, _kind) > 1 else ""
        if _fy == 2005 and _kind == "final":
            _note = "No final dividend after the takeover"
        DIVIDENDS.append((f"FY{_fy}", _end, "SL01", _E_PLC, _kind, round(_p / 100, 5), "GBP", None,
                          _lse_split_factor(_fy, _kind), _tot * 1000, "declared_for_year",
                          LSE_PAY_DATES.get((_fy, _kind), ""), _note,
                          ch(PLC, _end)))

_E_RFSL = "Red Football Shareholder Ltd (group)"
for _fy in range(2006, 2012):
    DIVIDENDS.append((f"FY{_fy}", f"{_fy}-06-30", "SL02", _E_RFSL, "none", 0.0, "GBP", None, 1, 0,
                      "paid_in_fiscal_year", "", "Accounts: no interim paid, no final recommended",
                      ch(RFSL, f"{_fy}-06-30")))
DIVIDENDS.append(("FY2012", "2012-06-30", "SL02", _E_RFSL, "interim", 10.10, "GBP", None, 1, 10000000,
                  "paid_in_fiscal_year", "",
                  "£10.10 per share on 990,004 shares, paid to the company's Glazer-controlled parent "
                  "before the August 2012 IPO", ch(RFSL, "2012-06-30")))

_E_MANU = "Manchester United plc"
NYSE_DIVIDENDS = {  # FY -> (declared $ per share, £ equivalent per 20-F, paid in year £, source of total)
    2013: (0.0, None, 0, F20[2016]), 2014: (0.0, None, 0, F20[2016]), 2015: (0.0, None, 0, F20[2016]),
    2016: (0.18, 0.12, 20084000, Q4_17), 2017: (0.18, 0.14, 23295000, Q4_17),
    2018: (0.18, 0.13, 21982000, Q4_19), 2019: (0.18, 0.14, 23326000, Q4_19),
    2020: (0.18, 0.14, 23229000, Q4_21), 2021: (0.09, 0.07, 10718000, Q4_21),
    2022: (0.27, 0.21, 33553000, Q4_23), 2023: (0.0, None, 0, Q4_23),
    2024: (0.0, None, 0, ch(RFSL, "2024-06-30")), 2025: (0.0, None, 0, ch(RFSL, "2025-06-30")),
    2026: (0.0, None, 0, Q4_26),
}
NYSE_DIV_SRC = {2016: F20[2016], 2017: F20[2020], 2018: F20[2020], 2019: F20[2020], 2020: F20[2020],
                2021: F20[2022], 2022: F20[2022]}
for _fy, (_ps, _gbp, _tot, _src) in NYSE_DIVIDENDS.items():
    _note = ""
    if _fy == 2022:
        _note = "Includes a payment deferred from FY2021; dividends suspended from Nov 2022 during the sale process"
    if _fy == 2016:
        _note = "First dividend since the IPO prospectus said none was intended"
    srcs = " ; ".join(dict.fromkeys(s for s in (NYSE_DIV_SRC.get(_fy), _src) if s))
    DIVIDENDS.append((f"FY{_fy}", f"{_fy}-06-30", "SL03", _E_MANU, "year_total" if _ps else "none",
                      _ps, "USD", _gbp, 1, _tot, "paid_in_fiscal_year", "", _note, srcs))

# ---------------------------------------------------------------- share transactions
# txn_id|date|precision|listing_id|txn_type|share_class|shares|price|currency|value_reported|
# value_currency|buyer|seller|owner_id|note|source_url
TRANSACTIONS = [
    ("1991-05-22", "day", "SL01", "flotation_new_shares", "ordinary", 2077922, 3.85, "GBP", 6700000, "GBP",
     "public shareholders", "Manchester United PLC", "OW00009",
     "Raised £6.7m per Wikipedia", ch(PLC, "1991-07-31") + " ; " + W_HIST),
    ("1991-05-22", "day", "SL01", "flotation_existing_shares", "ordinary", 2597404, 3.85, "GBP", None, "",
     "public shareholders", "existing shareholders", "OW00009", "", ch(PLC, "1991-07-31")),
    ("1994-12-01", "day", "SL01", "bonus_issue", "ordinary", 48653608, None, "", None, "",
     "", "", "", "4 new shares for each 1 held", ch(PLC, "1995-07-31")),
    ("1996-03-26", "day", "SL01", "option_exercise", "ordinary", 1125000, 0.678, "GBP", 762750, "GBP",
     "R P Launders", "Manchester United PLC", "", "Market price that day 282p", ch(PLC, "1996-07-31")),
    ("1996-12-10", "day", "SL01", "placing", "ordinary", 3000000, 5.58, "GBP", 16740000, "GBP",
     "institutional investors", "Manchester United PLC", "", "£16,654,000 net of expenses",
     ch(PLC, "1997-07-31")),
    ("1997-11-28", "day", "SL01", "capitalisation_issue", "ordinary", 194826030, None, "", None, "",
     "", "", "", "3 new shares for each 1 held", ch(PLC, "1998-07-31")),
    ("2004-07-31", "year", "SL01", "share_issue_options", "ordinary", 2419588, None, "", None, "",
     "", "Manchester United PLC", "", "Shares issued during FY2004", ch(PLC, "2004-07-31")),
    ("2005-06-30", "year", "SL01", "share_issue_options", "ordinary", 3004855, None, "", None, "",
     "", "Manchester United PLC", "", "Shares issued during the eleven months to 30 Jun 2005",
     ch(PLC, "2005-06-30")),
    ("2005-05-23", "day", "SL01", "takeover_offer", "ordinary", None, 3.00, "GBP", None, "",
     "Red Football Ltd", "remaining shareholders", "OW00014",
     "Unconditional mandatory cash offer for the shares Red did not hold", ch(PLC, "2005-06-30")),
    ("2005-06-22", "day", "SL01", "delisting", "ordinary", None, None, "", None, "",
     "", "", "OW00014", "Shares removed from the London Stock Exchange", W_GLZ),
    ("2005-06-28", "day", "SL01", "squeeze_out_threshold", "ordinary", 259950194, None, "", None, "",
     "Red Football Ltd", "", "OW00014", "Red Football reached 98% and compulsorily bought the rest", W_GLZ),
    ("2012-08-10", "day", "SL03", "ipo_new_shares", "A", 8333334, 14.00, "USD", 110250009, "USD",
     "public shareholders", "Manchester United plc", "OW00015",
     "$0.77 per share underwriting discount; value is net proceeds", IPO),
    ("2012-08-10", "day", "SL03", "ipo_selling_shareholder", "A", 8333333, 14.00, "USD", 110249996, "USD",
     "public shareholders", "Red Football LLC (Glazer family)", "OW00013",
     "Net proceeds to the selling shareholder", IPO),
    ("2021-03-11", "day", "SL03", "secondary_offering", "A", 5000000, 19.13, "USD", 95650000, "USD",
     "underwriter", "Avram Glazer Irrevocable Exempt Trust", "OW00013",
     "Class B shares converted to Class A for the sale (Class B fell by 4,292,387)", S2021A),
    ("2021-10-05", "day", "SL03", "secondary_offering", "A", 9500000, 16.98, "USD", 161310000, "USD",
     "underwriter", "Kevin Glazer and Edward S. Glazer family trusts", "OW00013",
     "9,500,000 Class B converted to Class A for the sale", S2021B),
    ("2024-02-20", "day", "SL03", "tender_offer", "A", 13237834, 33.00, "USD", None, "",
     "Trawlers Ltd (Jim Ratcliffe)", "Class A shareholders", "OW00018",
     "Up to 25% of Class A; fully accepted", F20[2024]),
    ("2024-02-20", "day", "SL03", "purchase_from_owner", "B", 27551903, 33.00, "USD", None, "",
     "Trawlers Ltd (Jim Ratcliffe)", "Glazer family (the Sellers)", "OW00013",
     "25.0% of the 110,207,613 Class B shares; count calculated from the percentage and confirmed: "
     "tender + this purchase at $33 + the $200m subscription = the $1,546,061,321 INEOS paid Trawlers",
     F20[2024]),
    ("2024-02-20", "day", "SL03", "share_subscription", "A+B", 6060606, 33.00, "USD", 200000000, "USD",
     "Trawlers Ltd (Jim Ratcliffe)", "Manchester United plc", "OW00018",
     "1,966,899 Class A and 4,093,707 Class B new shares", F20[2025]),
    ("2024-12-18", "day", "SL03", "share_subscription", "A+B", 3030303.03, 33.00, "USD", 100000000, "USD",
     "INEOS (assignee of Trawlers)", "Manchester United plc", "OW00019",
     "983,449.531 Class A and 2,046,853.499 Class B new shares", F20[2025]),
    ("2024-12-18", "day", "SL03", "intra_group_transfer", "A+B", None, None, "", 1546061321, "USD",
     "INEOS", "Trawlers Ltd", "OW00019",
     "Trawlers moved its whole holding to INEOS (both Ratcliffe-controlled)", F20[2025]),
]

# ---------------------------------------------------------------- owner payouts
# date|precision|fiscal_year_id|owner_id|recipient|payer|payout_type|direction|amount_gbp|
# amount_usd|fx_date|needs_review|note|source_url
PAYOUTS = [
    ("2012-06-30", "year", "FY2012", "OW00013", "Glazer-controlled parent of Red Football Shareholder Ltd",
     "Red Football Shareholder Ltd", "dividend", "club_to_owner", 10000000, None, "", True,
     "Only dividend in the unlisted years FY2006-FY2012; the parent at the payment date is not named "
     "in the accounts read", ch(RFSL, "2012-06-30")),
    ("2009-06-30", "year", "FY2009", "OW00014", "Red Football Limited Partnership", "Red Football Shareholder Ltd group",
     "management_fee", "club_to_owner", 2937500, None, "", False, "", ch(RFSL, "2011-06-30")),
    ("2009-06-30", "year", "FY2009", "OW00013", "SLP Partners LLC (Glazer-controlled)", "Red Football Shareholder Ltd group",
     "consultancy_fee", "club_to_owner", 2900000, None, "", False, "", ch(RFSL, "2011-06-30")),
    ("2010-06-30", "year", "FY2010", "OW00014", "Red Football Limited Partnership", "Red Football Shareholder Ltd group",
     "management_fee", "club_to_owner", 3125000, None, "", False, "", ch(RFSL, "2011-06-30")),
    ("2011-06-30", "year", "FY2011", "OW00014", "Red Football Limited Partnership", "Red Football Shareholder Ltd group",
     "management_fee", "club_to_owner", 7200000, None, "", False, "", ch(RFSL, "2011-06-30")),
    ("2012-06-30", "year", "FY2012", "OW00014", "Red Football Limited Partnership", "Red Football Shareholder Ltd group",
     "management_fee", "club_to_owner", 3000000, None, "", False, "", ch(RFSL, "2012-06-30")),
    ("2008-12", "month", "FY2009", "OW00013", "Six Glazer family directors (£1,666,667 each, rounded)",
     "Red Football Shareholder Ltd group", "loan_to_owner", "club_to_owner", 10000000, None, "", False,
     "5.5% interest; interest charged £233,110 (FY2009), £550,000 (FY2010), £550,000 (FY2011), "
     "£457,491 (FY2012)", ch(RFSL, "2010-06-30") + " ; " + ch(RFSL, "2011-06-30")),
    ("2012-04-25", "day", "FY2012", "OW00013", "Six Glazer family directors", "Red Football Shareholder Ltd group",
     "loan_repaid_by_owner", "owner_to_club", 10000000, None, "", False, "", ch(RFSL, "2012-06-30")),
    ("2011-06-30", "year", "FY2011", "OW00013", "Kevin Glazer and immediate family",
     "Red Football Shareholder Ltd group", "bond_interest", "club_to_owner", 379180, None, "", False,
     "Interest on US$106m of the club's 8.375% senior secured notes held by the family",
     ch(RFSL, "2012-06-30")),
    ("2012-06-30", "year", "FY2012", "OW00013", "Kevin Glazer and immediate family",
     "Red Football Shareholder Ltd group", "bond_interest", "club_to_owner", 558484, None, "", False,
     "Interest on US$106m of the club's 8.375% senior secured notes held by the family",
     ch(RFSL, "2012-06-30")),
    ("2012-08-10", "day", "FY2013", "OW00013", "Red Football LLC", "IPO buyers", "share_sale_proceeds",
     "market_to_owner", None, 110249996, "2012-08-10", False, "8,333,333 Class A shares sold in the IPO", IPO),
    ("2021-03-11", "day", "FY2021", "OW00013", "Avram Glazer Irrevocable Exempt Trust", "underwriter",
     "share_sale_proceeds", "market_to_owner", None, 95650000, "2021-03-11", False, "5,000,000 Class A", S2021A),
    ("2021-10-05", "day", "FY2022", "OW00013", "Kevin and Edward S. Glazer family trusts", "underwriter",
     "share_sale_proceeds", "market_to_owner", None, 161310000, "2021-10-05", False, "9,500,000 Class A", S2021B),
    ("2024-02-20", "day", "FY2024", "OW00013", "Glazer family (the Sellers)", "Trawlers Ltd",
     "share_sale_proceeds", "market_to_owner", None, 909212799, "2024-02-20", False,
     "27,551,903 Class B at $33 (calculated; agrees with the $1,546,061,321 transfer total); any "
     "Class A the family tendered is not included", F20[2024]),
]
