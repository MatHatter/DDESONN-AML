# Test percentages across five seeds per row

| Settings from | Model | Precision | Recall | Six-input F1 | 80-input F1 ± SD | Change (pp) | Average precision |
|---|---|---:|---:|---:|---:|---:|---:|
| DDESONN | DDESONN | 14.44 | 83.10 | 5.81 | 24.59 ± 1.20 | +18.78 | 46.15 |
| DDESONN | Keras | 14.22 | 83.31 | 5.47 | 24.30 ± 0.73 | +18.83 | 47.17 |
| Keras | DDESONN | 18.17 | 79.18 | 6.71 | 29.53 ± 1.94 | +22.82 | 48.83 |
| Keras | Keras | 18.20 | 79.22 | 6.36 | 29.58 ± 1.32 | +23.22 | 49.44 |
