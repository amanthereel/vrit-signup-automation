# Signup Automation: Authorized Partner

Automates the full agency signup at https://authorized-partner.vercel.app/ with no manual input, including the email verification code.

## Flow covered
1. Accept the terms
2. Set up the account (personal details)
3. Verify the email with the 6-digit code
4. Agency details
5. Professional experience
6. Verification and preferences (with two document uploads), then submit

## Environment

| Item | Version used |
|---|---|
| OS | Windows |
| Language | Python 3.12 |
| Framework | Selenium 4.55.0 |
| Browser | Chrome 159.0.8154.113 |
| Driver | ChromeDriver 159.0.8154.112 (managed automatically by Selenium Manager) |

## Prerequisites
- Python 3.12, Google Chrome and an internet connection

## How to run (PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python signup_automation_script.py
```

On macOS or Linux, activate with `source .venv/bin/activate` (not tested there).

The log ends with `PASS: signup completed`. On failure it logs `FAIL`, returns exit code 1, and saves `failure.png` and `failure.html`. Screenshots are saved in `output/`.

## Test data and accounts
No existing account or credentials are needed. Each run creates new data:

- **Email:** a temporary inbox from the Guerrilla Mail API, used to read the verification code
- **Password and phone number:** randomly generated
- **Name:** Test Candidate, with a randomly suffixed agency name
- **Documents:** two PNG screenshots created during the run

Temporary inboxes are not private, so use this only with test data.

## Limitations
- Covers the successful signup path only, with no negative or validation tests
- Depends on the live site and on Guerrilla Mail being available
- Locators depend on the current page labels and field names
