# AML portfolio walkthrough

1. **AML Overview** — I benchmarked DDESONN against other models using over five million simulated IBM payments.
2. **September Calendar** — I tested both finalists on 863,900 payments from September 9–18. The first two days accounted for 99.87% of test volume.
3. **Financial Impact** — With Full test selected, DDESONN + Logistic flagged 97.49% of laundering dollars versus 88.63% for Keras + Logistic + Random Forest.
4. **Heat Map** — Green means every labeled dollar was flagged. Gray means there were no labeled laundering dollars in that group.
5. **Executive Summary** — The full-test F1 scores were nearly identical. DDESONN flagged $17.62 million more with 14 more correct alerts and 23 more false alarms. Flagged amounts do not establish savings.
6. **Model Comparison** — Explore all 16 configurations. The two finalists ranked highest by full-test F1.
