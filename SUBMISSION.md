# LIFELINE submission handoff

The submission branch is [Saad](https://github.com/Asjad-Naqvi/ALgo-Project/tree/Saad). It contains Ali's work through `main`, Sameer's C/D/E branch, Saad's G/H/I branch, and the final report and evidence. The academic report is [report.pdf](report.pdf).

## Reproduce from a clean checkout

Extract the course release into `archive/` with `cases.csv` directly inside it. The master CSVs are supplied by the course and stay outside the submission archive. The published release version and digest are in [the data guide](data/MASTER_DATA.md) and the [proposal changes](PROPOSAL_CHANGES.md).

```bash
python3 -m pip install openpyxl
(cd archive && sha256sum -c CHECKSUMS.txt)
python3 -m unittest discover -s tests
python3 -m src archive 1-01 --mode both
python3 -m reporting.campaign_evidence archive --output /tmp/lifeline-campaign.csv
cmp results/analysis/campaign.csv /tmp/lifeline-campaign.csv
```

The checked campaign covers `1-01`, `1-08`, `1-21`, `1-41` and `1-47`. Verify seven days in both modes, HQ starts, route and cable objective agreement, and no load on Day 7. For the demo, run `python3 -m src archive 1-47 --mode both`. Day 5 shows the inventory trap and Day 7 shows the evacuation rule. The [final charts and statistics](results/analysis) can be regenerated with the [reporting instructions](reporting/README.md).

## Package the checked commit

The ZIP name follows `members.txt`, which lists Section B. The Iteration 1 proposal lists Section A, so use the course roster to confirm the section before uploading.

```bash
git archive --format=zip --prefix=23I-2648-B_23I-2521-B_23I-6050-B/ --output=../23I-2648-B_23I-2521-B_23I-6050-B.zip Saad
python3 -m zipfile -t ../23I-2648-B_23I-2521-B_23I-6050-B.zip
```

The ZIP includes the report, proposal, proposal-change note, source, tests, prediction log, consolidated official measurements, charts and campaign evidence. The C/D/E timing series use two master prefixes. The A/B/F series use one Tier L master case. See the data section of the report for these sampling limits.

The existing team GitHub repository is publicly readable. The course requires a private repository with the roll-number name and staff collaborator access. Those repository settings need to be confirmed by the repository owner before classroom submission.
