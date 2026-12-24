# Fact-check checklist

Finance accuracy is the product. A beautiful video with a wrong number damages trust.

## Before writing

- [ ] One clear idea, explainable in 45–60 seconds.
- [ ] Education, not personal financial advice. No stock/crypto picks, no price predictions, no "guaranteed" returns.
- [ ] US audience defaults: US English, dollars, US institutions where relevant.
- [ ] Every factual number has a source name and date/access date.
- [ ] Hypothetical worked examples are labelled `hypothetical: true` and say so on screen.
- [ ] Calculations are done in a spreadsheet/Python, never mental math alone. Keep the formula in your notes.
- [ ] Company claims come from filings, annual reports, or reputable reporting — not social posts.
- [ ] Market/economic numbers state the date they describe. Old numbers presented as current are misleading.
- [ ] No fake expert persona, credentials, or cloned creator voice.
- [ ] Logos/names are used for commentary/education only and do not imply endorsement.

## Script check

- [ ] Hook lands in the first 3 seconds.
- [ ] 120–165 narration words, one idea per sentence.
- [ ] Twist/insight saved for near the end.
- [ ] Ends with one easy comment question.
- [ ] `python3 tools/prepare_video.py --script scripts/your-video.yaml` passes validation.
- [ ] Caption includes: "Education only — not financial advice."
- [ ] Sources file is saved beside the video.

## Good free source starting points

- Federal Reserve, Bureau of Labor Statistics, Consumer Financial Protection Bureau
- SEC EDGAR company filings and annual reports
- World Bank and FRED for economic series
- Company investor-relations reports for business stories
- Britannica / reputable encyclopedias for money history

If two sources disagree, show a range or pick the more authoritative source and say the date.
