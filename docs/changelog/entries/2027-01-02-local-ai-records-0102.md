---
date: 2027-01-02
kind: improved
prs: -
area: ai
title: Numbers for the local AI Muse on the graphics card, on the processor and with long text
---
Problem: Nobody knew if the local AI runs better without the graphics card, or if this PC has enough memory for very long text.
Method: The same model ran on the card alone and on the processor alone, twice each. The larger Muse then read two long texts, and one of them again from a saved copy.
Numbers: the card writes about 7 times and reads about 20 times faster; 52,323 tokens of text work, with 1.2 to 1.6 GB of swap used (docs/experiments/experiment-records.md).
By: 2027-01-02 09:05 claude - measured both and wrote the records
