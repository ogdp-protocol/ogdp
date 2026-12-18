# OGDP Manufacturer Spec Lists - examples

Working examples of registry spec lists for the fictional manufacturer **Northwind Devices** (M-ID `0x1A2B`, an example ID). All files validate against the schemas in `../schema/` and pass `../tools/validate.py`, and the full set runs the whole pipeline: YAML -> validate -> `python tools/build.py` -> published JSON. The JSON files in `../schema/` are validation schemas (JSON Schema), not the published registry data: the registry build converts these YAML entries to JSON for serving from its stable URL (see `../README.md`, Section 2).

| File | What it demonstrates |
| ---- | -------------------- |
| `registry/organisations/northwind-devices.yaml` | The one-per-organisation file: M-ID, display name, optional documentation URL. |
| `registry/types/northwind-devices/chrono-c3.yaml` | A representative set of payload formats (`uint8`, `uint16`, `int16`, `float32`, `bool`, `text`, `struct`); the `enum` map on an integer format with quoted decimal keys; UCUM units (`m/s`, `J`, `%`, `Cel`); `scale` on integer formats; `range`; `max_hz` on a stream; `timestamp` on a struct; `unicast_only` on a command; a mix of `send`, `receive` and `both` directions; the optional `description` fields; the optional `doc_url`. |
| `registry/types/northwind-devices/hit-sensor-h2.yaml` | A second product under the same M-ID: a multi-value `enum` on a `uint8`, UCUM unity (`1`) for a dimensionless count, percentages, a `timestamp` on an event struct, `unicast_only`. |
| `registry/types/northwind-devices/legacy-adapter-l1.yaml` | A withdrawn product: `status: deprecated`, capability table kept in place; the type stays addressable forever. |
| `build/ogdp-registry.json` | The published bundle, generated from `registry/` by `python tools/build.py`. Generated output, never hand-edited: this is the form served at the stable URL, and it shows the conversion facts (hex IDs such as `0x1A2B` become the decimal `6699`; quoted enum keys stay strings). |
| `unregistered/prototype-board.yaml` | A device under an unregistered-range M-ID (`0xFF12`), never OGDP Compliant; the shape of a spec list for local and prototype work; a signed `int16` fixed-point decimal with the UCUM Celsius code `Cel`. |

The unregistered example sits outside `registry/`, so the build does not include it: `--input` selects the registry tree, and the unregistered file is there for local work only.

The registry layout - one organisation file, one file per product type - and the schema rules behind these files are described in the guide at `../README.md`. The spec itself is `../../draft-ogdp-protocol-0.1.md` (Section 13) and `../../README.md` (Section 14).
