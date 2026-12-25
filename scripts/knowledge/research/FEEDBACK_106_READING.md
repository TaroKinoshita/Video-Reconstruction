# Blender 5.2 Getting Started

F106 covers all 16 Getting Started articles and ten distinct supplied figures. [Article findings](feedback_106_readings.json)

## Reproduce an installation or compare versions

| Check | What the local manual documents |
|---|---|
| Windows installation | Match x64 or arm64 to the system. The installer handles Start menu and file associations. ZIP extraction supports side-by-side executables and does not require administrator rights. A separate portable setup keeps configuration with the installation. |
| Linux installation | Official archives support side-by-side versions and require TAR extraction according to the article. Native packages can differ in features. About Blender identifies the active windowing system, which helps when comparing Wayland and X11 behavior. |
| macOS or Steam | The macOS page covers Apple silicon, DMG installation and side-by-side apps. The Steam page covers client-managed installs and updates. |
| Settings after a version change | The initial dialog offers to import the prior version's preferences, startup file, and installed add-ons and extensions. A clean profile can be used to diagnose startup issues related to imported add-ons. Preferences and the startup file have different save and reset scopes. |
| Missing shortcut on a compact keyboard | Numpad emulation reuses the number row and affects its usual bindings. Middle button emulation uses Alt-LMB. Check the keymap and device settings when an instruction produces a different action. |

## Identify context before troubleshooting

Use **Save System Info** to record the exact build, executable path, GPU and driver, Cycles devices, linked libraries, and enabled add-ons. Use **F1** over a control to find the connected manual article when available. Tooltips can identify a disabled control's reason and, with Python Tooltips enabled, expose the relevant API expression. The figures illustrate the editor-selector and color tooltips.

The dated history and platform notes describe the local snapshot. No installation, settings change, or hardware test was performed.
