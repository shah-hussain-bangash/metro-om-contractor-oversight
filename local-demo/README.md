# Run Metro O&M locally

Extract the ZIP and open its top-level folder in a terminal or in Visual Studio Code. Use Python 3.11 or later. The app uses the Python standard library.

```sh
python local-demo/app.py
```

Open [the local dashboard](http://127.0.0.1:8000/). If the port is already in use, run `python local-demo/app.py --port 8765` and open the address printed in the terminal.

## Try the workflow

1. Select **Scan overdue**. The demo starts with one overdue assignment. The first scan reports **1 incident escalated**. The second reports **No new escalations**, and the escalated count stays at one.
2. Report a fault, then assign it and acknowledge it using the actions on the incident card.
3. Submit repair notes. Return the repair with a reason, submit revised notes, then approve the new revision.
4. Open **Audit trail** and verify the events. Both repair revisions remain visible on the card.

The demo uses synthetic data, a simulated clock and fixed role identities. It keeps state in memory and resets on restart. It runs on the same computer as your browser. Use the [Microsoft tenant validation guide](../docs/TENANT-VALIDATION.md) when preparing a live deployment.

Run the project checks from the same folder with `python scripts/preflight.py`.
