# Blender 5.2 scripting and extensions

F108 closes the Advanced chapter with 14 English articles and six supplied figures. [Article findings](feedback_108_readings.json)

## Develop and diagnose Blender scripts

- Start with a repeatable script in the Text Editor, use the Console to inspect objects and API values, and consult the Info editor for operations performed in the UI. When promoting a script into an operator, read from the context passed to its execution method so the operation follows the context supplied by Blender or the caller.
- Register tool settings with annotated Blender properties when they must appear in the interface or be saved with a shortcut. Track registered menu callbacks and keymap items for cleanup. Background mode may lack the add-on key configuration, and running the tutorial script repeatedly in the Text Editor can append duplicate menu items.
- In the cursor array example, each object copy shares the original mesh. The loop links the copies into the scene collection and interpolates locations from the cursor toward the original. The last generated copy stops short of the original because the loop index stays below the number of copies.

## Package and validate an extension

- Use the manifest-based workflow for extension distribution. Legacy tutorial metadata and modern manifest metadata belong to different installation workflows. Use relative imports inside the package and test the ZIP through Install from Disk to catch repository namespace and preference identifier errors.
- Keep persistent add-on data in Blender's extension user path. It survives upgrades and is removed on uninstall. Bundle the wheel dependencies, including transitive dependencies, and match the declared platforms to the actual wheels. The saved examples contain an architecture mismatch and conflicting maximum-version link parameter names, which remain flagged in the findings.
- Build and validate the package before testing a repository. A static repository can generate its listing from an archive directory. A dynamic repository can filter by Blender version and platform using the same listing schema.

## Interpret script prompts

When opening a known trusted project with missing scripted behavior, check whether it uses registered Text blocks or Python driver expressions. The figures show the blocked-execution prompt and the preference for Auto Run Python Scripts with excluded paths. This batch reviewed the saved manual and figures. It did not execute Blender scripts, build an extension, or change script permissions.
