# billing

Monthly billing for a small subscription business. Data is kept as JSON files in one folder.

    python3 -m billing --data data add-plan basic 10.00
    python3 -m billing --data data add-customer "Ada Byron" ada@example.com DE basic --phone +49301234
    python3 -m billing --data data invoice 2026-06

`python3 -m billing --help` lists the commands; each is a file in `billing/commands/`.
Emails aren't sent from here: they are added to `outbox.json`, which another program sends.

Run the tests with `python3 -m unittest`.
