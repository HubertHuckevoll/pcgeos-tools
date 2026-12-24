# Ensemble startup and updates - handoff for the next chat

## Start here

Read the local AGENTS.md first. Check the current branches, the source files and Appl/EnsUpd/PROGRESS.md. The progress file currently describes older UI work. Reconcile it before implementation. Keep GEOS stopped. Use the existing host tests and aihelp.py. Ask the user only for decisions that the source and this handoff cannot resolve.

The user wants one stable start command per platform, two independent component ZIPs and one combined installer ZIP. No extra release archive, ACTIVE.TXT, directory renaming or dependency on another component's source tree. No compatibility requirement for earlier unreleased EnsUpd designs. Preserve user files and settings. The design below is agreed in principle. The launcher redesign has NOT been implemented.

## Package ownership and files

1. PC/GEOS builds the standalone DOS ZIP. Put stable ENSEMBLE.BAT in the ENSEMBLE root. Keep GSETUP.EXE, GSETUP.BAT, GINST.BAT, GACT.BAT, BOOT and SETUP under FREEGEOS/<geosTag>/. The stable launcher replaces the current root SETUP.BAT. Remove the copy of ENSEMBLE.BAT from the FreeGEOS activation payload so activation cannot overwrite the running launcher. Check other build targets before changing shared templates.

2. Basebox builds its existing pcgeos-basebox.zip. Put ensemble-run.sh, ensemble-run.cmd, ensemble-linux-deps.sh, basebox.launch.templ.conf and the four platform binary directories together under ENSEMBLE/BASEBOX/<boxTag>/. Each version carries its own launch logic, also for downgrades. Resolve paths from that directory. The host scripts must work with a relocated installation. No .update launcher files. No Basebox-specific scripts in PC/GEOS.

3. pcgeos-packaging merges the two archives into the combined Ensemble ZIP. Supply stable ensemble.sh and ensemble.cmd and the initial user-editable basebox.conf in the ENSEMBLE root. Validate the archive layout. Do not edit files in the version directories. Do not generate inner launchers, add Basebox text to the GEOS payload or generate a first-install update marker. A clean package has exactly one version of each component.

4. EnsUpd downloads the same individual component ZIPs directly from the service URLs. Never install the combined ZIP through EnsUpd. Retain the stable root launchers and user configuration. Install only the required version directories. Keep earlier versions for a switch back. Validate existing files before reuse.

## One start command per platform

- DOS: ENSEMBLE.BAT -> selected FREEGEOS/<tag>/GSETUP -> LOADER.EXE after success. Preserve loader arguments. No separate user setup command.
- Linux and macOS: ensemble.sh -> BASEBOX/<tag>/ensemble-run.sh -> Basebox -> DOS ENSEMBLE.BAT.
- Windows: ensemble.cmd -> BASEBOX/<tag>/ensemble-run.cmd -> Basebox -> DOS ENSEMBLE.BAT.
- Keep the outer launchers small. Select a version, handle any pending request and delegate. The inner host launcher selects the platform binary, prepares the runtime configuration, passes BASEBOX_RELEASE_TAG to DOS and calls ENSEMBLE.BAT from the Ensemble root. Do not call SETUP.BAT and LOADER.EXE separately in Basebox.
- On first start use the sole valid version directory for each component. With several candidates and no valid selection, stop with a clear error. Never sort tags or infer a version from timestamps.
- For normal DOS startup use [gfs] bootstrapPath in GFS.INI as the active distribution. GSetup writes this file during installation or activation. It can contain a relative or absolute path. A manual FREEGEOS/<tag>/GSETUP ACTIVATE must still work without an update marker. A normal start must not undo the manual selection.
- For normal host startup the proposed source is the existing generated BASEBOX/basebox.launch.conf. Keep a machine-readable comment such as # BASEBOX_VERSION=202BETA1. Read it before regeneration. Preserve the selected default across a temporary BASEBOX_BUILD override. Pass the actually running tag to DOS. Do not edit basebox.conf. Define safe behavior for a conflicting override during a pending update.
- Classic DOS COMMAND.COM cannot use CMD extensions such as SET /P or FOR /F. Determine the smallest reliable DOS mechanism for directory selection and reading GFS.INI. Inspect Tools/gsetup/gsetup.c first. Do not assume a batch-only implementation is possible. Check DOS 8.3 names, path limits, environment space and return codes.

## One temporary update request

Only EnsUpd creates UPDATE.BAT, in the Ensemble root. Publish it last by renaming a complete, closed temporary file on the same volume. Use one exact filename case on all host systems. The following example describes the proposed interface. It is not a tested batch implementation.

    @echo off
    rem Ensemble Update - Pending activation
    rem The outer host launcher reads the BASEBOX comment before DOS starts.
    rem It selects the required Basebox directory for this update.
    rem DOS ignores that comment. Do not edit this file or run it directly.
    rem ENSEMBLE.BAT removes this file only after successful activation.
    rem BASEBOX=BLD573
    if not "%ENSUPD%"=="1" goto END
    call FREEGEOS\BLD1765\GSETUP ACTIVATE
    :END

- For PC/GEOS alone omit the BASEBOX directive. Keep useful explanatory comments in the generated file. Use ASCII, DOS CRLF and a final newline. Validate both tags before inserting them. Generate a fixed command from validated data. Never copy a batch command from a server response.
- Before DOS starts, the outer host launcher reads only the exact rem BASEBOX=<tag> directive as data. Never execute UPDATE.BAT on the host. Reject malformed or duplicate directives, invalid paths and missing targets. Without the directive keep the current Basebox selection.
- ENSEMBLE.BAT calls UPDATE.BAT only when present. Set a temporary guard for this call and clear it on all paths. The guard prevents accidental double-clicks or direct calls under DOS and Windows. It is not a security boundary. Capture the activation result before cleanup. Verify that GSetup returns a reliable result through the entire call chain. Today its batch error paths share a cleanup label.
- Delete UPDATE.BAT only after successful activation. On failure stop before LOADER.EXE and retain the request for retry. Check that the selected Basebox is actually running before consuming a combined request, including a direct DOS start. A crash after host selection or after writing GFS.INI must allow a safe retry. Avoid updating persistent selection on a temporary override.
- Replace update.txt, SETUP.BAT.update, launcher .update files and the current ENSUPD.1 script replacement transaction. Retire ENSUPD.VER only with an equivalent check of installation layout and HostFS root identity. Keep HTTPS validation, ZIP safety, CRC checks, cancellation, cleanup and protection against concurrent pending updates.

## Current implementation and differences

- ~/pcgeos is on GeoPulse at 11ecb7d78. The single endpoint, tag comparison, UI, uppercase INI tag and Basebox dependency are implemented. The files Appl/EnsUpd/plan.md, test.md and the product-setup wiki still describe parts of the old activation contract. Update them with the implementation.
- Appl/EnsUpd/package.h currently requires ENSUPD.VER, replaces SETUP.BAT and both active host launchers, and uses ENSUPD.1 plus UPDATE.TXT. It expects launcher files outside the version directory. Change these assumptions and the tests. Keep the existing HostFS 32-byte filename handling for the long shader name. The inner launcher must expand that name and restore Unix execute permissions.
- Tools/build/product/bbxensem contains bbxensem.filetree, Template/SETUP.BAT, Template/ENSEMBLE.BAT, gsetup/gsetup.bat and Scripts/buildbbx.pl. Today GSetup checks for GEOS.INI or GEOSEC.INI, GFS.INI and update.txt. It does not compare the requested and active paths. Explicit ACTIVATE leaves the marker alone. GACT.BAT appends the DOS Basebox tag to the root VERSION.TXT. Keep the version payload unchanged.
- ~/pcgeos-packaging main and bluewaysw/main were both c8c8715. This version still generates .update launchers and update.txt. It lacks ENSUPD.VER and DOS tag propagation. Its Tests/version.pl fails because add_basebox_version uses the wrong regex group. Remove that payload mutation and replace the test. The earlier fork commit 3945896 contains useful fixes for tag propagation, long filenames and execute permissions. Do not restore its entire recovery scheme.
- ~/pcgeos-basebox contains binaries only. The public source is https://github.com/bluewaysw/pcgeos-basebox. The release step that assembles all platforms into one ZIP has not been located. Coordinate this change with the maintainer. Previously inspected Beta and CI ZIPs contained versioned binaries only. Recheck before relying on live packages. Do not send messages or publish changes without permission.
- ~/EnsUpdTest still uses the former packaging fork. ~/EnsUpdTestPrevious is a backup. Preserve both and the matching keys under ~/.local/share. GeoPulse/Test/stage.py in pcgeos-tools currently injects unversioned scripts from packaging. Update staging to mirror the new component ZIPs. Do not treat the old staging result as validation of the new contract.

## Existing offer and test contract

Use https://service.bluewaysw.de/pcgeos/update/latest with channel, language, platform and the known local versionTag. The JSON fields are versionTag, language, platform, url, versionTagBasebox and urlBasebox. Ignore buildNo and buildNoBasebox. No hash or second endpoint. PC/GEOS versionTag equals the uppercase DOS distribution name and the tag in BOOT/NET.INI. Ignore the human-readable GitHub release name.

Only a different PC/GEOS tag starts an update. Include Basebox only if applicable and different. Show only PC/GEOS tags and highlight any difference in green. Explain compatibility failures in the multiline status area. Native DOS startup is required. Native DOS online updating remains outside the current PM32 Basebox HTTPS and HostFS implementation.

Test Release 600/202, Beta 600BETA1/202 and Latest BLD1765/BLD573 in both directions. Check clean install, normal restart, manual ACTIVATE, no-op checks, both update types, interrupted activation, direct UPDATE.BAT execution, overrides, duplicate or unsafe tags and preservation of user files. Verify DOS and Windows behavior separately. Do not claim runtime tests if only host checks ran.

## Next step

Inspect the actual DOS startup and return path first. Specify the smallest reliable activation and retry contract before coding. Then implement the component layouts, packaging, EnsUpd and matching fixtures together. Keep the user informed of any external Basebox build dependency.
