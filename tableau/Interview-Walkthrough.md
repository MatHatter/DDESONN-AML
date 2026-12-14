# AML monitoring | Two-minute interview demo

**Before you start** • Open AML-Portfolio-Connected.twbx in Tableau Desktop. Use the dashboard tabs along the bottom. Keep Model A on 01 DDESONN + Logistic and Model B on 02 Keras + Logistic + RF. Choose Full test. RF means random forest. These are simulated payments.

### 1 · 01 Executive overview | 25 seconds

**Select 01 DDESONN + Logistic and Full test. Point to Count recall, Dollar recall, USD missed and USD detected per alert.**

“I built this project to answer a question for investigators. How much laundering could we flag with a limited review team? In the September 9–18 test, we caught 68.78% of labeled payments across all currencies. Looking only at US dollar payments, we flagged 97.49% of labeled value. That still left $5 million undetected.”

**Point to the alert summary.** “The team would receive 1,442 alerts, including 334 false alerts. That works out to roughly $134,527 in correctly flagged USD per alert. We don’t know what a bank would actually recover.”

### 2 · September calendar | 20 seconds

**Click September calendar. Point to September 10, then September 11.**

“On the tenth there were over 208,000 payments. The next day there were just 396, and 232 of those were labeled laundering. That made me question how much the overall result depended on the dates. I added a control so anyone can check.”

### 3 · Compare two models | 45 seconds

**Click Compare two models. Check models 01 and 02 and Full test. Point to F1, Detected, and False alerts.**

“F1 balances how often alerts are correct with how many labeled payments we catch. These models are nearly tied at 72.58% and 72.55%. DDESONN caught 14 more labeled payments but generated 23 more false alerts. I’d ask Operations how much extra review work they can absorb.”

**Click Regular activity under Test period. Point to F1, then USD detected / day.**

“Now we’re looking at September 9 and 10, which contain almost all the test payments. The same models scored 57.83% and 58.18%. Keras was slightly ahead on F1, but DDESONN flagged about $8.77 million more per day in correctly identified US dollar payments. We don’t know how much money a bank could have recovered.”

**Click Full test again.** The daily difference returns to $1.76 million. The full period adds eight low-volume days. Neither average is a forecast.

**For a longer demo**, visit Dollar recall and Review capacity before opening case 5. Use the optional lines below.

### 4 · 08 Investigation | 30 seconds

**Click 08 Investigation. Enter each Case number and press Enter. Point to Historical label, Model decision and Outcome.** This dashboard always uses model 01 for the full test.

- **5** — “The model flagged this payment and the label confirms it.”
- **1** — “This also scored high, but the label shows a false alert. An investigator would spend time reviewing it.”
- **3** — “This payment had a laundering label and no alert. It would never have reached the normal review queue.”

**Close** — “Before rollout, I’d agree on acceptable misses and daily review capacity with Risk and Operations, turn those into acceptance tests, and validate on fresh dates. We examined this test period repeatedly.”

### If they ask for more

- **Trace a payment** — Open 07 Network risk. Pick a sender and copy First case into Case number on 08 Investigation.
- **Explain the dollar difference** — Open 05 Financial exposure. The reference is always model 01. Correctly flagged and missed dollars add up to the same labeled total for every model.
- **Demonstrate a single day** — Return to Compare two models. Select Custom and set both sliders to 9. Model 01 raised 403 alerts, caught 256 labeled payments and generated 147 false alerts. Restore Full test.
- **Discuss published research** — Open 09 Research notes. The published test transactions were unconfirmed, so the scores cannot establish which approach is superior.

### Optional financial demonstration

Select Full test, A = 01 and B = 02. Click **Dollar recall**.

“DDESONN flagged 68.78% of labeled payments across all currencies. Looking specifically at US dollars, it flagged $193.99 million out of $198.99 million, or 97.49%. That tells me how much labeled value we identified. It does not tell me what a bank recovered.”

Point to September 9 in the $100K to under $1M row. “On this day we missed 69.10% of the labeled dollars in this range. A strong total can hide gaps.”

Click **Review capacity**. “If investigators reviewed the highest-scoring 5% of payments, they would cover 98.99% of the labeled USD. That means 43,195 reviews compared with 1,442 at our original cutoff. I would check staffing capacity before recommending that trade-off.”
