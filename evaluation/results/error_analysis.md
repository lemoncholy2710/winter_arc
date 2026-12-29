## 1. By speaker group (WER, and adjusted WER that ignores filler words and spelling variants)

| Group | words | tiny WER | base WER | small WER | tiny adjusted | base adjusted | small adjusted |
|---|---|---|---|---|---|---|---|
| Indian English (NPTEL) | 719 | 8.9% | 3.2% | 4.6% | 7.6% | 2.2% | 3.3% |
| American English (MIT) | 353 | 8.5% | 7.6% | 7.4% | 5.1% | 4.0% | 3.4% |

## 2. Technical words vs other words (share of reference words that Whisper got wrong)

| Model | technical words | wrong | other words | wrong |
|---|---|---|---|---|
| tiny | 102 | 10 (9.8%) | 970 | 78 (8.0%) |
| base | 102 | 5 (4.9%) | 970 | 40 (4.1%) |
| small | 102 | 5 (4.9%) | 970 | 47 (4.8%) |

## 3. What the errors are (words)

| Model | filler word | spelling variant | technical term | number | other |
|---|---|---|---|---|---|
| tiny (94) | 13 (14%) | 8 (9%) | 12 (13%) | 11 (12%) | 50 (53%) |
| base (50) | 12 (24%) | 8 (16%) | 2 (4%) | 0 (0%) | 28 (56%) |
| small (59) | 15 (25%) | 8 (14%) | 2 (3%) | 0 (0%) | 34 (58%) |

## 4. Words that go wrong most often (base model)

| Reference said | Whisper wrote | times |
|---|---|---|
| right | (nothing) | 6 |
| (nothing) | my | 3 |
| mysum | sum | 3 |
| you know | (nothing) | 2 |
| gcd | gct | 2 |
| yeah | (nothing) | 1 |
| okay now whats | now what is | 1 |
| (nothing) | let | 1 |
| lets | us | 1 |
| there | they | 1 |
| i | (nothing) | 1 |
| (nothing) | want | 1 |
