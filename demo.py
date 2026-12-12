"""What a count-min sketch costs and how wrong it is, against exact counting."""
import sys
import time

import numpy as np

from cms import CountMinSketch

rng = np.random.default_rng(0)
N = 200000
zipf = rng.zipf(1.3, size=N)
keys = np.array([f"key{v}" for v in zipf])

print(f"stream: {N} events over {len(set(keys.tolist()))} distinct keys (zipf 1.3)")
print()
print(f"{'epsilon':>8}{'delta':>7}{'width':>7}{'depth':>7}{'sketch KiB':>12}{'max over':>10}"
      f"{'mean over':>11}{'bound':>9}")
truth = {}
for key in keys:
    truth[key] = truth.get(key, 0) + 1
for epsilon, delta in ((0.01, 0.01), (0.001, 0.01), (0.0005, 0.001)):
    sketch = CountMinSketch(epsilon=epsilon, delta=delta)
    for key in keys:
        sketch.add(key)
    errors = [sketch.estimate(k) - v for k, v in truth.items()]
    print(f"{epsilon:>8}{delta:>7}{sketch.width:>7}{sketch.depth:>7}"
          f"{sketch.memory_bytes() / 1024:>12.1f}{max(errors):>10}"
          f"{sum(errors) / len(errors):>11.1f}{epsilon * N:>9.0f}")

print()
print(f"exact counting of the same stream: {len(truth)} dictionary entries, "
      f"{sys.getsizeof(truth) / 1024:.0f} KiB of dict overhead before the strings")

print()
sketch = CountMinSketch(epsilon=0.001, delta=0.01)
for key in keys:
    sketch.add(key)
top = sorted(truth.items(), key=lambda kv: -kv[1])[:10]
print("ten most frequent keys: exact count, sketch estimate")
for key, count in top:
    print(f"  {key:<10}{count:>7}{sketch.estimate(key):>10}")

print()
t0 = time.perf_counter()
for key in keys:
    sketch.add(key)
print(f"sketch throughput: {N / (time.perf_counter() - t0) / 1000:.0f}k adds per second "
      f"for {sketch.depth} rows of hashing per key")
