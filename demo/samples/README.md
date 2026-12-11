# The field gauges' sample files

These are the gauge maker's example files for the field trial's two pressure gauges, in the format the gauges
record. They belong to this example plan's story: no real instrument writes this format.

## Format

A file is UTF-8 text, one line per record, in three parts:

1. Header lines, each `# <key>: <value>`, with these four keys:
   - `gauge`: the gauge's serial number;
   - `start`: the time of the first sample, in ISO 8601 and UTC, such as `2026-06-03T09:00:00Z`;
   - `interval_s`: the seconds between two samples, a decimal number;
   - `units`: the pressure's units, `dbar`.
2. One line naming the columns: `sample,pressure`.
3. One line per sample: the sample's number, counting from 0, a comma, and the pressure, a decimal number. A
   sample the gauge missed has an empty pressure: `4,`.

The sample numbered `n` was taken `n` times `interval_s` seconds after `start`.

## The files

- `fg-101.csv`: gauge FG-101, eight samples, none missed.
- `fg-102.csv`: gauge FG-102, eight samples, the fifth (number 4) missed.
