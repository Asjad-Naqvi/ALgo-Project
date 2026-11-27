# Day 6 report draft

The working draft is [report_draft.pdf](../report_draft.pdf). Its inputs are the frozen [combined timing CSV](../results/results.csv) and the checked [campaign export](../results/day6/campaign.csv). The [growth table](../results/day6/growth_fits.csv) contains 41 fitted series and one series with too few completed points. The [DNF projections](../results/day6/dnf_projections.csv) extrapolate the four capped scheduling sizes from the last completed size using subset counts.

Run from the repository root with Python 3.12 and the extracted `master_release_v1` CSVs in `../dataset`. Before regenerating campaign evidence, run the course checksum manifest in the dataset directory.

```bash
python3 -m pip install matplotlib scipy reportlab
(cd ../dataset && sha256sum -c CHECKSUMS.txt)
python3 -m reporting.campaign_evidence ../dataset
python3 -m reporting.analyze
python3 -m reporting.draft
```

The generated charts in `results/day6` show the median and half-IQR bars on logarithmic axes, with one panel for edit-script memory. Growth models use at least five completed sizes and report descriptive t intervals, log-scale R² and signed endpoint growth error against the recorded theoretical proxy. The fit quality reflects this sample and does not establish a worst-case complexity bound.

The Day 6 campaign uses the current HQ-start engine. The earlier export at `79b76d5` used a rolling origin. The checked export reruns five full cases and verifies each mode-day. Current modes share the count and value schedulers. An independent exhaustive scheduling reference checks available window sets through 18 windows.

Ali's A/B/F timings remain synthetic. Sameer's official prefix measurements are the version at `83aa7cd`. A later team branch records additional sample IDs and a pooled experiment plan. It provides no corresponding completed timing CSV. Saad's official timings use sampled prefixes and consecutive pools. The draft identifies these scopes so they remain visible during integration.

The Day 6 milestone date follows the team's November 22–28 schedule. This draft and the campaign recheck were produced on November 29, 2026.
