# Setup

Requirements: Linux, bash, Python 3.8 or newer. **No packages to install**; the
matcher uses only the Python standard library and needs no internet.
Memory: allow about 1 GB.

    bash run.sh register_a.csv register_b.csv matches.csv

(or `chmod +x run.sh && ./run.sh ...`). Where `taskset` exists the run is pinned
to one core; the program is single-threaded either way.
