# machin-batatui

A Machin (MFL) port of the [ratatui](https://github.com/ratatui/ratatui) widget
rendering semantics, built to race [Blood's batatui](https://blood.so) on its own
frame-exact rendering benchmark.

**This is not a clean-room implementation of ratatui, and it is independent of
Blood's batatui source.** The rendering semantics were ported directly from the
ratatui v0.30.2 sources, which are MIT-licensed (see `LICENSE-ratatui`). No Blood
or batatui source code was read, copied or consulted at any point.

## Headline result

Frame rendering, median µs/frame, 21 alternating pinned trials per shape
(same 8 scenes × 2 sizes as Blood's own benchmark, protocol fixed before the
first measurement — no shapes added or removed afterwards). Lower is faster;
the ratio column is blood/mfl, so above 1.0 means Machin wins.

| Scene | Blood 80×24 | MFL 80×24 | ratio | Blood 120×40 | MFL 120×40 | ratio |
|---|---:|---:|---:|---:|---:|---:|
| blank | 23.8 | 2.3 | **10.5×** | 59.3 | 6.1 | **9.8×** |
| label | 23.6 | 2.5 | **9.4×** | 60.0 | 6.4 | **9.4×** |
| block | 40.7 | 7.0 | **5.8×** | 91.9 | 13.0 | **7.1×** |
| paragraph | 47.1 | 62.7 | **0.75× — LOSS** | 95.0 | 69.4 | **1.37×** |
| table | 59.0 | 8.1 | **7.3×** | 113.5 | 15.8 | **7.2×** |
| chart | 69.8 | 21.3 | **3.3×** | 166.8 | 44.5 | **3.7×** |
| canvas | 181.3 | 58.7 | **3.1×** | 254.2 | 67.2 | **3.8×** |
| sparkline | 40.7 | 8.6 | **4.7×** | 99.3 | 18.1 | **5.5×** |

**Machin wins 15 of 16 shapes, by 1.37× to 10.5×. It loses one: paragraph at
80×24 (0.75×), the smallest shape of the most text-pipeline-heavy scene.**
Ratatui itself beats Blood on 13 of 16 shapes in this race — Blood's port is
slower than the Rust original on most rows, so the honest bar was Rust.
Against Rust, Machin is faster on 14 of 16 shapes (1.95×–6.9×), ties paragraph
at 120×40 (1.02×), and is ~1.8× **slower** on paragraph at 80×24 (62.7µs vs
34.8µs — the same scene-shape it loses to Blood). See
`bench/race-results.json` for the rust column and all raw trials.

All timing is **in-memory rendering with no terminal I/O**: every engine draws
into ratatui's `TestBackend`-equivalent cell buffers — no escape codes are
written, no terminal is touched.

## Correctness contract

Every frame is byte-exact against the Rust ratatui reference harness:

- **16/16 shapes** (8 scenes × 2 benchmark sizes), full 300-frame sequences,
  per-cell dump compared byte for byte — verified both on the development
  laptop and on the benchmark machine (CT 203).
- **Stress at scale**: byte-exact at 200×60, 300×100, 160×48, 100×30, 60×18,
  50×50, 40×12 and 33×17 — sizes well beyond (and well below) the benchmark.
  72/72 scene-size combinations exact.
- **ASan clean**: no out-of-bounds or use-after-free errors in any scene at any
  tested size. (LeakSanitizer reports a small bounded residual — by design the
  MFL runtime uses a per-frame bump arena that is bulk-reclaimed, plus a
  persistent layout cache; the residual does not grow linearly with frame
  count: ~410 KB at 30 frames vs ~440 KB at 300 frames.)

## What it is

The full rendering pipeline, written in Machin:

- cell buffer with ratatui-exact `set_stringn` semantics (grapheme widths,
  wide-glyph continuation cells, zero-width joiner handling, style merge)
- double-buffered terminal with index-order diff flush into a test backend
- the **cassowary simplex solver** replicated exactly — constraint construction
  in ratatui's order, strengths, `Flex::Start` spacer semantics — validated
  bit-for-bit through the table and layout-heavy scenes
- text model: `Line`/`Span`, alignment, truncation (including the centered
  overflow left-skip path), the `WordWrapper` reflow pipeline and
  `LineTruncator` for the paragraph scene
- widgets: block (borders, titles, padding), paragraph, table (column
  constraints, row selection cycling), sparkline, chart (braille canvas,
  cohen-sutherland line clipping, axis layout, legend), canvas (the 5125-point
  high-resolution world map)

### Where the speed comes from

- **Per-frame arena allocation**: all frame temporaries are bump-allocated and
  reclaimed in bulk — zero per-object free cost in the hot path.
- **Layout memoization**: constraint solver inputs are static per scene, so
  solved layouts are cached in a slab outside the frame arena.
- **Pointer-arithmetic inner loops** in the style-application and diff-flush
  scans, and cached grapheme widths in cells.
- No reflection, no UTF-8 revalidation, no per-cell string objects: cells are
  fixed 24-byte slots in flat arrays.

The losses are honest: at 80×24 the paragraph scene is dominated by the
multi-pass text pipeline (wrap → grapheme styling → span rendering), which is
the least optimized part of this port and where Rust's iterator-inlined
implementation is strong — there Machin loses to both Blood (0.75×) and Rust
(0.55×).

## Reproduce

You need a [Machin](https://github.com/javimosch/machin) toolchain. The race
harness compares against the batatui benchmark checkout (`bench-ui` rust
reference binary and the blood `bench` binary — not included here).

```sh
cd src && sh build.sh        # builds ./mfl-bench
./mfl-bench table 80 24 300 20 time    # median µs/frame, 300 frames + 20 warmup
./mfl-bench table 80 24 300 20 check   # per-cell dump of every frame
```

`bench/race.py` is the exact race harness used for the headline numbers:
pinned to one CPU with `taskset`, 21 alternating trials, medians, raw data in
`bench/race-results.json`.

## License

The Machin port in `src/` is MIT. It is a port of ratatui v0.30.2 semantics;
ratatui is MIT-licensed, copyright the ratatui developers — see
`LICENSE-ratatui`. Blood's batatui was never consulted.
