# Worked examples

```sh
python3 -B scripts/grid.py query --project "Nebius Mantsala"
python3 -B scripts/grid.py compare fi-neb-grid-75 ie-goo-campus-130
python3 -B scripts/grid.py sources ie-goo-campus-130
python3 -B scripts/grid.py cite fi-neb-grid-75
```

Nebius has four observations in two phases. 75 MW and 130 MVA are incomparable as stated; the latter is Google's campus ceiling. The sources command returns the inspector's locator, and cite returns the exact snapshot and manifest hash. An unknown project produces no match. The pinned offline CLI omits a public version URL. Use the repository citation file for project attribution.
