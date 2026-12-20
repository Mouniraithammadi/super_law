# Legal Directory Data Pipelines

Two Python workflows collect lawyer listings, parse profile pages, and optionally look for published contact information. The Boston and New York workflows use different intermediate files.

## Boston profile pipeline

| Stage | Script | Output |
| --- | --- | --- |
| Discover profiles | [step1_scrape_lawyers.py](step1_scrape_lawyers.py) | `boston_lawyers_urls.jsonl` |
| Prepare the URL list | [prepare_urls_to_step_2.py](prepare_urls_to_step_2.py) | `data_boston.json` |
| Parse profiles | [step2_scrape_profiles.py](step2_scrape_profiles.py) | `lawyers_profiles_boston.jsonl` |
| Optional contact enrichment | [step3_get_emails.py](step3_get_emails.py) | `lawyers_emails_boston.jsonl` |

The preparation step converts line-delimited records to a JSON document. Do not pass the original JSONL file directly to a reader expecting a single JSON value.

## New York Justia pipeline

[step1_justia_scrape.py](step1_justia_scrape.py) starts from the New York business-law directory and writes `justia_lawyers.jsonl`. [step2_justia.py](step2_justia.py) reads that file and writes `justia_lawyers_with_emails.jsonl`.

**Back up the first-stage output before running it again.** The Justia collector removes an existing `justia_lawyers.jsonl` when starting a fresh run.

## Development and validation

Create a fresh virtual environment and review [requirments.txt](requirments.txt). Supply your own settings through private environment variables. Avoid reusing a checked-in virtual environment or credentials.

Start with saved HTML and a few permitted records. Check that each profile URL identifies the expected person and that missing fields remain empty. Compare unique URLs before and after enrichment to catch dropped or duplicated profiles. Keep contact details out of public fixtures and logs.

## Measure coverage

Use the source profile URL to compare stages. Record the total number of input rows, distinct URLs, successfully parsed profiles and failed pages separately. An empty optional field is different from a profile that never loaded.

---

**Topics** · [python](https://github.com/topics/python) · [data-pipeline](https://github.com/topics/data-pipeline) · [beautifulsoup](https://github.com/topics/beautifulsoup) · [jsonl](https://github.com/topics/jsonl)
