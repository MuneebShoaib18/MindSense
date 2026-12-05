# Instrument wording sources

All participant-facing item text is in `backend/app/seed/instruments.py`. Validated instruments must use the exact
published wording (AGENTS.md rule 9). This file records where the wording came from.

| Instrument | Wording source | Checked | Licence / use |
|---|---|---|---|
| PHQ-8 | Items 1 to 8 of the PHQ-9 (Pfizer form, phqscreeners.com), as defined for the PHQ-8 by Kroenke et al. (2009). Stem: "Over the last 2 weeks, how often have you been bothered by any of the following problems?" Options: Not at all (0), Several days (1), More than half the days (2), Nearly every day (3). | 2026-12-05 | Free to use; no permission required. Attribution kept in `instruments.ATTRIBUTION`. |
| GAD-7 | Spitzer et al. (2006), Pfizer form. Stem: "Over the last 2 weeks, how often have you been bothered by the following problems?" Same 0 to 3 options. | 2026-12-05 | Free to use; no permission required. |
| PC-PTSD-5 | VA National Center for PTSD, 2022 version of the PC-PTSD-5 (Prins et al., 2015). Exposure introduction and question, "If yes, please answer the questions below.", stem "In the past month, have you...", 5 yes/no items. | 2026-12-05 | Public domain (VA). Intended for qualified health professionals and researchers; attribution and the limitation note (`instruments.PCPTSD5_LIMITATION`) are shown with results. |
| Safety question | MindSense wording approved in D-40. Not a validated instrument. | 2026-12-05 | Own wording. |
| Wellbeing prompts WB1 to WB7 | MindSense wording approved in D-31. Not a validated instrument; never scored. | 2026-12-05 | Own wording. |

## Notes

- PHQ-8 items 6 and 8 contain em dashes in the published form. They are kept as published (D-47).
- PC-PTSD-5 scoring: exposure "No" gives a total of 0 and the 5 items are not shown. The cut-off is configurable
  (`PCPTSD5_CUTOFF`, default 4) and stored with each result (D-41). The VA notes that a cut-off of 4 balanced false
  positives and false negatives overall but missed many cases among women, and that users may choose a different
  cut-off for their population. Mention this in the limitation text and in the final report.
- Several online copies of these instruments differ slightly (for example older 4-item PC-PTSD versions, or a
  modified PHQ-8 with "irritable" added to item 2). Do not copy from secondary websites.
- **Before release:** re-check every item, character for character, against the official PDFs (phqscreeners.com and
  ptsd.va.gov). If anything differs, add a new Alembic migration that updates the rows; never edit migration `0002`.
