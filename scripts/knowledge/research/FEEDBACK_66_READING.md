# Node editor interaction and shared utilities

The batch covers 28 articles and 31 supplied figures in the Blender
5.2 User Interface chapter. The [page findings](feedback_66_readings.json)
and [figure audit](evidence/feedback_66_figures_5_2_0.json) record the
review.

- When inserting or swapping nodes, inspect the actual source and
  destination sockets. Compatible links can apply implicit conversions
  that discard components or change how a number is interpreted.
- For reusable node groups, check the tree context, input defaults and
  socket shape. Interface sliders limit editing while linked values can
  exceed their range. A panel toggle needs node logic to bypass behavior.
- Bundle sockets combine named data. Check Exists before using a returned
  default and watch first-occurrence precedence when merging duplicate
  names. Preserve the Type item in typed bundles.
- Closures pass callable logic. Verify the call site's local context,
  captured values and name-matched signature. Review the pass-through
  behavior with the closure disconnected.

The documentation review used the supplied figures. The Arranging
Nodes article also links to an example video. That linked resource was
outside the article and supplied-figure counts for this batch.
