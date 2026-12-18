# Reproduce the dataset evidence

Run from the repository root in PowerShell using the existing Python 3.12 environment. These offline tools never write to PostgreSQL. Each command selects a single release. B represents fictional operations. None of the three sources describes Chinar.

- [Manifests](manifests) contain immutable file inventories, checksums, origin, scope, use and restrictions. [Evidence](evidence) contains reviewed aggregate profiles and scenario validation reports. No source rows are included.
- Local raw/A1 and raw/A2 hold unchanged publisher originals and acquisition metadata. Restrict access, especially to Receipt.csv. Local generated holds B CSVs and manifests. Local profiles holds working reports. All three directories are Git-ignored. Keep custom outputs under ignored paths. Never open unknown CSVs as executable spreadsheets.
- Commands create fresh destinations. For a rerun choose another folder. A partial run without a complete manifest has no standing. Keep the release manifest with every file. Do not move rows between releases.

## Public originals

For a **new** checkout with network access, run the following. The downloader accepts only the six pinned files, verifies SHA-256 before copying and refuses an existing destination.

~~~powershell
Set-Location D:\Projects\chinar-hospitality-intelligence
$py = '.\.venv\Scripts\python.exe'
& $py -m scripts.hospitality.acquire A1
& $py -m scripts.hospitality.acquire A2
~~~

If Python cannot reach Mendeley, open [A1 version 2](https://data.mendeley.com/datasets/bfkvybtpj6/2) and [A2 version 1](https://data.mendeley.com/datasets/xv5kp6mxv7/1). Use individual **Download file** links for Receipt.csv, Item_on_receipt.csv, Menu_item.csv, Ingredient.csv and Ing_in_item.csv from A1 and data_preprocessed.csv from A2. Preserve names and bytes. No login was needed during verification. Use these commands instead of the two network calls above.

~~~powershell
& $py -m scripts.hospitality.acquire A1 --from-dir "$HOME\Downloads"
& $py -m scripts.hospitality.acquire A2 --from-dir "$HOME\Downloads"
~~~

Both modes support --out as the parent of the two release folders. Use --raw with that parent when profiling. For this checkout the originals already exist. Start here to recheck raw hashes, calculate profiles and produce fresh public manifests.

~~~powershell
$py = '.\.venv\Scripts\python.exe'
$run = 'data\profiles\' + [guid]::NewGuid().ToString('N')
& $py -m scripts.hospitality.profile A1 --out $run
& $py -m scripts.hospitality.profile A2 --out $run
~~~

The profiler reads UTF-8 with optional BOM as text, preserves string keys, counts blank fields and exact repeated parsed rows beyond the first, and tests candidate keys and joins. Decimal distributions use rank floor((n−1)p) and 1.5 IQR fences. Flags are review prompts. Dates and clock strings are parsed separately. Staff values and row samples are withheld. Profile results never repair input or authorize a mapping.

## Simulated hospitality operations — not Chinar records

This block works on the existing checkout or a fresh one. It writes one manifest per generation and JSON plus console results for validation. Stop on any nonzero exit. Generation itself does not claim validation. A critical error returns 1 and a diagnostic, with no repair. The validator stops at the first critical defect. Rerun after fixing its cause.

~~~powershell
$py = '.\.venv\Scripts\python.exe'
$run = 'data\generated\' + [guid]::NewGuid().ToString('N')
& $py -m scripts.hospitality.simulate small --seed 20261218 --out "$run\small"
& $py -m scripts.hospitality.validate "$run\small" --report "$run\small.json"
& $py -m scripts.hospitality.simulate full --seed 20261218 --start 2024-01-01 --end 2026-01-01 --out "$run\full"
& $py -m scripts.hospitality.validate "$run\full" --report "$run\full.json"
& $py -m scripts.hospitality.simulate full --seed 20261218 --out "$run\repeat"
foreach ($name in 'small','full','repeat') {
    $profile = if ($name -eq 'repeat') { 'full' } else { $name }
    $expected = (Get-Content -Raw "data\manifests\B-$profile.json" | ConvertFrom-Json).files
    foreach ($entry in $expected.PSObject.Properties) {
        $file = Join-Path "$run\$name" $entry.Name
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ne $entry.Value.sha256) {
            throw "Changed file $file"
        }
    }
}
~~~

Default output directories are data/generated/small and data/generated/full. The date interval ends exclusively. The defaults span 28 or 731 days. Change --seed or --start and --end for a separate release. Use the recorded Python version and LF checkout. Compare canonical CSV hashes, excluding the generation timestamp. Code changes to the generator, schema or menu intentionally change release IDs. The validator targets the matching version of these files. Inputs are trusted only after scope, relational, accounting and integrity checks. Hashes establish reproducibility, not authenticity against an attacker who can replace both files and code.

## Scenario design

- Named deterministic random streams handle customers, demand, events and supply. One or three fictional kitchens open daily except 1 May. Coverage records separate closed dates from complete trading days. Unknown dates outside coverage have no value.
- Restaurant arrivals use a rounded, nonnegative Gaussian count with standard deviation 1.22 times the square root of the daily mean. Start at 9 or 26, scale by outlet (0.90, 1.01, 1.12), weekday (0.86 through 1.34), annual cosine (±13%), elapsed days (+0.018% per day) and promotion (18% lift on 10% of open days). Weighted hours favour lunch and dinner. A 2.5% cancellation draw occurs before production.
- About 72% of arrivals use a synthetic customer. Lognormal selection weights, preferred dish and channel and individual basket tendencies generate uneven returns. Guest orders remain anonymous. No segment assignments. Draw one to four dishes with popularity weights, collapse repeated choices to one SKU and allow a second portion. Reject a whole basket if stock or the 650-portion daily capacity is insufficient. Rejection rows count dish requests.
- Bookings use weekday/weekend probabilities of 0.14/0.28 times season, one service per kitchen per day, 4–12 days ahead, within the window only. Expected guests range from 24 to 110. Bookings resolve two days before service with 10% cancellation probability. Cancelled events release their plans before any cost or billing. At service draw approximately 90–110% attendance. One portion per guest of four selected dishes is billed through one order. Transport is a direct charge. Rent accrues daily and labour and utilities follow open-day ticket activity. These are simplified assumptions, with no deposits, split bills, transfers or partial deliveries.
- The [menu](../scripts/hospitality/menu.py) specifies eight food families with six inputs per dish. Source price assumptions use INR per kg or litre. Multiply by 100 to get milli-paise per g or mL. One portion per recipe. The initial price is the next multiple of INR 5 above ingredient cost divided by 0.32 with a floor of INR 55. Increase by INR 5 every 365 elapsed days. Discounts of 0%, 5% or 10% apply proportionally with exact paise. Fictional 5% tax rounds half up per line. 1.8% of ordinary lines draw a full or half tax-exclusive credit posted at 23:30.
- Opening stock covers three packs. Pack size is four portions of the corresponding input with a 20-unit floor. Dry goods have 60-day life, others seven. First-expiring lots are issued first. Evening purchasing targets one safety pack plus twice ordinary mean daily use over up to 28 elapsed days including today, plus tomorrow's confirmed event at 110% attendance rounded down plus one spare portion. Subtract usable stock and round the shortfall up to packs. Next-day delivery at 06:00 precedes expiry disposal at 06:05. Price variation is ±4 percentage points around base plus one point per 120 days. No lookahead at realised demand.
- Each line can produce one spare portion with probability 0.035 if stock permits. Unserved portions close as surplus. Separate evening draws for spoilage, damage, preparation loss and shrinkage occur at probability 0.29 per reason per outlet, bounded by stock. The first three use raw waste movements. Shrinkage has its own adjustment detail. A refund never changes quantities.

See the [inspection and gate report](../docs/PHASE_02_REPORT.md), [dictionary](../docs/DATA_DICTIONARY.md) and [forecasting controls](../docs/ML_STRATEGY.md).
