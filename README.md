# Email Harvest Starter (Batch-ready)

This is a minimal, production-ready scaffolding to harvest departmental emails for a list of companies.

## TL;DR
1. Put your deduped companies in `data/companies_unique.csv` with a single `Company` column (already created for you).
2. (Optional) Put any pre-found emails in `data/seed_emails.csv` with columns: Company, Domain, Department, Contact Person, Email, Status, Confidence (already created for you if your Excel existed).
3. Copy `.env.example` to `.env` and set Google CSE or SerpAPI keys.
4. Run:
```bash
pip install -r requirements.txt
python main.py --batch-size 100
```

Outputs a continuously updated `out/final.csv` with columns:
`Company,Domain,Department,Contact Person,Email,Status,Confidence`

## Notes
- Respects robots.txt for target pages (best-effort).
- Avoids SMTP VRFY; uses MX lookups for validation.
- Filters to official/parent domains when selecting emails.
- Prioritizes departments: Marketing > PR/Media > General > HR > Editorial > Staff.
