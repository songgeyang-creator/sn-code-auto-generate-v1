# SN Code Generator

This project generates unique SN codes for humanoid robot arm sensors and demodulators.

Use the fixed project Python interpreter:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python
```

Do not create a new Python environment and do not use the system Python.

## SN Rule

SN format:

```text
TT + YYWW + NNNN + C
```

Example:

```text
J126310001N
```

Fields:

- `TT`: 2-character type code.
- `YYWW`: ISO week-year code.
- `NNNN`: 4-digit serial number from `0001` to `9999`.
- `C`: 1-character check code.

Allowed type codes:

| TT | Product |
| --- | --- |
| J1 | J1 sensor |
| J2 | J2 sensor |
| J3 | J3 sensor |
| J4 | J4 sensor |
| J5 | J5 sensor |
| J6 | J6 sensor |
| J7 | J7 sensor |
| DM | Demodulator |

`YYWW` must be calculated with Python standard library `datetime.date.isocalendar()`.
ISO weeks start on Monday, and week 1 is the week containing January 4. The ISO week-year can differ from the calendar year.

Serial numbers are independent for each `TT + YYWW`. For example, `J1` in `2631`, `J2` in `2631`, and `DM` in `2631` each start from `0001`.

## Check Code

The check code is calculated from the first 10 characters of the SN body.

Character set:

```text
0123456789ABCDEFGHJKLMNPQRSTUVWXYZ
```

The character set excludes `I` and `O` to avoid confusion with `1` and `0`.
Each character value is its zero-based index in the character set.

Weights:

```text
[3, 5, 7, 11, 13, 17, 19, 23, 29, 31]
```

Algorithm:

```text
S = sum(value(char) * weight(position))
R = S mod 34
C = character_set[R]
```

Example body:

```text
J126310001
```

Calculation result:

```text
226 mod 34 = 22
character_set[22] = N
```

Complete SN:

```text
J126310001N
```

## Command Line Usage

Generate one product type:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --type J1 --count 100 --output sn_j1.csv
```

Generate multiple product types:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --types J1:100,J2:100,J3:100,J4:100,J5:100,J6:100,J7:100,DM:20 --output sn_batch.csv
```

Generate from a specified starting serial number:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --type J1 --count 100 --start 501 --output sn_j1.csv
```

Generate with the SN master registry:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --types J1:2,J2:2,DM:1 --registry sn_master.csv --output sn_batch_001.csv --batch-id PILOT-2631-001
```

Continue from the same registry:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --types J1:2,J2:2,DM:1 --registry sn_master.csv --output sn_batch_002.csv --batch-id PILOT-2631-002
```

In the second command, `J1` and `J2` continue from `0003`, and `DM` continues from `0002`.

Preview without updating the registry:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --type J1 --count 10 --registry sn_master.csv --dry-run
```

Run tests:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python -m pytest
```

## Registry And Batch CSV

The output batch CSV and the SN master registry use the same field schema.

The output batch CSV is for the current generation run only. Use it for label printing, QR code printing, and batch handoff.

`sn_master.csv` is the SN master registry. It stores all generated SN records across batches and is used to prevent duplicate SN generation. If `--registry` is provided and the file does not exist, the script creates it. If it already exists, the script reads it, checks for duplicates and missing fields, then continues the serial number for each `TT + YYWW`.

Formal production must use `--registry`. Test and prototype runs may omit `--registry`, but those SNs should not be treated as production SNs.

## Label Display Format

The QR code content must use `qr_payload`, for example:

```text
J126310003G
```

The human-readable label text uses a two-line format for LC/APC fiber pigtail flag labels:

```text
J1-2631
0003-G
```

Display fields:

- `display_sn`: two-line display text with an actual newline, such as `J1-2631\n0003-G`.
- `display_sn_single`: the old one-line display format, such as `J1-2631-0003-G`; use it only for lookup or manual checking.
- `display_sn_line1`: first text line, such as `J1-2631`.
- `display_sn_line2`: second text line, such as `0003-G`.

For flag label printing, bind the front QR code object to `qr_payload`. Bind the back text object to `display_sn`. If the label software does not support newline text in one field, bind two separate text boxes to `display_sn_line1` and `display_sn_line2`.

The `display_sn` field contains an actual newline in CSV output. The script writes CSV files with Python standard library `csv.DictWriter`, so multiline fields are quoted correctly for Excel and label printing software.

## CSV Fields

The output CSV is encoded as UTF-8 and contains these fields:

| Field | Description |
| --- | --- |
| `sn` | Standard SN without hyphens, such as `J126310001N`. |
| `display_sn` | Two-line label display SN with an actual newline, such as `J1-2631\n0001-N`. |
| `display_sn_single` | One-line label display SN, such as `J1-2631-0001-N`. |
| `display_sn_line1` | First label display line, such as `J1-2631`. |
| `display_sn_line2` | Second label display line, such as `0001-N`. |
| `object_type` | `SENSOR` for `J1` to `J7`, `DEMODULATOR` for `DM`. |
| `tt` | Type code, such as `J1`, `J2`, or `DM`. |
| `iso_year` | Full ISO year, such as `2026`. |
| `iso_week` | ISO week number, such as `31`. |
| `yyww` | ISO year-week code, such as `2631`. |
| `serial_no` | 4-digit serial number, such as `0001`. |
| `check_code` | 1-character check code, such as `N`. |
| `qr_payload` | QR code payload. This must be the same as `sn`. |
| `status` | Default value: `GENERATED`. |
| `batch_id` | Batch identifier, such as `PILOT-2631-001` or `BATCH-2631-20260727-153000`. |
| `created_at` | Script generation time in ISO datetime format. |

## Example Output

Command:

```bash
/Users/cia10gs/miniforge3/envs/JS2/bin/python generate_sn.py --date 2026-07-27 --types J1:2,DM:1 --registry sn_master.csv --output sn_test.csv --batch-id PILOT-2631-001
```

CSV:

```csv
sn,display_sn,display_sn_single,display_sn_line1,display_sn_line2,object_type,tt,iso_year,iso_week,yyww,serial_no,check_code,qr_payload,status,batch_id,created_at
J126310001N,"J1-2631
0001-N",J1-2631-0001-N,J1-2631,0001-N,SENSOR,J1,2026,31,2631,0001,N,J126310001N,GENERATED,PILOT-2631-001,2026-07-27T09:00:00
J126310002K,"J1-2631
0002-K",J1-2631-0002-K,J1-2631,0002-K,SENSOR,J1,2026,31,2631,0002,K,J126310002K,GENERATED,PILOT-2631-001,2026-07-27T09:00:00
DM263100015,"DM-2631
0001-5",DM-2631-0001-5,DM-2631,0001-5,DEMODULATOR,DM,2026,31,2631,0001,5,DM263100015,GENERATED,PILOT-2631-001,2026-07-27T09:00:00
```

## Production Notes

SN codes must be generated by the unified master table. Manual SN writing is not allowed.

`sn_master.csv` is the SN master registry and must not be edited by hand.

Each label-printing run should use the output batch CSV, not the full master registry.

Later calibration, quality inspection, shipment, and assembly status should be written back to the master registry or to the production database.

QR code content may only be the complete SN. Do not include matrix data, customer information, robot number, or installation location in the QR payload.
## 操作手册

新手操作手册请下载：

[SN_Generator_User_Manual_V1.0.docx](docs/SN_Generator_User_Manual_V1.0.docx)