# Temporal extraction: hosted LLM annotation vs service (TemporalService)

## What the program did

1. Took a random sample of 50 articles (seed 43) from `output/processed_articles.jsonl`.
2. Asked the hosted LLM `gemini-2.5-pro` to list every time expression with its normalised value, using the article date as reference.
3. Took the service output from the article field `temporal_expressions` (spaCy date entities + regex patterns, overlap removal, ISO normalisation).
4. Matched each LLM expression to a service expression by text overlap (one text contains the other, length >= 3) and compared the normalised values.
5. Precision = matching service expressions / service expressions with a value. Recall = correctly matched LLM expressions / all LLM expressions. F1 = harmonic mean.

## Summary

| Metric | Value |
|---|---|
| LLM annotator | `gemini-2.5-pro` |
| LLM expressions | 110 |
| Found by service | 108 |
| Found with correct normalised value | 84 |
| Service expressions with a value | 130 |
| Precision | 0.662 |
| Recall | 0.764 |
| F1 | 0.709 |

## Per-article comparison

### 1264 — 1987-03-03 — CCR VIDEO 1ST QTR NOV 30 NET

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 1ST QTR NOV 30 | ['1986-09-01', '1986-11-30'] | 1ST QTR NOV 30 | ['1986-08-31', '1986-11-30'] | yes | no |

All service expressions: `1ST QTR NOV 30` -> ['1986-08-31', '1986-11-30'] (regex_qtr_ending)

### 9375 — 1987-03-25 — NORFOLK <NSC> UNIT SELLS EQUIPMENT CERTIFICATES

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 1988 to 2002 | ['1988', '2002'] | 1988 | 1988 | yes | no |
| 1988 to 2002 | ['1988', '2002'] | 2002 | 2002 | yes | no |

All service expressions: `1988` -> 1988 (spacy_date); `2002` -> 2002 (spacy_date)

### 4717 — 1987-03-13 — BANK OF JAPAN CALLS FOR LONG-TERM EFFORTS ON TRADE

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 15157 — 1987-04-08 — MELLON PARTICIPATING MORTGAGE TRUST <MPMTS> DIV

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| May 6 | 1987-05-06 | May 6 | 1987-05-06 | yes | yes |
| April 24 | 1987-04-24 | April 24 | 1987-04-24 | yes | yes |

All service expressions: `May 6` -> 1987-05-06 (spacy_date); `April 24` -> 1987-04-24 (spacy_date)

### 12121 — 1987-04-01 — LAWSON WANTS STERLING AROUND 1.60 DLRS, 2.90 MKS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| today | 1987-04-01 | today | 1987-04-01 | yes | yes |
| today | 1987-04-01 | today | 1987-04-01 | yes | yes |

All service expressions: `today` -> 1987-04-01 (spacy_date); `today` -> 1987-04-01 (spacy_date)

### 3156 — 1987-03-09 — HIGHLAND SUPERSTORES <HIGH> FEBRUARY SALES RISE

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| February | 1987-02 | FEBRUARY | 1987-02 | yes | yes |
| February | 1987-02 | February | 1987-02 | yes | yes |
| a year ago | 1986-03 | a year ago | 1986 | yes | no |

All service expressions: `FEBRUARY` -> 1987-02 (regex_month_headline); `February` -> 1987-02 (spacy_date); `a year ago` -> 1986 (spacy_date); `at least 24 months` -> None (spacy_date)

### 14851 — 1987-04-08 — EIB 300 MLN GUILDER BULLET BOND PRICED AT PAR

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| April 1 | 1987-04-01 | April 1 | 1987-04-01 | yes | yes |
| tomorrow, April 9 | 1987-04-09 | April 9 | 1987-04-09 | yes | yes |
| May 14 | 1987-05-14 | May 14 | 1987-05-14 | yes | yes |
| May 15 | 1987-05-15 | May 15 | 1987-05-15 | yes | yes |
| due 1995 | 1995 | 1995 | 1995 | yes | yes |

All service expressions: `1995` -> 1995 (spacy_date); `April 1` -> 1987-04-01 (spacy_date); `1300 gmt tomorrow` -> 1987-04-09 (spacy_date); `April 9` -> 1987-04-09 (spacy_date); `May 14` -> 1987-05-14 (spacy_date); `May 15` -> 1987-05-15 (spacy_date)

### 19622 — 1987-06-29 — PENNWALT <PSM> INTRODUCES NEW REFRIGERANT

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 16328 — 1987-04-13 — bank of england to auction up to 3.25 billion stg in gilts, first auction in mid-may

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| mid-may | 1987-05 | mid-may | 1987-05-15 | yes | no |

All service expressions: `mid-may` -> 1987-05-15 (regex_partial_period)

### 19956 — 1987-06-29 — BELMORAL <BME.TO> SETS 26 MLN DLR UNIT ISSUE

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| September 15, 1987 | 1987-09-15 | September 15, 1987 | 1987-09-15 | yes | yes |
| January 15, 1990 | 1990-01-15 | January 15, 1990 | 1990-01-15 | yes | yes |

All service expressions: `September 15, 1987` -> 1987-09-15 (spacy_date); `January 15, 1990` -> 1990-01-15 (spacy_date)

### 628 — 1987-03-02 — U.S. DELEGATION PLANS TO LEAVE ICO TALKS TUESDAY

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| tomorrow morning | 1987-03-03 | tomorrow | 1987-03-03 | yes | yes |

All service expressions: `TUESDAY` -> 1987-02-24 (spacy_date); `tomorrow` -> 1987-03-03 (spacy_date); `1900` -> 1900 (regex_bare_year)

### 16846 — 1987-04-17 — FIRST FEDERAL BROOKSVILLE<FFBV> ADJOURNS MEETING

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| May 11 | 1987-05-11 |  |  | no | no |

All service expressions: `until May` -> 1987-05 (regex_bare_month)

### 14169 — 1987-04-07 — JOLIET HOGS UP 1.00 DLR - USDA

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 18895 — 1987-06-18 — LEADER DEVELOPMENT <LDCO.O> MERGER APPROVED

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 12202 — 1987-04-01 — GEOFFRION LECLERC FORECASTS RESULTS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| six months ended February 28 | ['1986-09-01', '1987-02-28'] | six months ended February 28 | ['1986-08-29', '1987-02-28'] | yes | no |
| six months ended February 28 | ['1986-09-01', '1987-02-28'] | six month | None | yes | no |
| last year | 1986 | last year | 1986 | yes | yes |

All service expressions: `six months ended February 28` -> ['1986-08-29', '1987-02-28'] (regex_period_ended); `third quarter` -> ['1987-07', '1987-09'] (spacy_date); `the preceding quarters` -> None (spacy_date); `six month` -> None (spacy_date); `last year` -> 1986 (spacy_date); `second quarter` -> ['1987-04', '1987-06'] (spacy_date)

### 20464 — 1987-10-20 — US WARNS IRAN, BEGINS ESCORTING TANKER CONVOY

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| Monday's attack | 1987-10-19 | Monday | 1987-10-19 | yes | yes |

All service expressions: `Monday` -> 1987-10-19 (spacy_date); `Today` -> 1987-10-20 (regex_day_word)

### 17924 — 1987-06-02 — UAE TRADE, CURRENT ACCOUNT SURPLUSES NARROW

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 1986 trade surplus | 1986 | 1986 | 1986 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| last year | 1986 | last year | 1986 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |
| in 1985 | 1985 | 1985 | 1985 | yes | yes |

All service expressions: `1986` -> 1986 (spacy_date); `1985` -> 1985 (spacy_date); `1985` -> 1985 (spacy_date); `last year` -> 1986 (spacy_date); `1985` -> 1985 (spacy_date); `1985` -> 1985 (spacy_date)

### 14224 — 1987-04-07 — 

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 12909 — 1987-04-03 — ECONOMIC SPOTLIGHT - EFTA FEARS EC MARKET PLANS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| by 1992 | 1992 | 1992 | 1992 | yes | yes |
| In June 1985 | 1985-06 | In June 1985 | 1985-06 | yes | yes |
| Last month | 1987-03 | Last month | 1987-03 | yes | yes |
| 1955 charter | 1955 | 1955 | 1955 | yes | yes |
| 1972 referendum | 1972 | 1972 | 1972 | yes | yes |
| late last year | 1986 | late last year | 1986 | yes | yes |

All service expressions: `1992` -> 1992 (spacy_date); `In June 1985` -> 1985-06 (regex_bare_month); `decades` -> 1986-12 (spacy_date); `Last month` -> 1987-03 (spacy_date); `1955` -> 1955 (spacy_date); `1972` -> 1972 (spacy_date); `700 years` -> None (spacy_date); `late last year` -> 1986 (spacy_date)

### 5774 — 1987-03-16 — CONSERVATIVES MAKE MAJOR GAINS IN FINNISH POLLS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| Sunday and Monday | ['1987-03-15', '1987-03-16'] | Sunday | 1987-03-15 | yes | no |
| Sunday and Monday | ['1987-03-15', '1987-03-16'] | Monday | 1987-03-16 | yes | no |
| in 1986 | 1986 | 1986 | 1986 | yes | yes |

All service expressions: `Sunday` -> 1987-03-15 (regex_weekday); `Monday` -> 1987-03-16 (regex_weekday); `weeks` -> None (spacy_date); `1986` -> 1986 (spacy_date)

### 1892 — 1987-03-04 — CHARTS SIGNAL BULLISH BREAKOUT IN DEBT FUTURES

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| Wednesday | 1987-03-04 | Wednesday | 1987-03-04 | yes | yes |
| in January | 1987-01 | in January | 1987-01 | yes | yes |
| first quarter | ['1987-01', '1987-03'] | first quarter | ['1987-01', '1987-03'] | yes | yes |
| April (1986) | 1986-04 |  |  | no | no |

All service expressions: `Wednesday` -> 1987-03-04 (spacy_date); `three month` -> None (spacy_date); `in January` -> 1987-01 (regex_bare_month); `first quarter` -> ['1987-01', '1987-03'] (regex_quarter); `after the June` -> 1987-06 (regex_bare_month); `the last three months` -> ['1986-12-04', '1987-03-04'] (spacy_date); `June` -> 1987-06 (spacy_date); `the April (1986` -> 1986-04 (spacy_date); `in June` -> 1987-06 (regex_bare_month)

### 3517 — 1987-03-11 — BTR PLC <BTRX.L> 1986 YEAR

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 1986 | 1986 | 1986 YEAR | 1986 | yes | yes |

All service expressions: `1986 YEAR` -> 1986 (regex_year_word)

### 4082 — 1987-03-12 — N.Z. BUDGET DEFICIT WIDENS IN 10 MONTHS TO JANUARY

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 10 months to January | ['1986-04-01', '1987-01-31'] | JANUARY | 1987-01 | yes | no |
| 10 months to January | ['1986-04-01', '1987-01-31'] | January | 1987-01 | yes | no |
| 10 months to January 1986 | ['1985-04-01', '1986-01-31'] | JANUARY | 1987-01 | yes | no |
| 10 months to January 1986 | ['1985-04-01', '1986-01-31'] | January | 1987-01 | yes | no |
| 10 months to January 1986 | ['1985-04-01', '1986-01-31'] | January 1986 | 1986-01 | yes | no |
| March | 1987-03 | of March | 1987-03 | yes | yes |

All service expressions: `JANUARY` -> 1987-01 (regex_month_name); `January` -> 1987-01 (regex_month_name); `January 1986` -> 1986-01 (regex_month_year); `year-end` -> 1987-12-31 (spacy_date); `the year` -> None (spacy_date); `the year` -> None (spacy_date); `year-end` -> 1987-12-31 (spacy_date); `of March` -> 1987-03 (regex_bare_month)

### 12317 — 1987-04-01 — GENCORP TAKES NO ACTION ON STOCK DIVIDEND

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| yesterday | 1987-03-31 | yesterday | 1987-03-31 | yes | yes |
| yesterday | 1987-03-31 | Yesterday | 1987-03-31 | yes | yes |
| in February | 1987-02 | in February | 1987-02 | yes | yes |
| Yesterday | 1987-03-31 | yesterday | 1987-03-31 | yes | yes |
| Yesterday | 1987-03-31 | Yesterday | 1987-03-31 | yes | yes |

All service expressions: `yesterday` -> 1987-03-31 (spacy_date); `everly year` -> None (spacy_date); `in February` -> 1987-02 (regex_bare_month); `Yesterday` -> 1987-03-31 (spacy_date); `a week` -> None (spacy_date)

### 5029 — 1987-03-13 — WEIGH-TRONIX INC <WGHT> 4TH QTR NET

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 4TH QTR | ['1986-10-01', '1986-12-31'] | 4TH QTR | ['1987-10', '1987-12'] | yes | no |

All service expressions: `4TH QTR` -> ['1987-10', '1987-12'] (regex_quarter); `3,740,970 Year` -> 1017 (spacy_date)

### 3138 — 1987-03-09 — GRAIN CERTIFICATE REDEMPTIONS PUT AT 240 MLN BU

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| April 30 | 1986-04-30 | April 30 | 1987-04-30 | yes | no |
| December 1 | 1986-12-01 | December 1 | 1987-12-01 | yes | no |
| December 1 | 1986-12-01 | December 1 | 1987-12-01 | yes | no |

All service expressions: `April 30` -> 1987-04-30 (spacy_date); `December 1` -> 1987-12-01 (spacy_date); `since December` -> 1986-12 (regex_bare_month)

### 5264 — 1987-03-16 — MAI PLC <MLLL.L> SIX MONTHS TO DECEMBER

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| SIX MONTHS TO DECEMBER | ['1986-07-01', '1986-12-31'] | DECEMBER | 1986-12 | yes | no |

All service expressions: `DECEMBER` -> 1986-12 (regex_month_name)

### 16792 — 1987-04-17 — FEDERATED GUARANTY <FDGC.O> SETS STOCK SPLIT

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| June One | 1987-06-01 | June One | 1987-06-01 | yes | yes |
| May 15 | 1987-05-15 | May 15 | 1987-05-15 | yes | yes |
| next week | ['1987-04-20', '1987-04-26'] | next week | ['1987-04-20', '1987-04-26'] | yes | yes |

All service expressions: `June One` -> 1987-06-01 (spacy_date); `May 15` -> 1987-05-15 (spacy_date); `next week` -> ['1987-04-20', '1987-04-26'] (spacy_date)

### 16253 — 1987-04-13 — TAIWAN ANNOUNCES NEW ROUND OF IMPORT TARIFF CUTS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| Saturday | 1987-04-11 | Saturday | 1987-04-11 | yes | yes |
| next Thursday | 1987-04-16 | next Thursday | 1987-04-16 | yes | yes |
| April 20 | 1987-04-20 | April 20 | 1987-04-20 | yes | yes |

All service expressions: `Saturday` -> 1987-04-11 (spacy_date); `next Thursday` -> 1987-04-16 (spacy_date); `April 20` -> 1987-04-20 (spacy_date)

### 4218 — 1987-03-12 — GUARDIAN NATIONAL INSURANCE CO LTD <GARJ J> YEAR

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| April 10 | 1987-04-10 | April 10 | 1987-04-10 | yes | yes |
| March 27 | 1987-03-27 | March 27 | 1987-03-27 | yes | yes |
| December 31 1986 | ['1986-01-01', '1986-12-31'] | December 31 1986 | 1986-12-31 | yes | no |

All service expressions: `April 10` -> 1987-04-10 (regex_month_day); `March 27` -> 1987-03-27 (regex_month_day); `December 31 1986` -> 1986-12-31 (regex_month_day)

### 12677 — 1987-04-02 — RJR <RJR> UNIT SELLS FOUR TOBACCO BRANDS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| in 1986 | 1986 | 1986 | 1986 | yes | yes |
| In January | 1987-01 | In January | 1987-01 | yes | yes |
| in February | 1987-02 | in February | 1987-02 | yes | yes |
| July three | 1987-07-03 | July three | 1987-07-03 | yes | yes |
| March six | 1987-03-06 | March six | 1987-03-06 | yes | yes |
| Aug 1, 1997 | 1997-08-01 | Aug 1, 1997 | 1997-08-01 | yes | yes |

All service expressions: `1986` -> 1986 (spacy_date); `131 years` -> None (spacy_date); `In January` -> 1987-01 (regex_bare_month); `in February` -> 1987-02 (regex_bare_month); `July three` -> 1987-07-03 (spacy_date); `March six` -> 1987-03-06 (spacy_date); `Aug 1, 1997` -> 1997-08-01 (regex_month_day)

### 19570 — 1987-06-29 — IVORY COAST WEATHER NO PROBLEM FOR 1986/87 CROPS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | earlier this month 1986/87 | 1987-06 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | earlier this month 1986/87 | 1987-06 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1987/88 | ['1987', '1988'] | 1987/88 | ['1987', '1988'] | yes | yes |
| earlier this month | 1987-06 | earlier this month 1986/87 | 1987-06 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | earlier this month 1986/87 | 1987-06 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1985/86 | ['1985', '1986'] | 1985/86 | ['1985', '1986'] | yes | yes |
| 1985/86 | ['1985', '1986'] | 1985/86 | ['1985', '1986'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | earlier this month 1986/87 | 1987-06 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1985/86 | ['1985', '1986'] | 1985/86 | ['1985', '1986'] | yes | yes |
| 1985/86 | ['1985', '1986'] | 1985/86 | ['1985', '1986'] | yes | yes |
| earlier this year | 1987 | earlier this year | 1987 | yes | yes |
| earlier this year | 1987 | this year | 1987 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | earlier this month 1986/87 | 1987-06 | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| 1986/87 | ['1986', '1987'] | 1986/87 | ['1986', '1987'] | yes | yes |
| previous year's | 1986 | the previous year's | 1986 | yes | yes |
| this year's | 1987 | this year | 1987 | yes | yes |

All service expressions: `1986/87` -> ['1986', '1987'] (regex_year_range); `previous years` -> None (spacy_date); `1986/87` -> ['1986', '1987'] (regex_year_range); `1987/88` -> ['1987', '1988'] (regex_year_range); `coming weeks` -> None (spacy_date); `earlier this month 1986/87` -> 1987-06 (spacy_date); `1985/86` -> ['1985', '1986'] (regex_year_range); `1986/87` -> ['1986', '1987'] (regex_year_range); `1985/86` -> ['1985', '1986'] (regex_year_range); `earlier this year` -> 1987 (spacy_date); `1986/87` -> ['1986', '1987'] (regex_year_range); `the previous year's` -> 1986 (spacy_date); `this year` -> 1987 (regex_relative)

### 16603 — 1987-04-13 — <SPENCER COS> SUES CHASE MANHATTAN <CMB>

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| Nov 19, 1986 | 1986-11-19 | Nov 19, 1986 | 1986-11-19 | yes | yes |

All service expressions: `Nov 19, 1986` -> 1986-11-19 (spacy_date)

### 8911 — 1987-03-24 — FED'S HELLER SAYS HE WANTS TO SEE STRONGER JAPANESE DEMAND FOR AMERICAN GOODS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 18847 — 1987-06-18 — AMVESTORS <AVFC.O>OVERALLOTMENT OPTION EXERCISED

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| (none) | | | | | |

All service expressions: none

### 5959 — 1987-03-17 — REAGAN TO HOLD NEWS CONFERENCE AT 2000 EST THURSDAY, WHITE HOUSE SAYS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| THURSDAY | 1987-03-19 | THURSDAY | 1987-03-12 | yes | no |

All service expressions: `2000` -> 2000 (regex_bare_year); `THURSDAY` -> 1987-03-12 (spacy_date)

### 12352 — 1987-04-01 — <BII ENTERPRISES INC> YEAR NOV 30 NET

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| YEAR NOV 30 | ['1985-12-01', '1986-11-30'] | NOV 30 | 1987-11-30 | yes | no |

All service expressions: `NOV 30` -> 1987-11-30 (regex_month_day)

### 2082 — 1987-03-05 — BEST BUY <BBUY> FEBRUARY SALES GAIN

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| February | 1987-02 | FEBRUARY | 1987-02 | yes | yes |
| February | 1987-02 | for February | 1987-02 | yes | yes |
| a year ago | 1986-03 | a year ago | 1986 | yes | no |
| a year ago | 1986-03 | a year ago | 1986 | yes | no |
| 11 months | ['1986-04-01', '1987-02-28'] | the 11 months | None | yes | no |
| a year earlier | 1986-03 | a year earlier | 1986 | yes | no |

All service expressions: `FEBRUARY` -> 1987-02 (regex_month_headline); `for February` -> 1987-02 (regex_bare_month); `a year ago` -> 1986 (spacy_date); `the 11 months` -> None (spacy_date); `a year earlier` -> 1986 (spacy_date); `a year ago` -> 1986 (spacy_date)

### 1604 — 1987-03-04 — CENTERIOR ENERGY CORP <CX> REDEEMING BONDS

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| April Three | 1987-04-03 | April Three | 1987-04-03 | yes | yes |
| due 2012 | 2012 | 2012 | 2012 | yes | yes |
| due 2017 | 2017 | 2017 | 2017 | yes | yes |
| in February | 1987-02 | in February | 1987-02 | yes | yes |

All service expressions: `April Three` -> 1987-04-03 (spacy_date); `2012` -> 2012 (spacy_date); `2017` -> 2017 (spacy_date); `in February` -> 1987-02 (regex_bare_month)

### 18982 — 1987-06-18 — FDIC SAYS MISSOURI-BASED BANK HAS FAILED

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| this year | 1987 | this year | 1987 | yes | yes |
| June 19 | 1987-06-19 | June 19 | 1987-06-19 | yes | yes |

All service expressions: `this year` -> 1987 (spacy_date); `June 19` -> 1987-06-19 (spacy_date)

### 2006 — 1987-03-05 — NO QUAKE DAMAGE AT CHUQUICAMATA - MINE SPOKESMAN

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| today | 1987-03-05 | today | 1987-03-05 | yes | yes |

All service expressions: `today` -> 1987-03-05 (spacy_date)

### 6116 — 1987-03-17 — BRAZIL CROP WEATHER SUMMARY -- USDA/NOAA

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| week ended March 14 | ['1987-03-08', '1987-03-14'] | the week ended March 14 | ['1987-03-08', '1987-03-14'] | yes | yes |
| February | 1987-02 | February | 1987-02 | yes | yes |

All service expressions: `the week ended March 14` -> ['1987-03-08', '1987-03-14'] (spacy_date); `February` -> 1987-02 (spacy_date)

### 2013 — 1987-03-05 — JAPAN FUND <JPN> SEEKERS CONFIDENT OF FINANCING

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| Tuesday | 1987-03-03 | Tuesday | 1987-03-03 | yes | yes |

All service expressions: `Tuesday` -> 1987-03-03 (spacy_date); `the past few days` -> None (spacy_date)

### 5431 — 1987-03-16 — BUSINESS COMPUTER <BCSI> HAD 4TH QUARTER PROFIT

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| fourth quarter ended February 28 | ['1986-12-01', '1987-02-28'] | quarter ended February 28 | ['1986-11-29', '1987-02-28'] | yes | no |
| A year before | 1986-03 | A year before | 1986 | yes | no |
| Last year | 1986 | Last year | 1986 | yes | yes |

All service expressions: `4TH QUARTER` -> ['1987-10', '1987-12'] (regex_quarter); `quarter ended February 28` -> ['1986-11-29', '1987-02-28'] (regex_period_ended); `A year before` -> 1986 (spacy_date); `a full-year` -> None (spacy_date); `Last year` -> 1986 (spacy_date)

### 9705 — 1987-03-26 — VIETNAM'S ARMY ORDERED TO GROW MORE FOOD

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 1990 | 1990 | 1990 | 1990 | yes | yes |
| 1990 | 1990 | 1990 | 1990 | yes | yes |
| 1990 | 1990 | 1990 | 1990 | yes | yes |
| 1990 | 1990 | 1990 | 1990 | yes | yes |

All service expressions: `1990` -> 1990 (spacy_date); `1990` -> 1990 (spacy_date)

### 9021 — 1987-03-24 — U.S. WHEAT CREDITS FOR JORDAN SWITCHED

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| current fiscal year | 1987 | the current fiscal year | 1987 | yes | yes |
| September 30, 1987 | 1987-09-30 | September 30, 1987 | 1987-09-30 | yes | yes |

All service expressions: `the current fiscal year` -> 1987 (spacy_date); `three years` -> None (spacy_date); `more than seven years` -> None (spacy_date); `September 30, 1987` -> 1987-09-30 (spacy_date)

### 2525 — 1987-03-05 — ADMINISTRATION MOVES TO FREE REST OF CONTRA AID

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| in 1987 | 1987 | 1987 | 1987 | yes | yes |
| earlier today | 1987-03-05 | earlier today | 1987-03-05 | yes | yes |
| next Wednesday | 1987-03-11 | next Wednesday | 1987-03-11 | yes | yes |

All service expressions: `1987` -> 1987 (spacy_date); `15 days` -> None (spacy_date); `one day` -> None (spacy_date); `earlier today` -> 1987-03-05 (spacy_time); `180-day` -> None (spacy_date); `next Wednesday` -> 1987-03-11 (spacy_date)

### 17114 — 1987-04-24 — BANK BOARD CHAIRMAN SAYS MORE FSLIC FUNDS NEEDED

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| last year | 1986 | last year | 1986 | yes | yes |
| in 1986 | 1986 | 1986 | 1986 | yes | yes |

All service expressions: `last year` -> 1986 (spacy_date); `1986` -> 1986 (spacy_date)

### 20432 — 1987-10-20 — HEALTH IMAGES INC <HIMG.O> 3RD QTR NET

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| 3RD QTR | ['1987-07-01', '1987-09-30'] | 3RD QTR | ['1987-07', '1987-09'] | yes | no |
| Nine mths | ['1987-01-01', '1987-09-30'] | nine mths | None | yes | no |
| 1987 nine mths | ['1987-01-01', '1987-09-30'] | 1987 | 1987 | yes | no |
| 1987 nine mths | ['1987-01-01', '1987-09-30'] | nine mths | None | yes | no |

All service expressions: `3RD QTR` -> ['1987-07', '1987-09'] (regex_quarter); `1987` -> 1987 (spacy_date); `nine mths` -> None (spacy_date); `10-year` -> None (spacy_date)

### 3377 — 1987-03-09 — NEWS CORP <NWS> COMPLETES PURCHASE OF NEWSPAPER

| LLM expression | LLM value | Service text | Service value | Found | Value ok |
|---|---|---|---|---|---|
| March 7 | 1987-03-07 | March 7 | 1987-03-07 | yes | yes |

All service expressions: `March 7` -> 1987-03-07 (spacy_date)
