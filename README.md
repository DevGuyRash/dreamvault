# DreamVault

MachineDreamsTV's versioned archive of 3D models and their supporting assets. Store each model in a clearly named directory with its source scene, generated exports, textures, and any useful provenance or license notes together. Use lowercase file extensions so the Git LFS rules work consistently.

Git LFS tracks the large asset formats (including Blender, GLB, FBX, OBJ, binary geometry, scene caches and raster textures). Text metadata, Markdown, glTF JSON, USDA and MTL remain ordinary Git files; separate glTF `.bin` buffers are stored in LFS. Add new binary formats with `git lfs track '<pattern>'` and commit the updated `.gitattributes` alongside the assets.

Run `git lfs install --local` once in this repository and `git lfs status` or `git lfs ls-files` to inspect asset tracking. Blender backup copies are ignored. Keep only assets you intend to version; this repository has no build or release pipeline.
