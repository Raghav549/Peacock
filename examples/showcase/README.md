# PEACOCK reference-renderer showcase

These programs generate original procedural images using the reference CLI. They were checked and run at source commit `9854b50`; the current package is 0.16.0. The reference runtime requires Python 3.11+ and uses the software CPU renderer. They are optional showcases, not part of the 24 top-level native examples.

From the repository root:

```sh
mkdir -p burger_out demo_out
./bin/peacock run examples/showcase/Burger-assembled.सूत्र --grant सञ्चय --root .
./bin/peacock run examples/showcase/Burger-exploded.सूत्र --grant सञ्चय --root .
./bin/peacock run examples/showcase/demo_3d.सूत्र --grant सञ्चय --root .
./bin/peacock run examples/showcase/demo_art.सूत्र --grant सञ्चय --root .
```

Outputs: `burger_out/assembled.png`, `burger_out/exploded.png`, `demo_out/orbital-studio.png` and `demo_out/lunar-aurora.png`. Rendering can take a few minutes on a CPU. The generated files are in the [reference gallery](../../docs/gallery.md#reference-renders-and-historical-captures). The burger geometry is assembled from PEACOCK primitives; no external meshes or textures are needed.

These source snapshots carry the existing `मा सम्पादयत` corpus-exclusion marker so artwork geometry does not change the shipped offline code-suggestion model; copy the file to experiment.
