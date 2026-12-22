### Articles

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

### Average scores by country

| language          |   articles |   positive |   negative |   neutral |   mixed |
|:------------------|-----------:|-----------:|-----------:|----------:|--------:|
| USA (English)     |          3 |      0.055 |      0.007 |     0.923 |   0.014 |
| Türkiye (Turkish) |          3 |      0.093 |      0.002 |     0.905 |   0     |
| Russia (Russian)  |          3 |      0.015 |      0.002 |     0.981 |   0.003 |
| France (French)   |          3 |      0.15  |      0.009 |     0.773 |   0.067 |

### AWS calls by service

| service    |   calls |   cost_usd |   avg_latency_ms |
|:-----------|--------:|-----------:|-----------------:|
| translate  |      11 |     0.8761 |              818 |
| comprehend |      11 |     0.0448 |              514 |
| s3         |      34 |     0.0001 |              343 |
