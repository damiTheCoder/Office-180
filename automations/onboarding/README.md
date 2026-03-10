# Onboarding Automation

This lightweight automation generates a complete onboarding document pack for a new employee from reusable markdown templates.

## Folder structure

- `automations/onboarding/` → script + this README
- `templates/onboarding/` → reusable markdown templates
- `hr/onboarding/employees/` → generated employee onboarding folders
- `hr/onboarding/tracker/` → master onboarding tracker CSV

## Run

From the repository root:

```bash
python3 automations/onboarding/generate_onboarding.py \
  --full-name "Jane Doe" \
  --role "Product Analyst" \
  --department "Product" \
  --start-date "2026-04-06" \
  --work-email "jane.doe@company.com" \
  --manager-name "Alex Rivera" \
  --employment-type "Full-time" \
  --location "New York"
```

## Output

Running the command creates:

1. Employee folder named `YYYY-MM-DD_full-name-slug`
2. Six markdown onboarding files
3. A new row in `hr/onboarding/tracker/onboarding-tracker.csv`

## Notes

- Keep templates simple and edit them as your process evolves.
- If the employee folder already exists, the script stops to avoid accidental overwrite.
