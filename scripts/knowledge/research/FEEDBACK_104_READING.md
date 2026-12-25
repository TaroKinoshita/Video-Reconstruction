# Blender 5.2 Preferences

F104 covers the remaining 18 Preferences articles and 25 distinct supplied figures. [Article findings](feedback_104_readings.json)

## Compare Blender environments

| Symptom | Documented controls to check |
|---|---|
| Cycles uses a different GPU, or the viewport behaves differently | Check **Cycles Render Devices** and the scene render device for computation. Check **Display Graphics** for the OpenGL/Vulkan drawing backend and the Vulkan display device. A backend change requires restart. |
| A textured floor looks soft in the viewport | Check viewport **Limit Size** and **Anisotropic Filtering**. Also check GPU Subdivision if highlights vary after enabling it, because the documented normal and tangent handling can differ. |
| An installed add-on is unavailable | Check that it is enabled, inspect its own preferences and look for activation errors in the console. Check install source and repository separately. A legacy Script Directory needs an `addons` subdirectory and a restart. |
| A duplicate changes when editing another object | Check **Copy on Duplicate** for the data type. Check **Link Materials To** when material ownership matters. The supplied hierarchy diagrams show material links through Object Data and directly through Object. |
| A shortcut does something different | Compare keymap preset, operating mode, input emulation and modifier settings. In the Keymap panel, search by operator name or binding. **Tool Keys** changes whether a binding runs the operation immediately or selects the tool. |
| A constrained transform or expected channel is missing from animation | Check **Visual Keying** and the active keying set. **Only Insert Needed** and **Only Insert Available** can restrict key creation, and Auto Keying has its own defaults. |

## Keep paths, saves, and recovery separate

- **Save Modified Images** can ask, save automatically, or leave image writes manual when saving the blend-file. Also save temporary render and Viewer output when it needs to survive a new render or session.
- **Save Versions** makes numbered adjacent backups from regular saves. **Auto Save** writes periodic recovery copies to the temporary directory. Preferences separately control render outputs, render cache, texture cache, and temporary files.
- **Preferences** and **startup-file settings** have separate resets. Loading factory preferences disables automatic preference saving for the current session. Use the Properties or Preferences search appropriate to the setting, and use the built-in Add-ons or Extensions search inside those sections.

The figures compare UI panels and saved profiles. Some screenshots show labels or settings from a different UI revision. No application preference, add-on, or system configuration was changed.
