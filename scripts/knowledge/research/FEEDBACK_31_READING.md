# Transfer attributes by identity after changing point order

Ten Geometry Nodes operation pages and all twelve supplied figures were
reviewed. They cover component operations, bounds, hull, duplication,
smoothing, instancing and transforms. The runtime study applies the
previously reviewed Transfer Attributes and Get Attribute Names pages.

The source had IDs 101, 102 and 103 with Float `finish_mix` values 0.20,
0.45 and 0.80. The target order was 103, 101, 999 and 102. Linking a scalar
String to Attribute Names was invalid, and assigning an unlinked default
string did not transfer values. The saved graph supplies a names list from
Get Attribute Names filtered to Float and Point, with Exact matching.
Only `finish_mix` matched the filter on the source fixture.

Stable IDs placed 0.80, 0.20 and 0.45 on their corresponding points.
The unmatched ID 999 kept its existing value 0.99 or received a zero value
when the attribute was created by the transfer. With Index as the identity
field, the output was 0.20, 0.45, 0.80 and 0.93, misassigning values after
reordering. Point coordinates, stable IDs and an unrelated attribute were
unchanged in every case.

The three cases reopened with matching output data. No rendering, duplicate
ID tie behavior, nested instances or other attribute types were tested.
