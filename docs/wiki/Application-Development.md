# Application Development

[Home](Home.md) · [Graphics](Graphics.md) · [Tutorials](Tutorials.md)

## Modular programs

Run this from the repository root:

```sh
python -m peacock run examples/modules/main.सूत्र
```

Keep helper modules beside the entry point. See [module resolution](../language/modules.md) and use the editor extension's check and format commands to validate changes.

## Static HTML export

For a complete reference example:

```sh
python -m peacock run examples/ui_builder.सूत्र --grant सञ्चय --root .
```

Open `examples/out/ui.html` locally. For the C-backed native VM, build with a suitable C compiler via `make -f bootstrap/Makefile verify`; then run `build/native/peacockvm --output demo.html examples/ui_builder.सूत्र`, selecting a fresh output filename.

The [UI builder](../frontend/ui-builder.md) provides retained elements, layout, accessibility auditing and export. The [repository website](../../website/README.md) is a PEACOCK-authored static export. A generated HTML page is not a complete live web service; the browser still renders HTML/CSS, and deployment remains a separate concern.

The VM HTTP example is loopback-only and requires the documented explicit listen option. Interactive native UI, remote deployment, production networking and a general application framework are not guaranteed.

**Next:** [Graphics](Graphics.md) · [CLI Reference](CLI-Reference.md)
