# Data dictionary

- `claim_id`: stable key; `project_id` joins the project registry; `phase_id` identifies the asset stage; `scope` describes its boundary.
- `comparison_group_id`: mutually exclusive options; `metric_basis` and `evidence_stage`: recorded quantity and evidentiary stage.
- `number_operator`: exact, ceiling, approximate or null; `value` numeric or null; `unit` MW, MVA or null.
- `as_of`: evidence reference date; `event_time`, `event_precision`: time and precision of the event; `reviewed_on`: editorial review.
- `statement_en`, `caveat_en`: observation and limitations; `sources`: source ID, role, locator and supported proposition; `research`: editorial index ID and relationship.
- CSV is UTF-8. Blank numeric fields encode null. Source and research joins are flattened into ordered semicolon-delimited columns.
- The source registry records publisher, document label/type/date, URL, review date and rights boundary. The mapping supplies every claim-to-source link and locator. Underlying documents remain at their original URLs.
- The research index identifies claim-linked canonical editorial works; the separate research library links file lists reference metadata only.
- Manifest and checksums identify exact snapshot bytes. The JSON Schema defines constraints used by the local validator.
