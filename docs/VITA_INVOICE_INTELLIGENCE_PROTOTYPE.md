# VITA Invoice Intelligence — local prototype

## Run

Requires Python 3.12 and the repository dependencies.

```bash
pip install -r requirements.txt
python vita_invoice_intelligence_app.py
```

Open **http://127.0.0.1:8766**. The server binds to loopback only; it is not a public website.

## Current behavior

- Parses UBL Invoice XML using Python's standard XML parser.
- Rejects malformed XML, non-Invoice documents, DOCTYPE/ENTITY declarations, and files over 2 MB.
- Extracts customer name, invoice ID/date, period, payable amount/currency, invoice lines, recognized active-energy consumption, and reactive line candidates.
- Converts MWh to kWh; never assumes an unknown/missing unit is kWh.
- Does not use the largest invoice quantity as a fallback.
- Uses the existing `SolarEngine.calculate_ges()` only when consumption, period duration, and usable roof area are available.
- Generates the existing VITA preliminary feasibility report for the solar estimate.
- Keeps savings/payback and CO2 omitted unless their required explicit inputs are supplied to the engine. This prototype does not collect those inputs.
- Does not size BESS, determine incentive eligibility, or calculate product-level CBAM/SKDM benefit.
- Manual entry is labeled as user-supplied data, not invoice extraction.

## Privacy and limitations

The prototype runs on `127.0.0.1`; uploaded XML is processed in memory by the local Python process and is not transmitted by this application. Do not expose this development server to the public internet. The browser, operating system, and other installed software remain outside this application's privacy guarantee.

UBL invoice descriptions vary by supplier. The current line classifier is intentionally conservative and may leave unfamiliar descriptions unclassified. Review the extracted line evidence against the original invoice before using it in a customer report. This is a technical prototype, not a production service or a certified engineering/financial/compliance assessment.


## Windows 11 desktop installer

The Windows packaging workflow builds a standalone `VITA.exe` and wraps it in `VITA-Setup.exe` using Inno Setup.

- Run the installer and optionally create a desktop shortcut.
- The application starts the existing local HTTP handler on `127.0.0.1:8766` and opens the default browser.
- A small VITA control window remains available to reopen the browser or stop the local server cleanly.
- The application and invoice processing remain local to the computer; this is not a hosted or network-accessible service.
- The Windows installer is published as the `VITA-Windows-11-Installer` artifact of the successful GitHub Actions run (artifact retention: 14 days).

This is an initial packaging build. It must still be installed and exercised on a clean Windows 11 machine before being treated as a verified customer release. Windows may display a SmartScreen warning because the installer is not yet code-signed.
