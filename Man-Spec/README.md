# OGDP Manufacturer Spec Lists

This guide explains how a manufacturer writes the spec list the OGDP registry publishes for its products: what the files look like, what each field means, and how the identifiers behind them are managed.

The authority is the protocol specification itself, `../draft-ogdp-protocol-0.1.md` (Section 13, The OGDP Registry) and its companion `../README.md` (Section 14, The spec list). Where this guide adds conventions the draft does not yet state, it says so, and the conventions and open points are collected in the last section.

## 1. What a spec list is

On the wire, an OGDP capability is only a 16-bit identifier and the bytes that travel with it. Nothing about meaning is on the wire: names, descriptions, data types, units, scales, ranges, labels, direction and stream rates all live in the spec list. The spec list is what a consumer imports so it can decode a payload into a velocity, a label or a record.

The registry is a git repository. Manufacturers write one YAML file per organisation and one per product type, and those YAML files are the source of truth. When the registry is published, a build step converts the YAML entries to JSON and serves that JSON from a stable URL for consumers to fetch. The registry is **normative for meaning and descriptive for bytes**: the entry says what a capability's bytes mean, while an undocumented payload remains valid and is carried as opaque bytes. The protocol bounds only the payload size (65,535 bytes) and never inspects a payload.

A device whose type has no entry still works. It announces its capabilities, an engine can address it, and nothing can be interpreted until someone imports its spec list. That degraded interpretation is the intended behaviour, so a device may ship before its registry entry exists.

An entry is also what grants the **OGDP Compliant** claim. A product becomes OGDP Compliant when its (M-ID, T-ID) pair is entered in the registry, and the registry's own admission rules decide what evidence a product must show; nothing in the protocol checks the claim. A device with a manufacturer number in the unregistered range (0xFF00-0xFFFE), and any product whose pair is absent from the registry, may not apply the term OGDP Compliant to its markings, packaging, advertising, documentation or spec list. Describing a device as *implementing* OGDP or *speaking* OGDP stands apart from the mark and requires no permission.

### Standards basis

The spec list's data types and units follow current published standards, so a consumer decodes a payload the same way every other consumer does:

- **Units** are **UCUM** codes (Unified Code for Units of Measure, ucum.org/ucum) in the case-sensitive form, under the quantity and unit model of **ISO 80000-1:2022**: a quantity is a number times a unit, SI units and prefixes apply, `%` means 0.01, and dimensionless values and counts use the UCUM code `1`.
- **Formats** name programming data types. Fixed-width integers follow **ISO/IEC 9899** exact-width `intN_t` / `uintN_t` (two's complement, N bits); floats follow **IEEE 754-2019** `binary16` / `binary32` / `binary64`; `bool` is one octet, 0 false and 1 true; `text` is UTF-8 per **RFC 3629 / ISO/IEC 10646**; `struct` is consumer-defined bytes. ISO 80000-1 covers quantities and units, so it says nothing about programming types; that is why formats follow the named type standards instead.

## 2. Files you write

A manufacturer contributes two kinds of file to the registry:

```
registry/organisations/<org-slug>.yaml          one file per organisation
registry/types/<org-slug>/<type-slug>.yaml      one file per product type
```

The numbers in the files are authoritative: the M-ID and T-ID identify the product, not the file name. Slugs are lowercase ASCII words separated by hyphens, for example `northwind-devices` and `chrono-c3`.

Each file starts with a schema line so editors can validate it as you type (see Section 8):

```yaml
# yaml-language-server: $schema=../../../../schema/spec-list.schema.json
manufacturer: 0x1A2B
type: 0x0001
name: Chrono C3
status: active
capabilities:
  - id: 0x0010
    name: Shot velocity
    description: Velocity of the most recent shot, in metres per second.
    direction: send
    format: uint16
    unit: m/s
    scale: 2
    range: [0.00, 250.00]
```

### How the YAML becomes the published registry

Three different things are easy to confuse, because two of them are JSON:

| Thing | Where it lives | What it is |
| ----- | -------------- | ---------- |
| YAML entry files | `registry/organisations/...` and `registry/types/...` in the registry repository | What a manufacturer writes and submits. The YAML files are the source of truth; the files in `examples/` show their shape. |
| JSON Schema files | `schema/spec-list.schema.json` and `schema/organisation.schema.json` in this package | The validation contract for a YAML file: required fields, allowed values, field applicability. They are hand-written JSON Schema definitions; they are not generated from any entry and carry no product data. The `$schema` line at the top of a YAML file points an editor at one of these. |
| Published registry JSON | produced by `tools/build.py` from the merged YAML entries; the package ships a generated copy at `examples/build/ogdp-registry.json` | The data consumers fetch. `tools/build.py` is the reference registry build: it reads the merged YAML entries, validates them and converts them to JSON (the same fields in a deterministic JSON form). Nothing in that JSON is authored directly. |

In short: the manufacturer writes YAML, the JSON Schema validates that YAML, and `tools/build.py` turns the YAML into the published JSON. The schema is not generated from the YAML, and the YAML is not generated from JSON.

The order is therefore: manufacturer -> YAML file -> pull request -> validation against the JSON Schema -> merge -> the registry runs `tools/build.py`, the reference build, which generates the JSON -> published at the stable URL -> a consumer imports or caches the JSON for interpretation. A device never consults the registry at runtime. `tools/validate.py` in this package is the author-side validation helper; it does not write the published JSON. `tools/build.py` is the step that does: the registry runs it after merge, and you can run it locally to preview exactly what the registry would publish.

### The published JSON

```
python tools/build.py
python tools/build.py --input path/to/registry --output path/to/ogdp-registry.json
```

The first form reads `examples/registry` and writes `examples/build/ogdp-registry.json`; a real registry checkout uses the `--input` and `--output` flags. The dependencies are the validator's: `pip install -r tools/requirements.txt` covers both tools.

The output is one JSON document, the registry bundle:

```json
{
  "format": "ogdp-registry",
  "format_version": 1,
  "organisations": [ ... ],
  "types": [ ... ]
}
```

`organisations` is sorted by `manufacturer`, `types` by `manufacturer` then `type`; each entry holds the same fields as its YAML file, and the capability order within a type is preserved as authored. Object keys are sorted alphabetically. The serialisation is fixed: UTF-8, two-space indent, LF line endings, a trailing newline, no timestamps or environment-dependent values, so the same YAML always gives byte-identical JSON.

The build refuses to write anything while any YAML file fails validation (schema, UCUM, duplicate keys or IDs, range order) or an integrity check fails: two organisation files with the same M-ID, two type files with the same (M-ID, T-ID) pair, or a type file whose manufacturer has no organisation file. It validates, but it does not publish: the registry's CI and deployment are what put the output at the stable URL. So `tools/validate.py` is the author-side check, `tools/build.py` is validation plus the YAML-to-JSON conversion, and the generated output is never edited by hand - edit the YAML and rebuild.

The conversion is mechanical, and a few YAML shapes look different in the JSON: hex integers such as `0x1A2B` become ordinary decimal numbers (`6699`), quoted enum keys stay strings, and a folded description becomes one JSON string. `examples/build/ogdp-registry.json` is a real generated snapshot, produced from `examples/registry`, that you can inspect before writing your own entries.

## 3. The organisation file

The organisation file names the manufacturer behind the M-ID.

| Field          | Required | Meaning                                                        |
| -------------- | -------- | -------------------------------------------------------------- |
| `manufacturer` | yes      | The M-ID, a 16-bit integer in 0x0001-0xFFFE (Section 6).        |
| `name`         | yes      | The organisation's display name.                               |
| `doc_url`      | no       | The organisation's website or its OGDP documentation page.      |

```yaml
# yaml-language-server: $schema=../../../schema/organisation.schema.json
manufacturer: 0x1A2B
name: Northwind Devices
doc_url: https://northwind.example/ogdp
```

## 4. The product-type entry

One file per product, keyed by the (M-ID, T-ID) pair.

| Field          | Required | Meaning                                                        |
| -------------- | -------- | -------------------------------------------------------------- |
| `manufacturer` | yes      | The M-ID, 16 bits. Same value as in the organisation file.      |
| `type`         | yes      | The T-ID, 16 bits, 0x0001-0xFFFF; the manufacturer's own.       |
| `name`         | yes      | Human-readable product name.                                    |
| `description`  | no       | Human description of the product, for controllers and tooltips. |
| `doc_url`      | no       | Optional link to specialist documentation (Section 4.1).        |
| `status`       | yes      | `active` or `deprecated`.                                       |
| `capabilities` | yes      | The capability table; an empty list is valid (Section 7).       |

About `status`:

- Allocation is permanent. Nothing is ever reallocated: a withdrawn type keeps its entry with `status: deprecated` and stays addressable forever, so a saved rule or log row naming it never silently points at something else.
- Keep the capability table in place on a deprecated entry. It is the record a consumer of an old log needs.

### 4.1 The description fields and doc_url

Everything a controller needs to understand and decode the declared capabilities belongs in the entry itself: the `name` and `description` of the product and of each capability, the `format`, and the `unit`, `scale`, `range` and `enum` labels a numeric payload needs.

`description` says in a sentence what the product is, and what each capability reports, accepts, or when it triggers. Controllers show these strings in UIs and tooltips, and diagnostics include them.

`doc_url` is optional and points to **specialist documentation only**: data validation rules (regular expressions, length limits, checksums, cross-field constraints), detailed byte layouts for `struct` payloads, and the key material and verification rules of a signed capability. A `struct` capability's `description` says what the capability is; the byte-by-byte layout may live at `doc_url`.

## 5. Capability fields

| Field          | Required | Applies to             | Meaning                                                                                          |
| -------------- | -------- | ---------------------- | ------------------------------------------------------------------------------------------------ |
| `id`           | yes      | every capability       | The capability ID, 0x0010-0xFFFF; the manufacturer's own. Unique within the entry.                 |
| `name`         | yes      | every capability       | Human label, for authors and diagnostics.                                                         |
| `description`  | no       | every capability       | Human explanation for controllers and tooltips - what it reports, accepts, or when it triggers.    |
| `direction`    | yes      | every capability       | Who may initiate it; descriptive only and never enforced.                                          |
| `unicast_only` | no       | any capability         | True where a group-addressed request naming it must be ignored.                                     |
| `format`       | yes      | every capability       | One of the data types below.                                                                       |
| `unit`         | no       | numeric formats        | UCUM code, under the ISO 80000-1 model.                                                            |
| `scale`        | no       | integer formats        | Power of ten to apply to the integer value.                                                        |
| `range`        | no       | numeric formats        | Valid bounds, for validation and display.                                                          |
| `enum`         | no       | integer formats        | A label for each discrete value.                                                                   |
| `max_hz`       | no       | streams                | Highest rate the device will deliver.                                                              |
| `timestamp`    | no       | `TIMESTAMP` set        | The epoch and unit of the 48-bit value, and optionally its resolution.                              |

**`id`.** The capability identifier, 0x0010-0xFFFF. The block 0x0000-0x000F belongs to the protocol and MUST NOT be defined in an entry (Section 6). Identifiers are unique within an entry and are never reused or given a new meaning; a new operation gets a new capability ID.

**`name` and `description`.** The label is the short form; the description explains the capability in a sentence - what it reports, what it accepts, or when it triggers. Controllers show them in UIs and tooltips.

**`direction`.** `send`, `receive` or `both`: who may initiate it; descriptive only and never enforced. The message type on the wire decides what a frame does, so this field is a description for authors, not a rule a device checks. Read it from the device's point of view:

- `send` - the device initiates: a value it reports, an event it raises.
- `receive` - the engine initiates: a command the device accepts.
- `both` - either party may initiate it.

**`unicast_only`.** True where a group-addressed request naming the capability must be ignored by the device. Use it for commands that are unsafe group-wide, such as a calibration that would run on every device at once.

### 5.1 Formats

`format` names the programming data type a consumer decodes the payload into. All multi-octet values are big-endian, the protocol byte order.

| Format     | Standard type                               | Payload                              |
| ---------- | ------------------------------------------- | ------------------------------------ |
| `int8`     | ISO/IEC 9899 `int8_t`                       | 1 octet, two's complement            |
| `uint8`    | ISO/IEC 9899 `uint8_t`                      | 1 octet, unsigned                    |
| `int16`    | ISO/IEC 9899 `int16_t`                      | 2 octets, two's complement           |
| `uint16`   | ISO/IEC 9899 `uint16_t`                     | 2 octets, unsigned                   |
| `int32`    | ISO/IEC 9899 `int32_t`                      | 4 octets, two's complement           |
| `uint32`   | ISO/IEC 9899 `uint32_t`                     | 4 octets, unsigned                   |
| `int64`    | ISO/IEC 9899 `int64_t`                      | 8 octets, two's complement           |
| `uint64`   | ISO/IEC 9899 `uint64_t`                     | 8 octets, unsigned                   |
| `float16`  | IEEE 754-2019 `binary16`                    | 2 octets                             |
| `float32`  | IEEE 754-2019 `binary32`                    | 4 octets                             |
| `float64`  | IEEE 754-2019 `binary64`                    | 8 octets                             |
| `bool`     | one octet                                   | 1 octet: 0 false, 1 true             |
| `text`     | UTF-8 (RFC 3629 / ISO/IEC 10646)            | octet string                         |
| `struct`   | consumer-defined                            | anything; documentation says more    |

Two terms appear in the field table:

- **Integer formats** are `int8`, `uint8`, `int16`, `uint16`, `int32`, `uint32`, `int64` and `uint64`. Only they carry `scale` and `enum`.
- **Numeric formats** are the integer formats plus `float16`, `float32` and `float64`. Only they carry `unit` and `range`.

Picking a format:

- Choose the narrowest type that fits the value and its range.
- An exact decimal value is an integer format plus `scale`: a payload of 3050 with `scale: 2` decodes to 30.50. A floating-point format with `scale` is not allowed; use a floating-point format for values that are already real numbers, such as a shot energy in joules.
- An enumeration is an integer format with an `enum` map. There is no separate enum format, and no separate decimal format: a decimal is an integer format plus `scale`.
- `text` is UTF-8; a payload in any other encoding is not `text`.
- `struct` is consumer-defined: the octets may be anything and only the manufacturer's documentation says more. The entry's `description` says what the capability is; the detailed byte layout may be documented at `doc_url`.

### 5.2 Units

`unit` is a **UCUM code** (ucum.org/ucum) in the case-sensitive form, under the quantity and unit model of ISO 80000-1:2022. Codes contain no whitespace. Common cases:

| Quantity        | UCUM code | Note                                       |
| --------------- | --------- | ------------------------------------------ |
| Velocity        | `m/s`     |                                            |
| Energy          | `J`       |                                            |
| Temperature     | `Cel`     | Celsius; `degC` and a degree sign fail      |
| Percent         | `%`       | ISO 80000-1 percent, 0.01                   |
| Time            | `s`, `ms` |                                             |
| Frequency       | `Hz`      |                                             |
| Voltage         | `V`       |                                             |
| Current         | `A`       |                                             |
| Counts, ratio   | `1`       | The UCUM unity, for dimensionless values    |

Two case rules catch most mistakes: Celsius is `Cel`, and area or square units are written `m2`, since `m^2` uses a character UCUM does not allow. The micro prefix is the ASCII `u`, as in `ug`. The bundled validator checks every `unit` with a UCUM parser (`ucumvert`), so a wrong code fails validation rather than the consumer's decoder.

**`scale`.** Integer formats only. The power of ten to apply to the integer value: 2 means the value is in hundredths. A payload of 3050 with `unit: m/s` and `scale: 2` decodes to 30.50 m/s. Use a floating-point format for values that are already real numbers.

**`range`.** Numeric formats only. An array of exactly two numbers, valid bounds for validation and display, written in the same scale as the value, lower bound first.

**`enum`.** Integer formats only, and optional. A map from integer value to label; label every value the capability can produce. Keys are written as quoted decimal integer strings:

```yaml
enum:
  "0": Velocity
  "1": Energy
  "2": Rate of fire
```

The keys are quoted because a bare YAML integer key is ambiguous across tools: YAML parsers commonly hand the keys to programs as integers, while JSON - and the generated registry - only knows strings. Quoted decimal integer strings read the same everywhere and the value stays stable from file to JSON. Quote the labels too where YAML would read them as something else: an unquoted `Off` or `On` is a boolean.

**`max_hz`.** Streams only. The highest rate, in hertz, the device will deliver for the capability. It may be set for any payload format; an engine opening a stream asks for at most this rate.

**`timestamp`.** Set only where the capability's frames can carry the `TIMESTAMP` flag and the device actually sets it. The value states the epoch and unit of the 48-bit timestamp, and optionally its resolution. A device MUST NOT set the flag unless its type's entry declares the epoch and unit; a resolution may also be declared. Recommended wording:

```
"Unix epoch, milliseconds; resolution 1 ms"
"Milliseconds since boot; resolution 1 ms"
```

OGDP itself assigns the timestamp no epoch, unit and meaning and guarantees nothing about a device's clock, so this declaration is what a consumer relies on.

## 6. Identifier rules

| Identifier      | Range             | Who assigns it                                            |
| --------------- | ----------------- | --------------------------------------------------------- |
| M-ID            | 0x0001-0xFEFF     | The registry, by pull request; 65,279 assignable values.   |
| M-ID            | 0xFF00-0xFFFE     | The unregistered range; never OGDP Compliant.              |
| M-ID            | 0x0000            | Wildcard; never a device value.                            |
| M-ID            | 0xFFFF            | Reserved.                                                  |
| T-ID            | 0x0001-0xFFFF     | The manufacturer's own, one per product, never shared between products. |
| Capability ID   | 0x0010-0xFFFF     | The manufacturer's own, per entry.                         |
| Capability ID   | 0x0000-0x000F     | Reserved for the protocol; 0x0000-0x0002 are implicit on every device. |

Three rules govern all of them:

- **Nothing is ever reallocated.** Never reuse an identifier for a different product or a different meaning. A withdrawn product receives `status: deprecated` and its entry stays.
- **A new operation means a new capability ID.** Changing what an ID names silently rewrites every rule and log row that references it.
- **Fleet-wide commands share an ID deliberately.** If the same command should work across the fleet, define the same ID with the same payload in each product's entry; the protocol leaves that alignment to the manufacturer, and a device without the ID passes over a group-addressed frame naming it.

## 7. How to create an entry

1. **Obtain an M-ID.** For a registered product, file a pull request against the registry and receive a value in 0x0001-0xFEFF. For an unregistered design - an enthusiast build, a short run, a prototype
   - pick a value in 0xFF00-0xFFFE and accept that the product is never OGDP Compliant; it still announces, is addressable and works, and is interpreted only where its spec list is imported.
2. **Write the organisation file** (Section 3), one per manufacturer.
3. **Write one type file per product** (Sections 4 and 5). The entry may carry zero capabilities of its own - an empty `capabilities` list is valid, since the protocol capabilities 0x0000 (Re-announce), 0x0001 (Assign address) and 0x0002 (Release address) are implicit on every device and are never listed.
4. **Validate the files** (Section 8).
5. **Submit to the registry.** The registry's admission rules decide what it accepts and what evidence of conformance a product shows; compliance evidence is a registry matter, not part of these files.

## 8. Validating your files

**In the editor.** Start every YAML file with a schema line, so the VS Code YAML extension (with YAML Language Server) validates as you type. The path is relative to the YAML file's own directory:

```yaml
# yaml-language-server: $schema=../../../../schema/spec-list.schema.json
```

**On the command line.** `check-jsonschema` (Python, `pip install check-jsonschema`) validates YAML files directly against the schemas:

```
check-jsonschema --schemafile schema/spec-list.schema.json types/chrono-c3.yaml
check-jsonschema --schemafile schema/organisation.schema.json organisations/northwind-devices.yaml
```

**With the bundled validator.** `tools/validate.py` runs the same schemas plus checks JSON Schema cannot express:

```
pip install -r tools/requirements.txt
python tools/validate.py                     # validates examples/ by default
python tools/validate.py types/ my-entry.yaml
```

It works on single files and directories alike, prints one `OK  <file>` line per valid file and readable errors per invalid file, and exits non-zero when anything fails. The extra checks:

- **UCUM codes.** Every `unit` is parsed with the UCUM grammar (`ucumvert`), so `degC` and `m^2` fail and `Cel`, `m/s`, `m2`, `%` and `1` pass. The parser is case-sensitive, as UCUM requires.
- **Duplicate YAML mapping keys.** YAML parsers keep only the last of two identical keys; the validator reports them as errors instead.
- **Unique capability IDs.** Each `id` must appear once within an entry.
- **Range order.** `range[0]` must not exceed `range[1]`.
- **Enum key normalisation.** `"01"` and `"1"` name the same value; both may not appear in one map.

The schemas themselves enforce the required fields, the format values, the identifier ranges, which fields apply to which format (a `text` capability with a `unit`, a `float32` with a `scale` or `enum` map, and an old `decimal` or `enum` format are all rejected), and reject unknown fields outright, so a typo in a field name is caught rather than silently ignored.

**Before publishing.** `tools/build.py` runs this same validator over a whole registry tree - organisations and types - before it writes the published JSON, so a file that fails any check above stops the build rather than reaching consumers (Section 2, "The published JSON"). The build works on the directory tree rather than single files, so it also catches the cross-file problems a per-file validator cannot see: duplicate M-IDs and (M-ID, T-ID) pairs, and a type without an organisation file.

## 9. Worked examples

The `examples/` directory holds a complete set for the fictional manufacturer Northwind Devices; `examples/README.md` maps each file to what it shows. Together they demonstrate a representative subset of the formats (`uint8`, `uint16`, `int16`, `float32`, `bool`, `text`, `struct`), the `enum` map on an integer format, units written as UCUM codes (`m/s`, `J`, `%`, `Cel`, `1`), `scale` and `range`, the optional `description` fields, the optional `doc_url`, `max_hz` on a stream, `timestamp` on a struct, `unicast_only`, a mix of `send`, `receive` and `both` directions, a deprecated type, and a device under an unregistered-range M-ID. All of them pass `python tools/validate.py`, and running `python tools/build.py` generates `examples/build/ogdp-registry.json` from `examples/registry`: the JSON form served at the stable URL, ready to inspect.

## 10. Conventions and open points

### Conventions used here

These are the conventions of this guide and the schemas here. Several are now also stated in the draft's registry section (the format vocabulary, UCUM units, the description fields and the optional specialist `doc_url`); the remaining ones are this guide's own:

- **Registry layout and slugs.** The `registry/organisations/<org-slug>.yaml` and `registry/types/<org-slug>/<type-slug>.yaml` layout, and the lowercase-hyphen slug rule.
- **The organisation file.** Its shape (`manufacturer`, `name`, `doc_url`, with `doc_url` optional) is defined here; the draft names the file-per-organisation rule but not its contents.
- **Format vocabulary.** The fourteen data types of Section 5.1, mapped to ISO/IEC 9899 exact-width integers, IEEE 754-2019 binary floats, the one-octet bool, UTF-8 text and consumer-defined struct bytes.
- **Unit vocabulary.** Units are UCUM codes in the case-sensitive form under the ISO 80000-1:2022 model, checked by the bundled validator.
- **The `description` fields.** Human descriptions on the product and on each capability, for controllers and UI tooltips.
- **`doc_url` as specialist documentation.** It is optional; core meaning lives in the entry.
- **Enum keys as quoted decimal integer strings.** Quoted so the keys survive the YAML-to-JSON path unchanged and read the same in every tool; enum is an optional map on integer formats.
- **`direction` read from the device's point of view.** `send` = the device initiates; `receive` = the engine initiates; `both` = either.
- **`timestamp` wording.** The recommended forms `"Unix epoch, milliseconds; resolution 1 ms"` and `"Milliseconds since boot; resolution 1 ms"`.
- **Schema strictness.** Unknown fields in an entry are rejected; the schema `$id` values are `https://ogdp.org/schemas/spec-list.schema.json` and `https://ogdp.org/schemas/organisation.schema.json`.
- **The published bundle.** One `ogdp-registry.json` document with `format` (`"ogdp-registry"`), `format_version` (`1`), `organisations` sorted by `manufacturer` and `types` sorted by `(manufacturer, type)`, in a fixed canonical serialisation, produced by `tools/build.py`. The draft only says the registry is "generated to JSON and served from a stable URL"; the bundle's shape and file name are this guide's convention, so it is also recorded below as an open point.

### Open points for the spec owner

These are gaps in the draft, recorded here so they are not silently resolved by this guide:

- **Signed capabilities.** The guide and the draft both place a signed capability's key material and verification rules in the documentation at `doc_url`; the field table has no dedicated field for them. If the registry ever wants that material inside the entry itself, a field would have to be added and both levels would change together.
- **The organisation file and directory layout.** The draft states one YAML file per organisation without defining its contents or the directory layout; both are conventions above.
- **The `timestamp` string.** The draft requires the entry to state the epoch and unit, and permits a resolution, but defines no vocabulary for the string; the recommended wording above is a suggestion, not a standard.
- **The published JSON's shape.** The draft says the registry is "generated to JSON and served from a stable URL" without defining what that JSON looks like. The bundle shape, sorting, file name and serialisation above are this guide's convention, fixed so a consumer can rely on the same bytes for the same YAML; the spec owner may want to adopt or vary it.
- **Unregistered entries in the registry.** The draft says devices in the 0xFF00-0xFFFE range may not claim OGDP Compliant, but does not state whether entries for them may be listed in the registry at all. The `examples/unregistered/` file shows the shape of such a spec list for local use; the registry's admission rules decide what it accepts.
