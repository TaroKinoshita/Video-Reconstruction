# Transfer attributes across reordered points with stable IDs

- Confirm the source and target both carry a unique integer key for each element on the intended domain. Connect it to both Point ID inputs when transferring point-domain data.
- Feed a list of names to Transfer Attributes. The tested Blender 5.2 graph uses Get Attribute Names filtered to Float and Point plus Exact matching. Verify which attributes match before using the filter on a larger mesh. A scalar String link to the list socket was invalid in this build.
- Check a reordered target whose stable IDs differ from storage order. In the fixture `[103,101,999,102]` received source values `[0.80,0.20,–,0.45]`. Raw Index misassigned the first three values, including the point whose intended ID was absent from the source.
- Decide explicitly how missing matches should be handled. The unmatched ID 999 kept 0.99 in a pre-existing float attribute and received 0 in a newly created float attribute in the two tested cases.
- Verify the resulting attributes and unchanged point positions and independent fields. Check ID uniqueness and missing matches before attaching the values to materials or time-varying geometry.
- Scope. Blender 5.2.0 LTS, point-domain integer IDs and a named Float attribute on mesh points. Duplicate IDs, other domains, nested instances and other attribute defaults were outside the probe.
- See `../FEEDBACK_31_READING.md` for the editable graph and before/after values.
