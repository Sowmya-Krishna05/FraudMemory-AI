# FraudMemory AI

A payment review assistant by Sowmya Balagam for HackwithHyderabad 4.0. It links synthetic UPI incidents across different recipient aliases and shows why a prior verdict changes the recommendation.

## Run locally

Extract the ZIP first. Install Python 3.10 or newer. No pip packages, Node installation or model download required.

- Windows users can double-click start.bat.
- From a terminal in this folder run `python app.py` (or `python3 app.py`).
- Open http://127.0.0.1:8765 if the browser does not open. Stop with Ctrl+C before changing modes. If port 8765 is occupied, stop the earlier server first.
- Run `python replay.py` for an isolated terminal walkthrough. Press Enter to advance. This uses a temporary local database even if cloud settings exist.
- Run `python -m unittest -v` for the ten automated tests. All remote calls in tests are mocked.

## Required connected demonstration

1. Create a dedicated empty bank at https://ui.hindsight.vectorize.io and obtain your own API key. Check the event handout for the credit offer. Use synthetic examples only.
2. Stop local mode. Open Windows PowerShell in this directory and run `.\hindsight.ps1`. Enter your key privately and the existing bank ID. If script execution is restricted, open PowerShell and run these commands instead.

```powershell
$secret = Read-Host 'Hindsight key' -AsSecureString
$env:HINDSIGHT_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
$env:HINDSIGHT_BANK_ID = Read-Host 'Bank ID'
python app.py
Remove-Item Env:HINDSIGHT_API_KEY
```

On macOS or Linux use Bash, set HINDSIGHT_BANK_ID to your existing bank, then run the following.

```bash
read -rs -p 'Key ' HINDSIGHT_API_KEY
export HINDSIGHT_API_KEY
read -rp 'Bank ID ' HINDSIGHT_BANK_ID
export HINDSIGHT_BANK_ID
python3 app.py
unset HINDSIGHT_API_KEY
```

3. Verify the badge reads Hindsight and the intended bank. Default API host is https://api.hindsight.vectorize.io. Set HINDSIGHT_API_URL only for a trusted alternative server, without a trailing API path. Setting this variable alone enables connected mode for a self-hosted instance. Never put a key into the HTML or commit it.
4. Use the live flow below. Check that the remote bank contains the retained narrative, then confirm the recalled reference matches the UI. Do not present local replay as Hindsight. A connected run on the presenting machine showed one linked case from one retrieved record. The ₹3,900 payment moved from 35 to 90 points because the device and context matched. This is a synthetic example, not a model performance metric.

## Live flow for judges

| Step | Action | Expected result with relevant recall |
|---|---|---|
|1|Select 02 New alias and review|35 baseline with no earlier record|
|2|Select 01 Refund and review, then choose Fraud for this scripted verified example|Reference saved in memory|
|3|Select 02 again and review|35 → 90, same device and context|
|4|Select 03 Grocery and review|0, no shared evidence|
|5|Choose Genuine, reload, review 02 again|Two saved outcomes, only the refund contributes|

For a conflict, review a copy of 02 with a different amount and record Genuine. Replay 02. If both records return, priority becomes 75 and the agent flags disagreement. For another fresh connected run, use a new bank ID. Moving cases.sqlite while stopped resets local records but does not clear a remote bank. Preserve the original ledger for each bank.

## How the agent works

The browser submits a payment to POST /api with action review. Python normalizes it, calculates a baseline and selects candidate cases. In connected mode the service calls POST /v1/default/banks/{bank}/memories/recall. Only returned references resolved in the local SQLite ledger are scored. The agent recommends an action and explains matches. A human records a verified outcome through action retain, which calls POST /v1/default/banks/{bank}/memories before writing locally. Action list reads the ledger. Local mode scans all local records. A remote error does not silently switch to local mode.

Baseline adds 20 for a first payment, 15 for urgency and 15 for amounts of at least ₹25,000. Fraud adds 10 for context alone or 40 for device or recipient plus 15 per additional field. Genuine subtracts 15 for recipient plus another match. Strongest increase and reduction apply once each. Scores are bounded to 0–100. Conflicts always require manual review first. Otherwise escalate at 70, review manually at 30, and perform routine checks below 30.

## Limits and troubleshooting

- Single-user loopback prototype. Synthetic data only. No authentication, encryption at rest, automatic payments, calibrated probabilities or real fraud accuracy claims. The scoring policy is deterministic. Hindsight supplies retrieval in connected mode. No classifier is trained.
- Only analyst verdicts are stored. Exact duplicate cases are rejected. Exact field matching may miss synonyms. Prior verdicts cannot be edited in this prototype.
- An empty remote result can mean indexing delay or missed retrieval. Check the bank, case ID, key permissions and network, then review again. HTTP 401/403 suggests credentials or access issues. After a timeout inspect remote documents before retrying. Cloud and SQLite writes are not atomic. Keep separate project copies for separate accounts.
- The web UI logic was exercised against the HTTP service using a simulated DOM. Visual browser layout and Windows launchers need checking on the presenting machine.

If recall fails, only the baseline appears. Read the diagnostic before retrying. The memory score stays unavailable until recall succeeds.

## Post-review changes

Only structured document_id or metadata.case_id identifiers can supply evidence. Both must agree when present. Text mentions alone are ignored. If the service only returns text references, the score stays at baseline. Confirm the connected example on your own bank before presenting. Earlier live observations refer to the previous version. Conflicting positive and negative adjustments now always route to manual review, even at 75 points.
