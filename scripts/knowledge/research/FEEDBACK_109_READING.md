# Blender 5.2 troubleshooting

F109 covers the full Troubleshooting chapter, with 29 English articles and five supplied figures. [Article findings](feedback_109_readings.json)

## Recover work and isolate crashes

- After a crash, check File > Recover > Auto Save. Use the detailed file list to compare modification dates and save the recovered project under a new name. A previous explicit save can be available as a numbered backup such as `.blend1`. Recover Last Session reads the `quit.blend` written on normal exit.
- To isolate a startup or repeatable crash, launch the same Blender executable from a terminal and compare the behavior with factory settings. For a memory-related crash, track the process memory and review undo and display settings that affect memory usage.
- Record the Blender build and exact actions leading to the crash. Windows may produce both a file named after the project and a stack trace referenced in debug output. The manual also describes macOS diagnostic reports and the Linux temporary-directory crash file.

## Distinguish viewport, camera, and driver symptoms

- Jagged patches in the viewport can come from depth precision. The three viewport figures show the model before and after the artifacts and in Edit Mode. Test a narrower viewport clipping range. If geometry disappears only in Camera View, compare it against the camera's own clipping range.
- Use Frame Selected or Home when navigation loses the scene. When zoom stalls near an orbit center, use View Dolly or Walk/Fly, or enable Auto Depth and Zoom to Mouse Position for navigating interior scenes.
- Identify the adapter and graphics driver in Save System Info. On a dual-GPU laptop, comparing the active adapters can isolate a device-specific issue. Use the EEVEE or Cycles documentation for engine-specific render errors. The hardware pages repeat legacy OpenGL and driver guidance, so use the graphics backend, operating system, and Blender build to judge its relevance.

## Identify native imports and network failures

- For a failed native add-on import, find the failing module near the end of the traceback. Check the operating system, architecture, and bundled Python version for the native binary, and investigate duplicate libraries on Windows when the error indicates a DLL load problem.
- A managed network can block access to the extensions platform. The snapshot describes one HTTP 403 case caused by managed SSL or network policy. Confirm that cause before asking the administrator to resolve it.

This checkpoint used the saved manual and its supplied figures. It did not change graphics drivers, run Blender, or reproduce a crash.
