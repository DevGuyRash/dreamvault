# DreamVault

MachineDreamsTV’s creative library for videos, games and reusable work. Give a subject one home and keep its references, editable sources, exports and usage notes together. Projects can point to that home from their own notes.

## Using published models

For releases marked **[DreamVault Asset License 1.0](licenses/DreamVault-Asset-License-1.0.md)**, you can modify the models, sell games that use them and monetize videos featuring them. Name MachineDreamsTV and DreamVault in the game credits, video description or another accessible place. Include the link below wherever the format supports links. A single credit covers all DreamVault models in your project.

> Models by MachineDreamsTV — DreamVault — https://github.com/DevGuyRash/dreamvault

You can share reusable model files for free with credit, a link back, the same license, the relevant notices and a note about any changes. Selling the models, even modified or in a paid pack, is prohibited. See the full license for details. It applies only to files identified in the release notice. It grants no rights to the repository’s tooling or unmarked files.

## Drop files and tell an agent what they’re for

Run `python3 vault.py init` once per storage location (Python 3.10+, no packages). Drop loose files or complete folders into `holding/`. Wait for transfers to finish. For example, tell an agent working in DreamVault:

> Sort the river shoot. The angle photos are character references for River, the River rig folder is the Blender source, and the voice takes belong to the YouTube pilot. Leave the rest for later.

The agent chooses routes using that context. Nothing runs in the background. Check what’s available with `python3 vault.py sort` and search the catalog with `python3 vault.py find river`. Omit the search term to list everything.

**Storage matters.** This GitHub repository is public. The default `holding/` and `vault/` live beside this README and are ignored by Git, including the catalog. Git won’t back them up. Back up both folders separately, test restoring them and keep them clear of checkout deletion and Git cleanup commands that remove ignored files. For a large library, set `DREAMVAULT_HOME` to an absolute path on a backed-up volume outside any checkout in the environment used by both you and your agents, then run `init` there. Changing the setting only selects a location. It doesn’t migrate existing data.

## Where things go

Use `vault/<collection>/<kind>/<name>/<role>/`. The first three segments identify the item. Use lowercase words joined by hyphens for routes. Choose new kinds and roles as needed. The CLI preserves the original names during moves. [Agents organizing a drop](AGENTS.md#organizing-holding) also sort its contents, simplify the folder tree, rename files where useful and update references.

```text
holding/
vault/
  library/                         reusable across productions
    characters/base-body/source/    our own body, shared by characters
    characters/river/
      asset.md
      references/turnaround/
      source/
      exports/godot/
      exports/unreal/
    audio/forest-dawn/recordings/
    shaders/water/source/
    physics/cloth/tests/
    engines/sparrow/source/
    props/acme-street-pack/source/  someone else's pack, unchanged
  projects/                        specific to one production
    youtube/pilot/audio/
    youtube/pilot/footage/
    games/night-run/source/
    games/night-run/deliverables/
```

These are examples. Sorting creates folders on demand. Every new item gets an editable `asset.md` at its root. Add aliases, shot angles, source links, credit, rights evidence, tool versions, entry files and dependencies as they become known. Record different permissions per file or group when they differ. Use paths like `library/characters/river` to link items. Search reads paths and cards only, so a large video never needs to be opened to find its subject.

Keep linked files together in one folder, including relative textures, glTF buffers, Unity metadata and sidecars. A folder moves intact. Include all dependencies inside it or record external dependencies in the card. Keep rebuildable caches and scratch renders outside the archive. For actively developed code, record the upstream repository and revision with the item or keep a clean source snapshot. Keep text shaders, scripts and project settings editable.

## Packs and assets from others

The vault can hold material we didn’t make. Store a pack when our work builds on it or when it could be hard to get again. Otherwise a link in the card of the item that mentions it is enough.

Give each pack its own item and keep the original unchanged in its `source/`. Work on a copy inside the item that uses it. In the pack’s card, record the makers, version, download address, date, checksums and the items that build on it. Add the license, where it’s stated, and what it says about commercial use, credit, changes and redistribution. Settle those terms before building on the pack.

Git ignores the vault, so storing a pack doesn’t publish it. To release something made from a pack, use the manual process in [Sharing and verification](#sharing-and-verification) and name the pack and its terms in the notice.

## One base body for many characters

`library/characters/base-body/` holds our own human body. Characters made from it share one mesh layout: the same points in the same order, with the same faces and UVs. Clothing, rigs, poses and textures can then move between characters with some fitting, instead of being made again.

- **Make a character** by moving the points of a copy, never by adding, removing or reordering them. If a likeness was sculpted separately, lay the base body’s mesh onto the sculpt and bake the fine detail into maps.
- **Keep what’s worn separate.** Hair, clothing and accessories are their own objects, fitted to the body underneath, so they can come off and be reused.
- **Record the version.** The base body’s card says which version is current and whether its layout is locked. Each character’s card says which version it uses. Changing a locked layout makes a new version, and existing characters stay on theirs until someone moves them over and checks the result.

Creatures, very stylized figures and crowds with tight budgets can have a base of their own.

## Masters, exports and game copies

Give reusable work one editable master. Let each game choose when to adopt an update. For example, River can appear in two games with different textures and performance budgets.

| Role | Example | What changes here |
| --- | --- | --- |
| Master | `library/characters/river/source/river.blend` | Shared modeling and rigging work at full quality |
| Export | `library/characters/river/exports/godot/v003/river.glb` | A versioned snapshot for a target engine. Record the source revision or saved source snapshot and export settings in River’s card. |
| Game copy | `night-run/assets/characters/river/river.glb` in the actual game project | The version adopted by that game, alongside its local materials, import settings and overrides |

For a game copy, copy the export and its dependencies into the project following its conventions. Avoid live links to a changing master. Record the library path, export version or checksum, destination and local changes in the project’s dependency notes or `projects/games/night-run/asset.md`. A project stored elsewhere needs only a reference in the vault. There’s no need for another copy here.

When the master changes, make a new export version. Retain each export for as long as any project depends on it. To upgrade a game, check for local edits, preserve its overrides and verify the result in the game before updating its notes. A change made just for one game stays there unless deliberately brought back to the master. The sorter moves incoming files only. It doesn't create, synchronize or upgrade game copies.

## Sort by purpose

For a drop under `holding/river-shoot/`, preview the exact moves with this command.

```sh
python3 vault.py sort --from river-shoot \
  --to library/characters/river/references/turnaround 'angle-*.JPG' \
  --to library/characters/river/source 'River rig' \
  --to projects/youtube/pilot/audio 'voice-*.wav'
```

Change `sort` to `apply` to move. Omit `--from` for loose drops in `holding/` or use a nested path like `--from shoot/day-1` to sort inside a batch. Each `--to` takes a destination and one or more quoted, case-sensitive filename patterns matching immediate children. Exact filenames take priority over patterns, including names with brackets. Use `[-]` for a literal leading hyphen in a pattern. A leading dot requires an explicit leading dot in the pattern. Keep the drop unchanged between preview and apply, as patterns are evaluated each time. Work with one writer at a time.

Unselected entries stay put. Unmatched patterns, overlapping selections, links in selected bundles and existing targets stop the plan before moves. Resolve a name conflict by choosing a distinct role subfolder such as `source/take-02`. Both trees must be on the same filesystem. Moving loose files requires hard-link support. An interruption or filesystem error can leave a partially moved batch or two names for one file. Inspect both locations and preview the remainder before retrying.

## Sharing and verification

For an intentional public release, prepare a reviewed copy under `published/` with its license and credits. Check source redistribution separately from permission to use an asset in a finished video or game. Keep private notes, personal references and unscreened originals out of releases.

For a MachineDreamsTV release under the [DreamVault Asset License 1.0](licenses/DreamVault-Asset-License-1.0.md), include the unchanged license and a notice in each download. Identify the rights holder by name or publishing name, list the covered files and identify any exceptions with their own terms. Removing a release or publishing a new license later leaves existing grants in place.

For original files entirely covered by this license, run the following from the repository root. Replace the example source folder and list each approved file relative to it, including dependencies. Keep the source folder outside Git staging.

```sh
python3 vault.py package lantern-v1 vault/library/props/lantern/source lantern.blend lantern.glb textures/brass.png
```

This creates `published/lantern-v1.zip` in the checkout, even with external vault storage. The ZIP includes only the named files, the unchanged license and `NOTICE.txt` with the rights holder, credit, link and covered paths. The command checks the ZIP and prints the notice. It won't overwrite an existing release, commit or upload. Give each separate download its own package. Use a new name for a new version.

For manual releases, include the same license and a `NOTICE.txt` in every download. Use the [credit above](#using-published-models) and a statement like the following.

> MachineDreamsTV releases `lantern.blend`, `lantern.glb` and `textures/brass.png` under the enclosed DreamVault Asset License 1.0. The preview image is excluded.

Use the manual process for mixed releases or redistributions that need additional notices. List exclusions and their applicable terms, preserve original notices and identify modifications. Use a bundle if a raw file cannot carry its notices. Verify the actual contents against the approved list, compare the enclosed license with the original and include the credit and link in the download listing. Check the public download after publishing.

Use `git lfs install --local` in a fresh checkout before staging media. Run `git check-attr filter -- published/path/to/file` and `git lfs status` before committing. The LFS patterns cover common lowercase binary formats. Add missing patterns with `git lfs track` before staging, including uppercase variants when needed to preserve references. Check [GitHub’s per-file limits](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-git-large-file-storage) before planning a release. Text metadata, code, glTF JSON, USDA and MTL remain diffable.

Run `python3 -m unittest discover -s tests -v` with Git and Git LFS installed. Tests use temporary storage.
