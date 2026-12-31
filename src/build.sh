#!/bin/sh
set -e
cat core.src layout.src dump.src widgets.src kasu.src paragraph.src sparkline.src canvas.src chart.src cscene.src world.src main.src > engine.src
machin build engine.src -o mfl-bench
