# Shape-key position, relative offset and propagation

Seven modifier and cache pages and both supplied figures were reviewed.
The two cache articles distinguish fixed vertex-order MDD/PC2 playback
from mesh sequence caches that can read changing topology. The runtime
comparison uses the earlier Blend from Shape and Propagate to Shapes
source readings and does not import an external cache.

Three independent quads started with Basis, Reference, Source and Target
shape keys. Source was relative to Reference, and Target was active in Edit
Mode. Only vertex 0 was selected. Its Z positions in Reference, Source and
Target were +0.10, +0.40 and -0.20. Vertex 1 carried separate values in each
key as an unselected control.

At factor 0.5 the absolute blend yielded +0.10 in the Target. The additive
case used half of the source-minus-reference difference, yielding -0.05.
Neither blend case changed the other keys. Propagate to Shapes set the
selected point to -0.20 in all four keys, including Basis, and thereby
cleared the variation at that point. All three cases kept unselected
coordinates and reference-key links unchanged.

The three copies reopened with recorded key data intact. Blender logged
thumbnail and extension cache write warnings. The evidence covers stored
key positions only; playback, key masks, key ranges and rendered results
are outside this comparison.
