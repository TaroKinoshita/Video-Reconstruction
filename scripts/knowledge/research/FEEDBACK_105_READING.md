# Blender 5.2 legacy Texture Nodes

F105 covers all 44 Texture Nodes articles and 47 distinct supplied figures, completing the Editors chapter. [Article findings](feedback_105_readings.json)

## Identify which texture system the file uses

The Texture Node Editor works on legacy Texture data-blocks. Open the editor manually, choose **Brush** as the texture type, and enable **Use Nodes** to inspect or edit the tree. The supplied introduction shows a Checker and Magic texture combined through Multiply and connected to Output.

For an object material, World environment, or Freestyle Line Style, consult the corresponding Shader Editor context. The manual lists brushes, particle influence, Displace, and fire/smoke emission as legacy texture consumers. It specifies that **Displace and fire/smoke use built-in legacy textures and do not support node-based legacy textures**.

## Read the graph in order

1. **Identify the source.** Coordinates supplies local geometry coordinates relative to the bounding box. Image selects an image data-block. Texture references another built-in or node-based Texture, with Color 1 for white and Color 2 for black when remapping grayscale.
2. **Check the sampling coordinates.** At evaluates the input at the supplied position. For images its X and Y range is -1 to 1. A fixed input coordinate produces a constant sample. Rotate takes turns around an axis, while Scale and Translate take separate components for each axis.
3. **Check color and scalar conversion.** RGB to BW gives luminance, while Separate Color chooses specific model components. Color Ramp can map intensity to color and alpha, and Value to Normal derives a normal from height using its Nabla offset.
4. **Identify the evaluated output.** A Viewer connection previews an intermediate stage. Output receives the resulting Texture color. A graph may use groups to hide subgraphs and linked Texture data-blocks for reusable sources.

Checker and Bricks have their own socket descriptions. For the other nine procedural generators, the individual pages refer to the corresponding built-in legacy texture and include a node screenshot. Their family index documents that the two color remapping inputs do not function for Magic.

Several shared color and converter pages use Compositor, Shader or function-node illustrations. The RGB Curves reference explicitly limits Tone and Black/White Levels to the Compositor. Those examples establish the behavior in their own editor and should not be used as evidence for control availability in a legacy Texture tree. No Blender node graph was executed.
