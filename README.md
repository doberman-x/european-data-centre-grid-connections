# European Data Centre Grid Connections

**Open Intelligence** is a DOBERMAN X initiative for tracing European data centre grid connection evidence back to primary records.

This frozen snapshot contains 12 dated observations across four projects in Finland and Ireland, with a research cutoff of 15 December 2026. Compare like-for-like quantities and evidence stages, distinguish MW from MVA, and cite the source and document locator behind each claim. It is an illustrative research dataset, not a representative register or a source of live connection capacity.

![European Data Centre Grid Connections, Open Intelligence by DOBERMAN X](https://repository-images.githubusercontent.com/1502844981/eddf19f6-0585-4c6e-9a0a-b53eac42f2dc)

[Download the verified v0.1.0 release](https://github.com/doberman-x/european-data-centre-grid-connections/releases/tag/v0.1.0) · [Data Centre Cost Calculators](https://github.com/doberman-x/data-centre-cost-calculators)

- [Claims JSON](data/claims.json) and [CSV](data/claims.csv), [evidence mapping](data/claim-to-source.csv) and [source registry](data/source-registry.json)
- [Methodology](METHODOLOGY.md), [data dictionary](DATA-DICTIONARY.md), [schema](data/claims.schema.json) and [research references](research-library-links.json)
- [Citation](CITATION.cff), [licensing](LICENSE.md), [worked examples](examples/README.md) and [security](SECURITY.md)

## Offline CLI

Python 3.9+ standard library. Clone the current repository or open the pinned release archive, then run from the project root.

```sh
git clone https://github.com/doberman-x/european-data-centre-grid-connections.git
cd european-data-centre-grid-connections
```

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

For citation, retain version, manifest SHA-256, claim ID, primary source and locator. The frozen data manifest retains local_review_candidate status and a null public canonical base; CLI citations are marked test:true and emit a null version URL. Cite the source URL recorded in the source registry. Repository: https://github.com/doberman-x/european-data-centre-grid-connections

Publisher website: https://dobermanx.com/

See [licence scope](LICENSE.md) for reuse boundaries.
