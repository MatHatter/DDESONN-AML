# How much money did we flag?

**45 seconds · Two blue tabs · One click**

Before presenting, set Full test (Sep 9–18), A = 01 DDESONN + Logistic and B = 02 Keras + Logistic + RF. Start on 01 Executive overview. Leave the controls alone during the demo.

## 1   Executive overview   /   15 seconds

Point to USD detected, Dollar recall and USD missed.

“On IBM’s simulated payments, my model flagged $194 million of the $199 million labeled as laundering in US dollars. That’s 97.5% of the value, with $5 million missed. We can measure what we flagged. We don’t know what a bank could have recovered.”

## 2   Click Dollar recall   /   20 seconds

Point to the red ends of the two bars, then the false alerts underneath. A is on the left. B is on the right.

“Red shows what each model missed. DDESONN flagged $17.6 million more than Keras on the same payments. That meant 37 additional reviews overall. Fourteen were actual detections and 23 were false alerts.”

## 3   Stay on the graph   /   10 seconds

Finish with the business decision. No more clicks.

“I’d ask Operations whether the extra reviews are manageable. The last eight days had unusually low volume, so I’d verify the result on fresh dates before recommending a rollout.”

## Only if asked

Why does the dollar percentage look so high? A few large payments can dominate the total. We caught 68.78% of labeled payments by count across all currencies. The dollar figure covers USD payments only.
