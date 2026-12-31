#!/bin/sh
# usage: ./check.sh <scene> [size] — diff engine output vs golden, show first mismatch
s=$1
sz=${2:-80x24}
w=${sz%x*}
h=${sz#*x}
./mfl-bench $s $w $h 300 20 check > /tmp/out-$s-$sz.txt 2>/dev/null
if diff -q /tmp/out-$s-$sz.txt golden/golden-$s-$sz.txt > /dev/null 2>&1; then
  echo "$s $sz: EXACT"
else
  echo "$s $sz: DIFF"
  diff /tmp/out-$s-$sz.txt golden/golden-$s-$sz.txt | head -6
  echo "--- first diff line number:"
  diff /tmp/out-$s-$sz.txt golden/golden-$s-$sz.txt | head -1
  # show context: which cell index
  n=$(diff /tmp/out-$s-$sz.txt golden/golden-$s-$sz.txt | head -1 | grep -o '^[0-9]*')
  if [ -n "$n" ]; then
    echo "cell line $n (frame $(( (n-1) / (w*h) )), cell $(( (n-1) % (w*h) )) x $(( ((n-1) % (w*h)) % w )) y $(( ((n-1) % (w*h)) / w )))"
    echo "mine:   $(sed -n "${n}p" /tmp/out-$s-$sz.txt)"
    echo "golden: $(sed -n "${n}p" golden/golden-$s-$sz.txt)"
  fi
fi
