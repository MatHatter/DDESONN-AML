"""Generate ordered toy events for integration tests only."""
import csv
import random
import sys


def events(seed=42):
    rng = random.Random(seed)
    for hour in range(100):
        amount = rng.randrange(100, 10001)
        interbank = rng.randrange(2)
        yield hour, amount, interbank, int(amount > 6500 and interbank)


if __name__ == "__main__":
    writer = csv.writer(sys.stdout)
    writer.writerow(("hour", "amount_cents", "interbank", "toy_label"))
    writer.writerows(events())
