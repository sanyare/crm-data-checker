# CRM Data Checker

Checks a customer list (a CRM export) for five kinds of data error: completeness, accuracy, timeliness, uniqueness and validity.
It writes a dashboard ranked by the open sales dollars affected, and a fix list sorted by the owner of each record.

**All data is invented.** It models a fintech that sells funds through financial advisors. No real company or person is in it.

## Result
On 10,000 sample records with 1,200 planted errors, in data it had not seen: **92.1% caught (1,105), 10 false alarms.**
Five more unseen sets: 91.9% to 93.2%. Checking only for empty cells and repeated emails catches 19%.

## What it misses, and why
- The same person after changing firm, email and phone. It could be someone else with that name.
- A sales amount with one wrong digit that still looks normal.
- An old deal whose activity date was reset by a bulk import.

## Limits
The errors were planted by make_data.py, so a real CRM would give a different number. It has not been run on real Salesforce data.

## Run it
    python3 make_data.py 2026 unseen     # make the sample data
    python3 check.py unseen              # writes dashboard.html and fix_list.csv
    python3 score.py unseen              # compare with the answer key

Built with Claude. Python standard library only.
