# FraudMemory AI

**FraudMemory AI links UPI payments across recipient aliases and shows reviewers why a previous case changes the review priority.**

HackwithHyderabad 4.0 · Hindsight agent memory · Python · SQLite · HTML, CSS and JavaScript

A reviewer sees a ₹3,900 payment to `parcelcare@demo`. An earlier verified fraud case involved ₹4,800 and a different recipient, `helpdesk@demo`. The two payments share device **DX-184** and the same **courier refund** story. That evidence raises the review priority from **35 to 90 points**. The analyst makes the final decision.

## Watch the demo

[![Watch FraudMemory AI on YouTube](https://img.youtube.com/vi/0gnHeYWeYVs/hqdefault.jpg)](https://youtu.be/0gnHeYWeYVs)

**[What If AI Could Remember Scams? | FraudMemory AI Powered by Hindsight](https://youtu.be/0gnHeYWeYVs)**

[01:41 Baseline review](https://youtu.be/0gnHeYWeYVs?t=101) · [02:13 Save a verified case](https://youtu.be/0gnHeYWeYVs?t=133) · [02:44 See the score rise from 35 to 90](https://youtu.be/0gnHeYWeYVs?t=164) · [03:30 Check an unrelated payment](https://youtu.be/0gnHeYWeYVs?t=210)

## What changed when the agent remembered?

After we saved the refund and grocery outcomes, Hindsight returned both cases for the new alias. Only the refund matched the current payment. The unrelated grocery purchase added no points.

| Synthetic payment | Baseline | With memory | Recommendation |
|---|---:|---:|---|
| ₹3,900 refund under a new alias | 35 | **90** | Escalate |
| ₹720 grocery purchase | 0 | **0** | Routine review |

![Connected payment review showing 35 baseline points, 90 with memory and one linked case out of two retrieved](docs/refund.webp)

**Why 90?** A first payment adds 20 points and reported urgency adds 15. The earlier fraud case contributes 40 for the device and another 15 for matching context. A score of 90 means the case warrants escalation. It does not mean a 90% probability of fraud. The app cannot authorize payments.

<details>
<summary>See why the grocery payment stayed at zero</summary>

The grocery payment used device GM-902, a different recipient and a different context. The one case available at that stage of the demo shared none of those fields.

![Grocery review showing zero points and no linked evidence](docs/grocery.webp)

</details>

## Run the project

Use Python 3.10 or newer. The application uses only the Python standard library and a browser. Download and extract the repository ZIP, or clone it with Git.

```bash
git clone https://github.com/Sowmya-Krishna05/FraudMemory-AI.git
cd FraudMemory-AI
```

### Try it locally without a key

Run `python app.py` or double-click `start.bat` on Windows. On macOS or Linux, use `python3 app.py`. Open [the review dashboard](http://127.0.0.1:8765) and check that the badge says **Local**. Local mode compares the payment against the local ledger. For an isolated console walkthrough, run `python replay.py`.

### Run the connected Hindsight demo

1. Stop any previous server with **Ctrl+C**. Create an empty bank in [Hindsight Cloud](https://ui.hindsight.vectorize.io/) and obtain an API key.
2. In Windows PowerShell, run the launcher below. Enter the key at the masked prompt, then enter the bank ID. Keep the key out of source files, screenshots and recordings.

```powershell
.\hindsight.ps1
```

<details>
<summary>Alternative launch commands for PowerShell and Bash</summary>

PowerShell, if local scripts are restricted

```powershell
$secret = Read-Host 'Hindsight key' -AsSecureString
try {
    $env:HINDSIGHT_API_KEY = [System.Net.NetworkCredential]::new('', $secret).Password
    $env:HINDSIGHT_BANK_ID = Read-Host 'Bank ID'
    python app.py
} finally {
    Remove-Item Env:HINDSIGHT_API_KEY, Env:HINDSIGHT_BANK_ID -ErrorAction SilentlyContinue
}
```

Bash on macOS or Linux

```bash
(
  read -rs -p 'Hindsight key ' HINDSIGHT_API_KEY
  echo
  read -rp 'Bank ID ' HINDSIGHT_BANK_ID
  export HINDSIGHT_API_KEY HINDSIGHT_BANK_ID
  python3 app.py
)
```

</details>

3. Check that the dashboard shows **Hindsight** and the intended bank ID. The default host is `https://api.hindsight.vectorize.io`. Set `HINDSIGHT_API_URL` only for a trusted alternative server.
4. Follow the steps below. Use synthetic data throughout.

## Reproduce the demo

Start with a fresh project copy and an empty Hindsight bank. Keep the original database with its matching bank so earlier runs remain reproducible.

| Step | Action | What to look for |
|---|---|---|
| 1 | Select **02 · New alias** and click **Review payment**. | An empty history gives 35 points. |
| 2 | Select **01 · Refund**, review it and click **Fraud** for this scripted, verified example. | A saved reference appears in Case memory. Check the same reference in Hindsight. |
| 3 | Review **02 · New alias** again without changing any fields. | When the refund is recalled, the score reaches 90. Compare the reference with step 2. |
| 4 | Review **03 · Grocery** and record **Genuine** for this example. | The grocery payment stays at zero. Two verdicts are now saved. |
| 5 | Refresh and review **02 · New alias** again. | Only the refund contributes to the score, even when both records return. |

For a conflict example, change the amount on **02** to ₹200, review it and record **Genuine**. Restore the original **02** preset. If both opposing records return, the score is 75 and **Manual review** takes precedence over escalation.

## How memory affects a decision

```mermaid
flowchart TD
    A[Payment details] --> B[Calculate baseline]
    A --> C[Recall candidates from Hindsight]
    C --> D[Verify structured case IDs against SQLite]
    D --> E[Compare device, recipient and context]
    B --> F[Explain priority and recommend action]
    E --> F
    F --> G[Analyst independently verifies outcome]
    G --> H[Retain narrative and case ID in Hindsight]
    H --> I[Save structured verdict in SQLite]
```

- **Retain.** The analyst labels a resolved case. The service assigns a reference, retains a narrative in Hindsight and saves the structured verdict locally after a successful response. Reviewing a payment alone creates no verdict.
- **Recall.** The service accepts a structured `document_id` or `metadata.case_id`. If both appear, they must agree. A reference mentioned only in prose cannot affect the score. Multiple facts about one case count once.
- **Compare.** The app checks normalized fields against the ledger. New verified cases change the evidence available to future reviews. The scoring rules stay fixed.

### Scoring rules

| Evidence | Adjustment |
|---|---|
| First payment, reported urgency, amount ≥ ₹25,000 | +20, +15, +15 respectively |
| Fraud case with only matching context | +10 |
| Fraud case with matching device or recipient | +40, then +15 for each additional matching field |
| Genuine case with matching recipient and at least one other field | −15 |

Only the strongest increase and strongest reduction apply. Scores stay between 0 and 100. Opposing adjustments always trigger manual review. Otherwise, 0–29 means routine review, 30–69 means manual review and 70–100 means escalation.

## Verification

```bash
python -m unittest -v
```

**10 automated tests passed** in the reviewed build. The tests use temporary databases and mock remote services. The connected screenshots above document a separate run with Hindsight.

A Band Desktop review with Codex surfaced two problems. A case reference in free text could affect the score, and conflicting evidence could produce contradictory instructions. The revised build checks structured identifiers and selects one recommendation for both the dashboard and console. Regression tests cover both changes.

## Demo scope and troubleshooting

This single-user prototype runs on the local machine. Use synthetic records only. The examples demonstrate review behavior, and real-world detection accuracy has not been measured.

- **No match after saving?** Check the bank ID, allow time for indexing and keep the original local ledger with the same project folder. A fresh clone starts with an empty ledger. Exact field matching can miss paraphrased contexts.
- **Recall unavailable?** The dashboard shows the baseline and a diagnostic. Retry after checking the connection and key permissions.
- **Save timed out?** Check the remote bank before retrying. The cloud and local writes can finish independently.

## Sharing the project

Keep each local `cases.sqlite` database, JSON export and API key private. A fresh checkout creates its own ledger when the application runs. The screenshots in `docs/` use synthetic data.

## Project files

| File | Purpose |
|---|---|
| [app.py](app.py) | HTTP server, Hindsight integration, SQLite and scoring |
| [index.html](index.html) | Payment review dashboard and case export |
| [hindsight.ps1](hindsight.ps1) / [start.bat](start.bat) | Windows launchers |
| [replay.py](replay.py) | Isolated local walkthrough |
| [test_app.py](test_app.py) | Automated tests |

Built by Sowmya Balagam and team for HackwithHyderabad 4.0.

[Hindsight source](https://github.com/vectorize-io/hindsight) · [Hindsight documentation](https://hindsight.vectorize.io/) · [Agent memory overview](https://vectorize.io/what-is-agent-memory)
