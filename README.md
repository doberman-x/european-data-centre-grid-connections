# Open Intelligence

European Data Centre Grid Connection Evidence, version 0.1.0. Published by DOBERMAN X.

This illustrative frozen snapshot covers 12 dated observations across four projects in Finland and Ireland, with a research cutoff of 15 December 2026. Each observation carries a defined measurement scope, evidence stage, caveat and original source locator.

- [Claims JSON](data/claims.json) and [CSV](data/claims.csv), [evidence mapping](data/claim-to-source.csv) and [source registry](data/source-registry.json)
- [Methodology](METHODOLOGY.md), [data dictionary](DATA-DICTIONARY.md), [schema](data/claims.schema.json) and [research references](research-library-links.json)
- [Citation](CITATION.cff), [licensing](LICENSE.md), [worked examples](examples/README.md) and [security](SECURITY.md)

## Offline CLI

Python 3.9+ standard library. Run from the repository root.

```sh
python3 -B scripts/grid.py validate
python3 -B scripts/grid.py query --project "Nebius Mantsala"
python3 -B scripts/grid.py compare fi-neb-grid-75 ie-goo-campus-130
python3 -B scripts/grid.py sources ie-goo-campus-130
python3 -B scripts/grid.py cite fi-neb-grid-75
python3 -B -m unittest discover -s tests -v
python3 -B scripts/manifest.py --check
```

The [optional Skill instructions](skill/SKILL.md) are experimental and may be used manually with the offline CLI. The CLI is the supported interface; native client use is optional and experimental.

For citation, retain version, manifest SHA-256, claim ID, primary source and locator. The frozen data manifest retains local_review_candidate status and a null public canonical base; CLI citations are marked test:true and emit a null version URL. Cite the source URL recorded in the source registry. Repository: https://github.com/doberman-x/open-intelligence

Publisher website: https://dobermanx.com/

See [licence scope](LICENSE.md) for reuse boundaries.
