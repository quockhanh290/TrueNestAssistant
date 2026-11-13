#!/bin/bash
cd "$(dirname "$0")"
for rep in 1 2; do
 ./run_one.sh p2_off_r$rep --mode poisson --rate 2 --dur 120 --ai off &
 ./run_one.sh p2_on_r$rep --mode poisson --rate 2 --dur 120 --ai on &
 wait
 ./run_one.sh b20_off_r$rep --mode burst --n 20 --ai off &
 ./run_one.sh b20_on_r$rep --mode burst --n 20 --ai on &
 wait
 ./run_one.sh b50_off_r$rep --mode burst --n 50 --ai off &
 ./run_one.sh b50_on_r$rep --mode burst --n 50 --ai on &
 wait
done
echo ALLDONE >> /c/tmp/multibroker/v5/done.txt
