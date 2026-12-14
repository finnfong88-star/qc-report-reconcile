# QC Report Reconcile

An early prototype that compares two inspection-report CSVs by batch ID. It
reports missing batches and field differences even when summary totals agree.
It runs locally with Python 3.10+ and uses only the standard library.

## Run the synthetic demo

```sh
python reconcile.py examples/inspection.csv examples/dashboard.csv
python -m unittest -v
```

Both files contain 2 batches, 100 inspected pieces and 8 defects. The demo
deliberately shifts one defect from batch 0001 to 0002 and changes the workshop
on batch 0002. The report finds **2 changed batches and 3 field differences**,
with the original CSV line number on each side. All example rows are fictional.

## Input and output

Required CSV columns: `batch_id,workshop,inspected_qty,defect_qty,result`.
Use UTF-8 (with or without BOM), one row per unique batch ID, and comparable
datasets covering the same period and inspection scope. IDs are compared as
text, preserving leading zeros. Blank quantities and duplicate IDs are errors,
not zero counts or merged batches. Compare fields only; the tool does not
recalculate inspection decisions or write back to either input.

JSON goes to standard output. Exit codes: **0** for a match, **1** for
differences (expected for the demo), and **2** for an input error.
