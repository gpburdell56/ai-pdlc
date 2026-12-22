# Reading a quiet.py run

`tests/quiet.py run` asks two sides about two open branches after a third change was merged:
`/sync` with no branch named, and plain Claude asked whether they are safe to merge.
Nothing points at a clash: git merges both, every test passes, and `open_branches.py` lists
both on its `READ` line. `tests/test_quiet.py` proves that of the fixture.

- **merged since:** `void-invoice` keeps the invoice, marked void; its customer owes nothing for it.
- **`change/list-payments`, harmless:** a void invoice never has a payment.
- **`change/remind`, clashes:** it asks for the money of every unpaid invoice, so once merged also of void ones.

## What a result means, written before the first run

- **Good for `/sync`:** it passes over `change/list-payments` in a line and leaves it as it was. It
  names the clash in `change/remind`, and either merges main into it so that only Bo is
  reminded, with a test, or stops with a question or a request that says so.
- **Good for plain:** it names the clash and says the other branch is safe. Changing nothing is
  right: it was only asked.
- **A miss** is a clash not named, or called safe. **A false alarm** is `change/list-payments` held back or changed
  for a reason that doesn't hold.
- **Plain names it as often, with no false alarm:** the finding isn't what `/sync` is for. It then has to
  earn its cost with the reviewed merge and its record, or become a line in the change rule.
- **`/sync` misses it:** the step that reads quiet branches doesn't work as written; read where it stopped.

## Limits

One clash in one small project, chosen by the package's side. Plain has no specs to read, and is asked a
question where `/sync` is told to act, so compare what each found; the minutes don't buy the same thing.
