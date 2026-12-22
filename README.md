# How do different countries report the same G20 summit to their own people?

Homework 4 - AWS news analysis app 

## Team

| Member | Student ID | Owns |
|---|---|---|
| Ofelya Babirli | 2610755 | Everything: Amazon Translate, Amazon Comprehend, Amazon S3, the Streamlit app, the analysis and this report |

## App

**Live app:** https://ofelya-news-analysis.streamlit.app (login required)

The app is a single file, [`streamlit_app.py`](streamlit_app.py). Nothing is shown until the user logs in; the username and password come from environment variables (Streamlit Secrets), and AWS credentials are never written in the code.

## Problem

The G20 leaders' summit took place in Miami (Trump National Doral) on 14–15 December 2026. Each country's media reported the same event to its own population, in its own language.

**Question:** Do different countries present the same international event to their citizens with a different tone? Is the G20 summit described more positively, more negatively or more neutrally in the United States, Türkiye, Russia and France?

Each country's approach is analyzed through the news its media published **in the national language for the domestic audience**. A reader who only follows the news of their own country never sees how the same event is framed elsewhere. To compare them fairly, every article is first translated into one common language (English) and then scored by the same sentiment model, which is exactly what cloud AI services make cheap and fast.

## Data

12 news articles about the 2026 G20 summit in Miami, 3 per country: the United States (English), Türkiye (Turkish), Russia (Russian) and France (French). The text of each article (the main body, copied from the outlet's website) was pasted into the app. The article text itself is **not** stored in this repo, only the scores.

| Article | Country (language) | Source |
|---|---|---|
| EN-1 AP | USA (English) | [AP News](https://apnews.com/article/g20-trump-xi-putin-ai-doral-82bb74d00ac9029900fabd2302971d4e) |
| EN-2 NBC | USA (English) | [NBC News](https://www.nbcnews.com/politics/politics-news/g20-tipping-point-trump-world-stage-politics-desk-rcna615063) |
| EN-3 CNN | USA (English) | [CNN](https://edition.cnn.com/2026/12/15/politics/g20-news-conference-trump-takeaways) |
| TR-1 CNN Turk | Türkiye (Turkish) | [CNN Türk](https://www.cnnturk.com/dunya/galeri/miamideki-g20de-neler-yasandi-gergin-anlar-espriler-trumpin-bazilarinizi-sevmiyorum-cikisi-3507709) |
| TR-2 NTV Turkiye | Türkiye (Turkish) | [NTV](https://www.ntv.com.tr/dunya/liderler-g20-zirvesi-icin-miamide-masada-ticaret-ve-savaslar-var-1755514) |
| TR-3 Hurriyet Turkiye | Türkiye (Turkish) | [Hürriyet](https://www.hurriyet.com.tr/dunya/g20nin-yeni-donem-baskanligi-ingiltereye-gecti-43415741) |
| RU-1 Tass Russia | Russia (Russian) | [TASS](https://tass.ru/mezhdunarodnaya-panorama/28422631) |
| RU-2 MID Russia | Russia (Russian) | [Russian Ministry of Foreign Affairs (official statement)](https://mid.ru/en/foreign_policy/news/2175176/?lang=ru) |
| RU-3 BBC Russia | Russia (Russian) | [BBC News Russian](https://www.bbc.com/russian/articles/c6r7ggr8gzm9o) |
| FR-1 HuffPost France | France (French) | [HuffPost France](https://www.huffingtonpost.fr/international/article/au-g20-de-donald-trump-la-guerre-en-ukraine-a-domine-les-debats-mais-pas-la-declaration-finale_374915.html) |
| FR-2 Euronews France | France (French) | [Euronews (French)](https://fr.euronews.com/2026/12/18/2026-entre-rapprochements-diplomatiques-et-ruptures-politiques-en-europe) |
| FR-3 France Info | France (French) | [franceinfo](https://www.franceinfo.fr/monde/g20/direct-sommet-du-g20-a-miami-l-intelligence-artificielle-au-menu-des-discussions-mardi_8330367.html) |

AP was analyzed twice (once during local testing), so the duplicate is dropped by the analysis script. One article found earlier (Gazeta.ru) turned out to be from 2024 and about a different G20 meeting, so it was deleted from S3 and replaced with the TASS article.

Raw outputs downloaded from the app:
- [`all_results.csv`](all_results.csv) – one row per analyzed article, as stored in S3
- [`call_log.csv`](call_log.csv) – every AWS call logged by the deployed app (service, operation, request ID, latency, estimated cost); two app sessions combined

## Method

Every click on **Analyze** runs one pipeline of three AWS services (region `eu-west-1`, called with `boto3`):

| Step | Service | boto3 operation | What it does |
|---|---|---|---|
| 1 | **Amazon Translate** | `translate_text` | Detects the source language automatically (`SourceLanguageCode="auto"`) and translates the article into English |
| 2 | **Amazon Comprehend** | `detect_sentiment` | Scores the English text as Positive / Negative / Neutral / Mixed (the four scores sum to 1) |
| 3 | **Amazon S3** | `put_object` (+ `list_objects_v2`, `get_object` to load results back) | Stores each result as a JSON file in a private bucket, so results survive app restarts |

Translating first means every article is scored by the same English sentiment model, so the scores are comparable across countries. Texts are trimmed to the service limits (9,000 bytes for Translate, 5,000 bytes for Comprehend).

Every call is timed and logged in the app's **Under the hood** panel (service, operation, request ID, latency and an estimated cost from a price table in the code). AWS errors (`ClientError`) are caught and the error code is shown to the user.

The charts and tables below are made by [`make_charts.py`](make_charts.py) from the two CSV files:

```
uv run python make_charts.py
```

## Results

The deployed app logged **56 successful AWS calls**: 11 Translate, 11 Comprehend and 34 S3 (`put_object`, `list_objects_v2`, `get_object`). The screenshot shows the main session (42 calls); the rest are in [`call_log.csv`](call_log.csv).

The log has 11 Translate calls although 12 articles are used: the TASS article (which replaced an off-topic article, also among the 11) was analyzed in a session whose log was cleared by a page refresh, and the first AP test ran locally. Counting these, the app made **62 successful calls** in total: 13 Translate, 13 Comprehend and 36 S3.

![Under the hood panel](under_the_hood.png)

### 1. Sentiment of each article

![Sentiment per article](1_sentiment_per_article.png)

| title                 | language          | sentiment   |   positive |   negative |   neutral |   mixed |
|:----------------------|:------------------|:------------|-----------:|-----------:|----------:|--------:|
| EN-1 AP               | USA (English)     | NEUTRAL     |      0.038 |      0.016 |     0.906 |   0.040 |
| EN-2 NBC              | USA (English)     | NEUTRAL     |      0.027 |      0.006 |     0.966 |   0.002 |
| EN-3 CNN              | USA (English)     | NEUTRAL     |      0.101 |      0.000 |     0.898 |   0.001 |
| TR-1 CNN Turk         | Türkiye (Turkish) | NEUTRAL     |      0.259 |      0.000 |     0.741 |   0.000 |
| TR-2 NTV Turkiye      | Türkiye (Turkish) | NEUTRAL     |      0.018 |      0.001 |     0.981 |   0.000 |
| TR-3 Hurriyet Turkiye | Türkiye (Turkish) | NEUTRAL     |      0.003 |      0.005 |     0.992 |   0.001 |
| RU-1 Tass Russia      | Russia (Russian)  | NEUTRAL     |      0.007 |      0.003 |     0.988 |   0.002 |
| RU-2 MID Russia       | Russia (Russian)  | NEUTRAL     |      0.009 |      0.001 |     0.986 |   0.004 |
| RU-3 BBC Russia       | Russia (Russian)  | NEUTRAL     |      0.028 |      0.001 |     0.969 |   0.002 |
| FR-1 HuffPost France  | France (French)   | NEUTRAL     |      0.001 |      0.003 |     0.996 |   0.000 |
| FR-2 Euronews France  | France (French)   | POSITIVE    |      0.444 |      0.012 |     0.345 |   0.199 |
| FR-3 France Info      | France (French)   | NEUTRAL     |      0.007 |      0.012 |     0.978 |   0.003 |


### 2. Tone by country

![Average sentiment scores by country](2_positive_by_language.png)

| language          |   articles |   positive |   negative |   neutral |   mixed |
|:------------------|-----------:|-----------:|-----------:|----------:|--------:|
| USA (English)     |          3 |      0.055 |      0.007 |     0.923 |   0.014 |
| Türkiye (Turkish) |          3 |      0.093 |      0.002 |     0.905 |   0     |
| Russia (Russian)  |          3 |      0.015 |      0.002 |     0.981 |   0.003 |
| France (French)   |          3 |      0.15  |      0.009 |     0.773 |   0.067 |


### 3. AWS usage, cost and speed

![AWS calls, cost and latency](3_calls_cost_latency.png)

## Conclusion

- **All four countries report the summit in an overwhelmingly neutral tone.** 11 of the 12 articles are classified NEUTRAL, with neutral scores mostly above 0.9. Negative scores are almost zero everywhere (the US and France are slightly higher, about 0.007–0.009, than Türkiye and Russia, 0.002), even though many articles describe conflict (criticism of Putin, the war in Ukraine, accusations of corruption).
- **Differences come from single articles, not from countries.** The French and Turkish averages are higher only because of one article each: Euronews (the only POSITIVE article, 0.44), a year-end newsletter that mentions the G20 among its "moments of joy" of 2026, and CNN Türk (0.26), a light "highlights" gallery about the dinner, gifts and jokes. The other French and Turkish articles are as neutral as the American ones.
- **Russia was the most neutral of all** (average neutral 0.98). Two of the three Russian articles come from the state side (the Foreign Ministry's official statement and the state news agency TASS) and read like factual summaries of the declaration, without emotional language.
- **Answer to the question:** with this sample, the country does not clearly change the measured tone of the coverage; the *type* of article (news report or official statement vs. a light highlights piece or newsletter) matters more than where it was published.
- **Limitations:** 12 articles is a small sample; BBC News Russian is a British outlet writing for Russian speakers, and Euronews is a pan-European outlet, so not every article is purely "domestic"; translation may flatten tone; Comprehend scores the whole text (only the first 5,000 bytes) and is not built for political framing, so an article critical of one leader can still score as neutral. A next step would be Comprehend *targeted sentiment* (sentiment toward each person, e.g. Trump or Putin) or an LLM on Amazon Bedrock to describe the framing.

## Costs

Estimated with the price table in the app (eu-west-1 on-demand prices), including the local test and the calls of the replacement TASS article:

- **Amazon Translate:** ~71,000 characters × $15 per million ≈ **$1.06**
- **Amazon Comprehend:** ~550 units (100 characters each) × $0.0001 ≈ **$0.06**
- **Amazon S3:** ~40 requests + a few KB of storage ≈ **< $0.01**
- **Total: ≈ $1.12** (under the $5 budget)