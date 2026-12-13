## Remember that 0.44-point gap?

I said we'd close it. DDESONN went from 67.72% to **68.87% F1** on IBM AML-World HI-Small. That's 0.71 percentage points above the [published Multi-PNA + EU score](https://arxiv.org/abs/2306.11586) under our own evaluation method.

We borrowed four ideas from the research and turned them into 19 features. Then we tried every combination in both DDESONN and Keras. The most consistent improvement came from tracking how payments between the same accounts change over time.

The surprise? Dropping two reverse-direction features gave DDESONN its highest observed test score yet, **69.85% F1**. Across 863,900 transactions, that version caught four more laundering transactions and generated 33 fewer false alerts than the 68.87% version.

The original 80 features still won on our validation day. I'll be watching to see whether the three-group result holds up on fresh transactions.
