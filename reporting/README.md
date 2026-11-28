# Rebuild the final report

The [final PDF](../report.pdf) uses the frozen [combined timing CSV](../results/results.csv) and the checked [campaign export](../results/analysis/campaign.csv). The [growth table](../results/analysis/growth_fits.csv) contains 41 fitted series and one series with too few completed points. The [DNF projections](../results/analysis/dnf_projections.csv) extrapolate the four capped scheduling points from the last completed size using subset counts.

Run from the repository root with Python 3.12 and the extracted `master_release_v1` CSVs in `../dataset`. The terminal transcript renderer uses the DejaVu Sans Mono font.

```bash
python3 -m pip install matplotlib scipy reportlab pillow
(cd ../dataset && sha256sum -c CHECKSUMS.txt)
python3 -m benchmarks.consolidate_results
python3 -m reporting.campaign_evidence ../dataset
python3 -m reporting.capture_demo ../dataset
python3 -m reporting.analyze
python3 -m reporting.report
```

The charts show medians and half-IQR bars. The edit memory panel uses peak Python allocation beyond the prepared input. Growth fits use at least five completed sizes, descriptive t intervals, log-scale R², and signed endpoint growth error against a complexity proxy.

The final A/B/F measurements use seed-1 case `1-41`. Sameer's C/D/E measurements use the official prefixes at `83aa7cd`. They are distinct from the later pooled experiment plan. G/H/I uses sampled prefixes and consecutive pools. The C/D/E windows reference supports up to 18 windows. The main [checked campaign export](../results/analysis/campaign.csv) covers five cases in both modes. The full-details [team exporter output](../results/results_sameer_master_campaign.csv) also uses the integrated HQ-start engine.

The final report and validation were completed November 29, 2026. The November 28 Git date represents the team's scheduled Day 7 milestone.
