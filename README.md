# count-min-sketch

A count-min sketch: fixed memory, one-sided error, no per-key storage. Each key is hashed into every
row of a width x depth table and the estimate is the minimum of those counters, so counts are never
underestimated.

## Layout

```
cms/sketch.py        CountMinSketch with blake2b hashing, merge, heavy hitters, error bound
tests/test_sketch.py 9 tests, including a 50,000 event error-bound check
demo.py             the runs whose output is below
```

## Run it

```
pip install -r requirements.txt
python demo.py
python -m pytest -q
```

## Real output

`python demo.py`:

```
stream: 200000 events over 16401 distinct keys (zipf 1.3)

 epsilon  delta  width  depth  sketch KiB  max over  mean over    bound
    0.01   0.01    272      5        10.6       685      109.3     2000
   0.001   0.01   2719      5       106.2        38        4.5      200
  0.0005  0.001   5437      7       297.3         7        1.1      100

exact counting of the same stream: 16401 dictionary entries, 576 KiB of dict overhead before the strings

ten most frequent keys: exact count, sketch estimate
  key1        50971     50975
  key2        20578     20582
  key3        12322     12326
  key4         8449      8452
  key5         6270      6274
  key6         4989      5003
  key7         4112      4115
  key8         3385      3395
  key9         2960      2966
  key10        2556      2559

sketch throughput: 180k adds per second for 5 rows of hashing per key
```

`python -m pytest -q`:

```
9 passed in 0.40s
```

## What the numbers say

- The stream is 200,000 events over 16,401 distinct keys. At epsilon 0.01 the sketch is 10.6 KiB and
  overestimates by at most 685, well inside the 2,000 bound. At epsilon 0.001 it is 106 KiB with a
  worst overestimate of 38, and at epsilon 0.0005 with delta 0.001 it is 297 KiB with a worst
  overestimate of 7.
- Mean overestimate is far below the worst case: 109, 4.5 and 1.1 counts for the three settings.
- Exact counting needs a dictionary of 16,401 entries, about 576 KiB of Python dict overhead before
  the key strings, and it grows with the number of distinct keys. The sketch does not.
- The top ten keys are recovered with estimates within 14 of their exact counts, and adding runs at
  about 180k keys per second in pure Python for five hashed rows each.

## Limits

- Overestimates only: a rare key that collides with a frequent one reads high, never low.
- The bound is probabilistic. epsilon applies to the total count, not to the individual key, so a
  count of 5 can still read 10 when the total is large.
- Deletion is not supported (no conservative update), and there is no sliding window.
- blake2b per row per key is slow compared with a compiled hash; the throughput number reflects that.
