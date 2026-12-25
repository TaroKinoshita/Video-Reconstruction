# Blender 5.2 Sculpting brush types and Essentials assets

F99 covers the remaining 27 Sculpting articles and seven distinct supplied figures. The Blender 5.2 Sculpting chapter is now fully reviewed. [Article findings](feedback_99_readings.json)

## Choose by the surface change

| Goal | Documented controls |
|---|---|
| Build a rough form | **Clay** combines volume buildup with a sculpt plane and smoothing. **Clay Strips** uses a square tip and smoother orientation for broader, more deliberate buildup. **Clay Thumb** tilts the forward part of its plane. |
| Thicken a curved part or control buildup height | **Inflate** follows each vertex normal. **Blob** also magnifies the stroke profile outward. **Layer** uses a cap in scene units. Use Persistent to keep strokes on one base and Set Persistent Base when beginning another layer. |
| Cut a crease or shape a hard ridge | **Draw Sharp** defaults to carving with a narrow falloff and does not remesh under Dyntopo. **Crease** combines displacement with pinch and is the documented Dyntopo alternative. **Scrape Multiplane** brings two angled planes together and has separate fixed and dynamic angle behavior. |
| Flatten or fill a surface | **Plane** uses separate Height and Depth ranges. Its inversion can displace away from the plane or swap the ranges. Stabilize Normal controls orientation and Stabilize Plane controls position. Essentials assets such as Plateau and Scrape/Fill are presets using this type. |
| Control softening without unnecessary volume loss | **Smooth** exposes Laplacian and volume-preserving Surface modes. Higher density changes smoothing response. **Relax Slide** rearranges topology with minimal change to the overall shape, while **Density** retessellates locally under Dyntopo. |
| Fit a sculpt to another surface | **Scene Project** targets other visible meshes along the view or brush-plane normal. Set Minimum Distance if a gap is needed, and use Bidirectional to search either way for a nearby intersection. |

## Keep geometry, displacement, and color operations distinct

- **Erase Multires Displacement** removes detail from the displacement layer. **Smear Multires Displacement** moves detail across the surface with Drag, Pinch or Expand while retaining the base mesh. Both references describe Apply Base as useful preparation. **Draw VDM** instead deposits three-direction image displacement and requires Area Plane mapping. The supplied VDM example depicts forms with overhangs.
- **Sculpt Paint** changes the active Color Attribute. Strength sets overall opacity, and Flow sets paint applied per stroke sample. Wet Mix, Wet Persistence and Wet Paint Radius control how existing surface color is picked up and retained. **Smear** moves painted color, and **Blur** smooths the color transition.
- **Mask** protects the surface through grayscale weights. **Draw Face Sets** assigns groups and Ctrl continues the set beneath the cursor. Shift relaxes the set boundary by moving underlying geometry.

The six Essentials shelf images illustrate the asset families. The asset catalog labels Blur as a Paint preset while the type reference separately lists Blur. Check the active brush type when that discrepancy affects a workflow. This batch uses the manual and figures; brushes were not exercised in Blender.
