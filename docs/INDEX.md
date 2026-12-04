# INDEX — where to read

Never read `SPEC.md` or `EXECUTION_PLAN.md` in full. Look up the section here and read only that line range (use your file-read tool's line-range option). Each stage in `EXECUTION_PLAN.md` lists the `SPEC.md` sections it needs. If a range looks wrong, the files changed: regenerate this index with `python tools/make_index.py`.

## SPEC.md

| Section | Lines |
|---|---|
| 1. Project Overview | 11-47 |
| - 1.1 Objective | 13-22 |
| - 1.2 Guiding Principle | 23-35 |
| - 1.3 Historical Coverage | 36-47 |
| 2. Core Data Domains | 48-431 |
| - 2.1 Domain One: Playing Time | 62-92 |
| - 2.2 Domain Two: Game Performance | 93-153 |
| - 2.3 Domain Three: Titles Won | 154-208 |
| - 2.4 Domain Four: International Career | 209-279 |
| - 2.5 Domain Five: Manchester United Academy Graduate | 280-315 |
| - 2.6 Domain Six: Historical Notes and Notable Events | 316-360 |
| - 2.7 Domain Seven: Club Captaincy | 361-431 |
| 3. Player Identity and Metadata | 432-483 |
| - Identity Resolution | 463-483 |
| 4. Statistical Grain and Dataset Structure | 484-543 |
| - 4.1 Required Published Datasets | 500-530 |
| - 4.2 Data Grain Rules | 531-543 |
| 5. Data Sources and Source Strategy | 544-646 |
| - 5.1 Transfermarkt | 554-568 |
| - 5.2 StretfordEnd.co.uk | 569-580 |
| - 5.3 MUFCInfo.com | 581-592 |
| - 5.4 Existing Project Data | 593-602 |
| - 5.5 Captaincy Source Reconnaissance | 603-612 |
| - 5.6 Source Access and Collection | 613-625 |
| - 5.7 Source Reconnaissance | 626-646 |
| 6. Raw Data, Normalization, and Provenance | 647-723 |
| - 6.1 Raw Data | 651-667 |
| - 6.2 Normalized Data | 668-683 |
| - 6.3 Reconciled Data | 684-695 |
| - 6.4 Derived Data | 696-703 |
| - 6.5 Provenance Fields | 704-723 |
| 7. Missing Values and Statistical Interpretation | 724-752 |
| - Rules | 739-752 |
| 8. Normalization and Calculation Rules | 753-836 |
| - 8.1 Competition Normalization | 755-769 |
| - 8.2 Minutes | 770-783 |
| - 8.3 Starts and Substitute Appearances | 784-797 |
| - 8.4 Red Cards | 798-807 |
| - 8.5 Percentages and Rates | 808-820 |
| - 8.6 Career Aggregates | 821-828 |
| - 8.7 Era-Specific Metrics | 829-836 |
| 9. Source Reconciliation and Conflict Resolution | 837-872 |
| - Resolution Principles | 854-872 |
| 10. Historical Completeness and Validation | 873-976 |
| - 10.1 Player Coverage | 877-889 |
| - 10.2 Statistical Validation | 890-909 |
| - 10.3 Captaincy Validation | 910-928 |
| - 10.4 Benchmark Validation | 929-951 |
| - 10.5 Historical Event Validation | 952-957 |
| - 10.6 Quality Reporting | 958-976 |
| 11. Software Architecture and Reproducibility | 977-1052 |
| - 11.1 Python and Data Models | 997-1004 |
| - 11.2 Browser Automation | 1005-1022 |
| - 11.3 Local Project State | 1023-1036 |
| - 11.4 Reproducibility | 1037-1052 |
| 12. Development and Execution Boundaries | 1053-1100 |
| - Required Development Principles | 1059-1071 |
| - Recommended Development Sequence | 1072-1100 |
| 13. Publication and Open-Source Requirements | 1101-1142 |
| - Expected Deliverables | 1105-1120 |
| - Documentation Requirements | 1121-1142 |
| 14. Risks and Mitigations | 1143-1194 |
| - 14.1 Incomplete Historical Records | 1145-1150 |
| - 14.2 Conflicting Sources | 1151-1156 |
| - 14.3 Website Access Restrictions | 1157-1162 |
| - 14.4 Identity Ambiguity | 1163-1168 |
| - 14.5 Misleading Cross-Era Comparisons | 1169-1174 |
| - 14.6 Incorrect Title Associations | 1175-1180 |
| - 14.7 Excessive Agent Scope | 1181-1186 |
| - 14.8 Unverified Narrative Claims | 1187-1194 |
| 15. Definition of Project Success | 1195-1219 |
| 16. Final Scope Statement | 1220-1238 |

## EXECUTION_PLAN.md

| Section | Lines |
|---|---|
| 1. Purpose | 13-24 |
| 2. Controlling Documents | 25-42 |
| 3. Mandatory Agent Operating Rules | 43-139 |
| - Rule 1: One stage at a time | 47-52 |
| - Rule 2: Inspect before changing | 53-60 |
| - Rule 3: Define the boundaries | 61-74 |
| - Rule 4: Preserve existing work | 75-82 |
| - Rule 5: No silent scope expansion | 83-88 |
| - Rule 6: Do not fabricate data | 89-94 |
| - Rule 7: Respect source access restrictions | 95-105 |
| - Rule 8: Test before claiming success | 106-118 |
| - Rule 9: Stop at the stage boundary | 119-129 |
| - Rule 10: Keep work auditable | 130-139 |
| 4. Stage Execution Protocol | 140-160 |
| 5. Project Stage Sequence | 161-189 |
| 6. Stage Specifications | 190-867 |
| - Stage 0 — Project Inventory and Readiness | 192-239 |
| - Stage 1 — Schema and Data Dictionary | 240-300 |
| - Stage 2 — Source Reconnaissance | 301-345 |
| - Stage 3 — Canonical Player Inventory | 346-384 |
| - Stage 4 — Identity Resolution | 385-421 |
| - Stage 5 — Representative End-to-End Pilot | 422-464 |
| - Stage 6 — Transfermarkt Adapter | 465-502 |
| - Stage 7 — StretfordEnd Adapter | 503-521 |
| - Stage 8 — MUFCInfo Adapter | 522-540 |
| - Stage 9 — Reconciliation and Normalization | 541-582 |
| - Stage 10 — Playing-Time and Performance Aggregation | 583-625 |
| - Stage 11 — Titles, Finals, and Honors | 626-657 |
| - Stage 12 — International Career | 658-697 |
| - Stage 13 — Academy Classification | 698-726 |
| - Stage 14 — Historical Notes | 727-761 |
| - Stage 15 — Quality Assurance and Historical Validation | 762-799 |
| - Stage 16 — Publication Preparation | 800-835 |
| - Stage 17 — Final Release Review | 836-867 |
| 7. Project State Management | 868-918 |
| - Allowed Stage Statuses | 887-902 |
| - State Update Requirements | 903-918 |
| 8. Standard Stage Completion Report | 919-966 |
| - Stage | 923-926 |
| - Objective | 927-930 |
| - Results | 931-934 |
| - Files Changed | 935-938 |
| - Tests and Validation | 939-942 |
| - Coverage | 943-946 |
| - Unresolved Issues | 947-950 |
| - Acceptance Criteria | 951-954 |
| - Project State | 955-958 |
| - Recommendation | 959-966 |
| 9. Standard Task Prompt | 967-990 |
| 10. Recovery and Failure Handling | 991-1010 |
| 11. Definition of Execution Success | 1011-1025 |
