# Stack Overflow Developer Survey 2022 — Germany

## Dataset

`stack_overflow_survey_2022_germany.parquet` contains the official 2022
Stack Overflow Developer Survey responses for rows where `Country` is exactly
`Germany`. All 79 source columns are retained as strings, with empty CSV cells
preserved as empty strings; the Parquet file uses Zstandard compression.

| Measure | Value |
| --- | ---: |
| Source CSV rows | 73,268 |
| Germany rows retained | 5,395 |
| Columns | 79 |
| Parquet size | 796,687 bytes |

## Provenance

- Publisher: Stack Overflow / Stack Exchange
- Responses: [official 2022 results](https://github.com/StackExchange/Survey/blob/main/packages/archive/2022/results.csv)
- Schema: [official 2022 schema](https://github.com/StackExchange/Survey/blob/main/packages/archive/2022/schema.csv)
- Downloaded: 2026-12-07
- Filter: `Country == "Germany"` (exact string match)
- Source object size: 108,829,270 bytes
- Source SHA-256 (also the Git LFS object ID): `adcbfc17e2a91bb8fe5e09665c55e20df3b5b7c69f2cdbad1f6c3771e220f034`
- Output SHA-256: `53a571d6a557bbe8fe8c9129b7ea7f398de7724a37f52e0b570e419db1ec323a`
- The unfiltered source CSV was downloaded to a temporary directory and is not
  included in this project folder.

## License and handling

The survey database is released under the
[Open Data Commons Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/);
individual contents are under the
[Database Contents License (DbCL) 1.0](https://opendatacommons.org/licenses/dbcl/1-0/).
Attribution: Stack Overflow Developer Survey 2022, Stack Exchange.
Review the license terms before sharing or publishing any adaptations.

This is respondent-level survey data and includes personal/sensitive
demographic answers. The Parquet file is excluded by this directory's
`.gitignore`; keep it local and do not redistribute it. Use only fields needed
for analysis when deriving any panel data.
