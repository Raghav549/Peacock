# Tutorials

For a native Linux-only executable demonstration use the [standalone compiler guide](../sankalak.md). The 1,153-command catalog also runs natively in सङ्कलक; for registry evaluation use the Python reference examples; the native `dump-json` CLI provides JSON parity output. See [Mathematics](Mathematics.md).

Try `python -m peacock run examples/historical_math.सूत्र` to reproduce the [historical algorithm examples](../mathematics.md).

After the tour, build the [direct module example](../language/modules.md) and compare its squares, cubes and record fields with the [historical Windows native transcript](../assets/screenshots/native.png).

[Home](Home.md) · [Getting Started](Getting-Started.md) · [Language Syntax](Language-Syntax.md)

These reference commands run from the repository root. Native equivalents and limits appear in the [packaged native example guide](../../bootstrap/README.md).

## 1. Hello & the tour (10 min)

```bash
./bin/peacock run examples/hello.सूत्र
./bin/peacock run examples/tour.सूत्र
```

`tour` covers structs, lists, loops, ranges, try/catch, assertions and string
methods — map each construct back to [Language Syntax](Language-Syntax.md).

## 2. Train a neural net (15 min)

```bash
./bin/peacock run examples/xor.सूत्र --grant गणना
```

Expected output:

```
epochs: 400
final loss: 0.0013468142908857894
accuracy: 1.0
```

Read the source: model block `प्रतिमान`, training block `अभ्यास`. Then try
changing `आवृत्ति` (epochs) or `अधिगमदर` (learning rate) and re-run.

## 3. Tensors & autodiff (15 min)

```bash
./bin/peacock run examples/tensors.सूत्र --grant गणना
```

Shows matmul `[[3.5],[7.5]]` and **autodiff vs closed-form max abs difference 0.0**.

## 4. Transformers (20 min)

```bash
./bin/peacock run examples/transformer_demo.सूत्र --grant गणना
```

A 2-layer encoder trained on a synthetic sequence task. Compare with
[Transformers](Transformers.md).

## 5. Render an image (10 min)

```bash
./bin/peacock run examples/aurora.सूत्र --grant सञ्चय
# → examples/out/aurora.png (960×540)
```

Then explore colour: `./bin/peacock run examples/colour_lab.सूत्र`
(oklab `rgb(81 71 210)`, gamut-mapped `rgb(255 101 81)`).

## 6. 3D & presentation (15 min)

```bash
./bin/peacock run examples/scene3d.सूत्र --grant सञ्चय --root .
# → 588 triangles rendered
./bin/peacock run examples/present.सूत्र --grant दृश्य --present out/preview
# → out/preview/frame_*.png + index.html
```

## 7. UI export (10 min)

```bash
./bin/peacock run examples/ui_builder.सूत्र --grant सञ्चय --root .
# → examples/out/ui.html (retained UI tree, 4 nodes)
```

## 8. Sanskrit grammar (10 min)

```bash
./bin/peacock check examples/vyakarana.सूत्र
./bin/peacock व्याकरण संधि राम इन्द्रः        # रामेन्द्रः
```

3,983 indexed sūtra entries and bounded sandhi/morphology coverage — see [Sanskrit Grammar](Sanskrit-Grammar.md).

## 9. Ship bytecode (5 min)

```bash
./bin/peacock build examples/hello.सूत्र -o hello.बीज
./bin/peacock disasm hello.बीज
./bin/peacock run hello.बीज
```

## 10. Prove it (10 min)

```bash
./bin/peacock test      # full regression suite
./bin/peacock bench
./bin/peacock fuzz --iterations 200 --seed 1
```

**Next:** [Troubleshooting](Troubleshooting.md) · [Contributing](Contributing.md)
