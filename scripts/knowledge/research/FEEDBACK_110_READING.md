# Blender 5.2 contribution, glossary, and index review

F110 reviews the final 33 pages in the saved English Blender 5.2 manual and 13 supplied figures. The Contribute chapter accounts for 26 pages. The remaining seven are the home page, glossary, generated index, version archive, license, search, and 404 pages. [Page findings](feedback_110_readings.json)

## Maintain versioned documentation

- The browser editor suits focused corrections. A local checkout supports RST previews, reference checks and larger changes. Match the Blender build to the behavior under review when documenting a feature change.
- Blender's manual uses distinct RST roles for menu paths, shortcuts, glossary terms, and explicit section links. UI help can link directly to RNA labels for operators and properties. The icon reference catalogs 768 identifiers for the inline icon role.
- Keep operator context, panel hierarchy, property dependencies, and node inputs, properties, and outputs explicit. Preserve source paths and locale mappings during maintenance. The translation contribution guide describes Weblate and a local PO preview workflow, while the separate new-language guide contains direct repository submission steps.

## Resolve terms and references for reconstruction

- Use the glossary to distinguish straight and premultiplied alpha before compositing or exchanging renders. Color in fully transparent pixels can be lost when converting from straight alpha. Scene-referred and display-referred values serve different stages of the color pipeline.
- Keep material detail, geometry, and transforms distinct in search queries. Bump and normal maps change shading, while displacement acts on the mesh. The object origin defines local space, while the pivot controls the point around which a transform is performed.
- For animation and rigging references, use Action and F-Curve for animation data, rest pose and pose bone for rig state, and FK or IK for chain control. Use the generated index to resolve labels that appear in several chapters, then consult the feature page for the applicable workflow and constraints.

## Coverage

The reading ledger covers all 2,361 pages in the saved snapshot. The final batch includes twelve chapter illustrations from the manual home and a Windows Python installer figure from an older release. Coverage measures the saved text and supplied figures. Runtime checks and recipe validation have separate evidence records. [Progress and scope](PROGRESS.md)
