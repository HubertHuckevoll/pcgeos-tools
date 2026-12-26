# Product setup and activation

Each component supplies setup outside its version directory. The stable
ENSEMBLE.BAT CALLs FREEGEOS/SETUP.BAT when present and requires GEOSSETUP=1,
GFS.INI and its loader before it removes setup. Without setup it loads GEOS
directly. /START, distribution search and UPDATE.BAT are removed. Manual
FREEGEOS\tag\GSETUP ACTIVATE remains available.

The distribution setup installs only without GEOS.INI or GEOSEC.INI. With
a user INI it calls ACTIVATE. GFS.INI without either user INI stops setup.
GSETUP.EXE checks bootstrap files before the batch runs. GSETUP.BAT receives
the distribution, free drive, temporary result name and optional mode.
COMMAND.COM can return zero after a batch error. Only success writes OK
to the result file; GSETUP.EXE checks and removes it. Generated scripts
use /COPY to check writes and close errors.

The bootstrap contract is the 19 nonempty regular payload files in
Tools/gsetup/gsetup.c:CheckDistribution, including VERSION.TXT and all
supplied BOOT filesystem drivers. GSetup keeps EC/NC filename selection.
Appl/EnsUpd/package.h:RequiredFile and pcgeos-packaging/pack-ensemble.sh:
extract_component require the NC names. The two outer DOS startup files
are separate layout requirements. pcgeos-tools/GeoPulse/Test/validation.py
checks list equality and rejection before setup publication.

The generated GINST.BAT copies its primary user INI last. Its presence
selects activation on the next start. Tools/gsetup/gsetup.c:CopyFile stages
root GEOS.INI and GEOSEC.INI until reads, writes and both closes succeed.
Replacement preserves attributes and uses backup/rollback; read-only user
INIs are not replaced. A failed rollback keeps and reports the old backup.
Separate DOS renames do not give automatic power-loss recovery.

EnsUpd processes GEOS and then Basebox when required. Each ZIP is
downloaded, checked in private staging, closed and deleted before the next
component starts. ZIP removal failure stops preparation. CommitUpdate
runs only after all required components pass. See ensupd.goc, MSG_EU_INSTALL.

EnsUpd keeps scripts in private ENSUPD staging outside the GEOS and BASEBOX payload directories.
It moves DOS setup to FREEGEOS/SETUP.NEW, publishes Basebox setup through
setup.sh.new and setup.cmd.new, then renames SETUP.NEW to SETUP.BAT last.
The host launchers ignore Basebox setup while SETUP.NEW exists. Locked
recovery removes guarded host scripts and deletes SETUP.NEW last. A pending
SETUP.BAT blocks a new update. See Appl/EnsUpd/package.h (ExtractTree,
CommitUpdate, RecoverSetup), ensupd.goc (MSG_EU_INSTALL) and
pcgeos-packaging/templ/ensemble.sh and ensemble.cmd.

Host setup writes one # BASEBOX_VERSION=tag selection comment to
BASEBOX/basebox.launch.conf. The outer launcher checks setup's exit status
and selection before removing both host setup scripts. Inner Basebox
launchers must retain this comment when generating runtime configuration
and pass their actual BASEBOX_RELEASE_TAG to DOS. The future maintainer
component is still required to test that interface. EnsUpd reads the tag
from the running DOS environment.

SDK targets use the same EC/NC setup templates but do not supply the
packaged host launchers and saved Basebox selection. EnsUpd checks that
layout with EnterRoot before loading HTTP or requesting an offer. Rejected
automatic checks quit silently; manual checks show NeedLaunch. Installation
rechecks EnterRoot before locking, staging or publication. See
Appl/EnsUpd/ensupd.goc, MSG_EU_CHECK and MSG_EU_INSTALL, and package.h,
EnterRoot. The updater geode build type does not select release packages.

See Tools/build/product/bbxensem/Template/FreeGEOS/SETUP.BAT and
ENSEMBLE.BAT, Tools/gsetup/gsetup.c (CheckDistribution),
Tools/build/product/bbxensem/Scripts/buildbbx.pl
(GenerateFreeGEOSSetupCopyScripts), and
~/pcgeos-tools/GeoPulse/DistributionSetup.md. The host publication test is
~/pcgeos-tools/GeoPulse/Test/publication.py. A successful host simulation does not prove
HostFS runtime behavior.

An internal SST_RESTART reloads the GEOS loader in the same DOS session.
It skips both launchers. See Library/Kernel/Sys/sysMisc.asm (SysShutdown)
and Library/Kernel/Dosappl/dosapplMain.asm (DosExecRestartSystem).

## Desktop directory at startup

The Basebox autoexec calls ENSEMBLE.BAT. The generated `GINST.BAT` creates the local
`DESKTOP` directory during installation. Activation copies bootstrap
files and writes `GFS.INI`. It does not rerun the install script.

ISDesk uses `SP_TOP` plus `DESKTOP`. `NDInitDriveLinks` tries to create
the local desktop and Computer directories if it cannot enter them.
A failed `FileSetCurrentPath` leaves the previous thread path active.
Check the retry before cleaning up drive links or creating Computer.
`NDInitDesktop` also tries to create the desktop directory before it
creates links. The directory can exist when the metadata write fails.
See `Appl/FileMgrs2/CommonIS/cNewDeskConstant.def`,
`Appl/FileMgrs2/CommonDesktop/CMain/cmainInit.asm`, and
`Library/Kernel/File/filePath.asm` (`SetCurPath`).

`Tools/build/build/fileutil.pl:MakeDir` generates `@DIRNAME.000` when
the supplied name differs from its lowercase DOS name. An uppercase
`INSTALL` in `layoutInstallRoot` creates a staging label that `GINST.BAT`
can copy to `SP_TOP`. The FreeGEOS `fg.build` uses lowercase for its
plain directory names, including `versionTag` and the paths under `FG`.
A clean build creates uppercase DOS directories without labels for these
names. Use lowercase when you override these settings. The generated
setup batches still copy labels from payload subdirectories.

## ISDesk folder state at SP_TOP

ISDesk builds with `SMARTFOLDERS` (`Appl/FileMgrs2/ISDesk/local.mk`).
`NDPrimaryClose` sends `MSG_FOLDER_CLOSE_AND_SAVE`. `FolderCloseAndSave`
sets the current directory to the folder and calls `ShellCreateDirInfo`.
On SBCS builds this creates the hidden VM file `@Directory Information`,
with the DOS name `@DIRECTO.000`. Its map block stores window geometry
and display options. `FolderSaveIconPositions` can also write icon
positions to this file. See `CommonIS/CDeskDisplay/cNDPrimaryClass.asm`,
`CommonIS/CFolder/cndfolderClass.asm`, and
`CommonDesktop/CFolder/cfolderPlacement.asm` under `Appl/FileMgrs2`.

`CommonDesktop/CUtil/cutilUtil.asm:UtilCheckDirInfoCommon` permits writes
to writable, fixed standard paths, including `SP_TOP`. The parser can
return `SP_TOP` for paths with an unmatched suffix. To identify only the
root, also check that the suffix is empty. See
`Library/Kernel/File/filePath.asm:FileParseStandardPathReal`.

An explicit `SP_TOP` passed to `FileConstructFullPath` uses
`KLV_topLevelPath` and `topLevelDiskHandle`. Other entries in the
`SP_TOP` search path, such as BOOT and `GFS:\FG`, do not replace
this local root. This also applies when BaseBox mounts the installation
on a DOS drive. See `Library/Kernel/File/filePath.asm`
(`FileConstructFullPath`, mode 2) and `Loader/path.asm`
(`ParseCmdLineStdPaths`).

For a local path under SP_TOP, FileConstructFullPath with SP_PRIVATE_DATA
uses the standard directory name from StandardPathStrings. SP_PRIVATE_DATA
is a direct child of SP_TOP. This builds the local path without searching
other standard path entries. See Library/Kernel/File/filePath.asm
(mode 2 and CopyStandardPathComponents) and fileVariable.def.

## BaseBox startup paths

Start BaseBox with ENSEMBLE as its working directory. Use
`mount c .. -t dir` to mount the parent directory. Select drive C
and use `cd \ENSEMBLE` before you call ENSEMBLE.BAT. With the
-pr option, BaseBox resolves the path from the last configuration
file. If that file is in ENSEMBLE/BASEBOX, .. points to ENSEMBLE
itself. See MOUNT::ApplyRelativePath in src/dos/programs/mount.cpp.

For a directory mount, BaseBox keeps the path spelling it received.
`MOUNT` can list `..\` without showing the resolved host directory.
Use the process working directory and a DOS file check to verify a
relative mount. See `MOUNT::MountLocal` and `localDrive::localDrive`
in `src/dos/programs/mount.cpp` and `src/dos/drive_local.cpp`.
The Windows wrapper logs the launch request. BaseBox writes its initial
`Current dir` diagnostic to standard error before applying `--working-dir`.
See `main` and `init_logger` in `src/main.cpp`.

On a BaseBox directory mount, the OS/2 FSD can use its host long-name
path when the host accepts function 71h. With long names available,
`DOSPathOpCreateDir` sends the native name with the original case.
Without long-name support, the driver uses DOS 8.3 names. See
`Driver/IFS/DOS/OS2/os2Lfn.asm`, `os2HostFs.asm:OS2HostFsInit`,
and `Driver/IFS/DOS/Common/dosVirtual.asm`
(`DOSVirtMapCheckComponentIsValidDosLongName`).

## DOS setup drive mapping

`Tools/gsetup/gsetup.c` passes the distribution directory, a free drive
letter (or `-` when none is available), a result filename and then the user arguments to
`gsetup.bat`. The generated `GINST.BAT` and `GACT.BAT` already take the
source drive as their first argument. `GACT.BAT` also receives the original
absolute distribution directory as its second argument. No fixed drive
letter is required.

Drive selection scans C: through the DOS drive-table limit. INT 21h/AH=19h
gets the current drive; AH=0Eh reselects it and returns the limit. FreeDOS
returns `lastdrive` (`FDOS/kernel`, `kernel/dosfns.c:DosSelectDrv`);
DOSBox-staging returns `DOS_DRIVES` (`src/dos/dos.cpp`, case 0x0e).
INT 21h/AX=4409h checks assignment without reading media. Only error 15
means unassigned; other errors do not make a drive safe to use.
The internal `/CHECKDRIVE X:` launcher mode returns 0 for unassigned,
1 for assigned, and 2 for an unknown result or invalid argument.

The batch flow tries EMUDRV, SUBST and SWSUBST, then checks real setup
files through the mapped drive. A failed attempt must release its drive
before the next command runs. Cleanup uses the command which created the
mapping. DOSEMU's removal form is `emudrv -d X:`
(`dosemu2/dosemu2`, `src/dosext/builtins/lredir.c:emudrv_main`);
SUBST and SWSUBST use `X: /D`.

A DOS batch `>NUL` redirect covers standard output only. FreeCOM reports
missing commands through `error_bad_command` and `displayError`, which
writes to standard error. See `FDOS/freecom`, `shell/command.c`,
`lib/err_fcts.src` and `lib/msg_dps.c:displayError`. Suppression for both
DOSBox and FreeCOM must cover both output handles.

## GFS bootstrap path handling

`Tools/gsetup/gsetup.c:WriteGfsIni` generates `GFS.INI` during install and
activation. There is no staged INI template. The writer command in the
generated `GACT.BAT` is `%2\GSETUP.EXE /WRITEGFS NET.INI` or `NETEC.INI`.
`Scripts/buildbbx.pl:GenerateFreeGEOSSetupCopyScript` selects the filename
from the build's EC flag, including trailing `ec=true/false` overrides.
A stale staged `GFS.INI` in a reused build tree is excluded from copies.
The writer result is checked before drive cleanup.

The writer normalizes the selected distribution path and the local current
directory with Watcom `_fullpath`. The four physical paths are relative
when BOOT is inside the local root, with a directory-boundary check.
Otherwise they are fully qualified, including the drive letter. DOS
INT 21h/AX=6522h uppercases both paths before comparison and output.
`MEGAFILE.GEO`, `NET.INI`, `NETEC.INI` and `GFS.IMG` are uppercase literals.

Output is written to a unique local file (DOS INT 21h/AH=5Ah) and closed
before replacement. The old GFS.INI is renamed to a backup; replacement
failure restores it. If restoration also fails, the backup is retained
and its name is reported. The writer clears an old GFS.INI's read-only
attribute just before replacement and restores its original attributes
on rollback, including when the backup must be retained.

Install and activation mark the selected BOOT INI and the new GFS.INI
read-only through DOS attribute calls. Other attributes are preserved.
Attribute failures produce warnings; file-operation failures still stop
activation. The normal startup check does not change file attributes.

Absolute DOS paths are already supported for all four physical values:
`[paths] top` (`Loader/path.asm:ExpandRelativeTopLevelPathElements`),
`[paths] ini` (`Loader/ini.asm:SearchForIniPath`), `[gfs] file`
(`Driver/IFS/GEOS/MegaFile/megafileDevSpec.asm:MFSStorePathFromIni`), and
`[gfs] bootstrapPath` (`Common/gfsInitExit.asm:GFSForgetBootstrapDir`).
`GFS:\FG` is the virtual standard-path root and remains unchanged.

Relative `top`, `file` and `bootstrapPath` values expand against
`KLV_topLevelPath`. Chained INI names use DOS open calls after
`Loader/locate.asm:LocateGeosDir` sets the current directory to that root.
The MegaFile `megaFile` buffer has `DOS_STD_PATH_LENGTH + 3` bytes (67),
so its full image path can contain at most 66 characters plus the null.

`Tools/gsetup/gsetup.c` resolves its distribution directory before it
starts the batch file. The batch receives this path as `%1`; `%2` is the
temporary source-drive mapping. Persistent paths must not use `%2`, since
setup removes that mapping before GEOS starts. `GSETUP.BAT` passes the
original path as `GACT.BAT`'s `%2` for the writer. If the first launcher
itself runs through an existing drive alias, `resolveOwnPath` preserves
that drive letter. An absolute path in `GFS.INI` then depends on that
alias. GSetup checks its own distribution before setup.

## Primary filesystem selection

`Library/Kernel/FSD/fsdInit.asm:LoadFSDriver` selects the primary DOS FSD
before it loads the additional drivers from `[system] fs`. The
`[system] primaryFSD` key overrides automatic selection in every build.
`Library/Kernel/kernelConstant.def` sets `PRIMARY_FSD_FOUND_IN_INITFILE`
to true without a product condition. If the explicit driver cannot load,
the kernel continues with `[system] fs`; it does not try automatic selection.
The normal `bbxensem.filetree` packages `Library/Kernel/{dbcs}/geos{ec}.geo`
for its targets. The image target names nt, pc, and fg do not select a
separate kernel driver policy.

Automatic selection checks DOSBox and DOSEMU before DR-DOS and NT.
DOSBox and DOSEMU select OS/2. Supported DR-DOS selects DRI; detected NT
selects NT FAT. The DOS version table maps major version 3 to MS3, 4-8 to
MS4, and 9 to NT FAT. Major version 20 selects OS/2. Other versions above
the table select OS/2 in all builds, including GPC_ONLY. EC and NC use the
same selection rules with their corresponding filenames.
A primary DOS FSD override must preserve the split installation's
`[system] fs = MEGAFILE.GEO` entry, which loads the image driver.

The OS/2 FSD avoids direct SFT access: `DOSPointToSFTEntry` always
returns carry set (`Driver/IFS/DOS/OS2/os2Utils.asm`). Drive detection uses
DOS IOCTL calls (`os2InitExit.asm:OS2CreateDrive`, `OS2FetchDeviceParams`).
The NT FAT driver is based on the OS/2 driver but has separate drive
initialization (`Driver/IFS/DOS/NTFat/ntfatManager.asm`,
`ntfatInitExit.asm:OS2CreateDrive`). Keep this distinction when changing
the kernel's automatic selection.

DOSEMU 1.4.0 and DOSEMU 2 both place the eight-byte signature `$DOSEMU$`
at F000:FFE0, followed by a four-byte version value at F000:FFE8. Thus one
read-only signature check can identify both families. Evidence:
https://github.com/dosemu2/dosemu2/blob/dosemu-1.4.0/src/base/bios/bios.S
(`.org 0xffe0`) and
https://github.com/dosemu2/dosemu2/blob/devel/src/base/bios/x86/bios.S
(`_ORG(0xffe0)`, `DOSEMU_VERSION_CODE`).

## Access-point index in split installations

The Access Point library uses the kernel string-section APIs for
`[accpnt] contents`. FG chains the primary INI through `GFS.INI` to
`BOOT/NET.INI` or `BOOT/NETEC.INI`, which supplies the factory entries.
The kernel puts factory entries first. New access points append to the
local list. Deleting a factory entry records its row in the primary
`[accpnt] contents.disabled` key. The individual
`[accesspointNNNN]` properties can come from lower files.

Internet Dialup hides entry ID 1 and counts only the visible rows when
it selects an item. The hidden entry can precede local entries in the
merged list. See `Library/AccPnt/accpntUtils.asm` (`ReloadContents`,
`AllocateEntry`, `FreeEntry`) and `Appl/IDialup/IDialup.goc`
(`MSG_IDP_READ_ACCPNT_AND_ACCPNT_LIST`).

The install phase supplies the initial primary INI. Activation supplies
bootstrap files and regenerates `GFS.INI`. A change to the install
template does not repair an existing primary INI during activation.
See `Tools/build/product/bbxensem/bbxensem.filetree` (`setup/install`)
and `gsetup/gsetup.bat` (`CHECKINI`, `INSTALL`, `ACTIVATE`).

## Application links in split installations

FreeGEOS puts application geodes in `SYSTEM/DISTAPPL`; the product file
tree alone does not create their WORLD links. `Template/net.ini` starts
FirstRun in FreeGEOS builds. `Appl/FirstRun/appSeedList.goh` supplies the
build filename bases and destination folders. These can differ from the
permanent GP names (for example, WebBox uses `webbox` for the build file
and `bw97.app` as its permanent name). Append new records with a higher
release level to cover existing installations.

`Appl/FirstRun/firstrun.goc:FirstRunSeedPendingAppLinks` skips records at
or below `[firstRun] lastReleaseLevel`. It probes NC and EC filenames,
checks the target application, and reads its display name from `FEA_NAME`.
The saved level advances to the highest level with a successful link,
even if another record at that level fails.

## Version metadata

`Tools/build/product/bbxensem/bbxensem.filetree` places the
`Images/VERSION.TXT` template in `SETUP/ACTIVATE` for FreeGEOS. Other
targets keep the system-core destination (`GFS LOCALPC`). The template
uses `VAR(buildnumber)`, set by `Tools/build/build/var.pl:SetVars` from
`ResolveEnvar("versionTag")` with the leading `BLD` removed. No Git lookup
or timestamp is generated for this file.
`Scripts/buildbbx.pl:GenerateFreeGEOSSetupCopyScripts` generates `GACT.BAT`
from the files under `SETUP/ACTIVATE`. A file added to that payload before
script generation therefore gets an activation copy command automatically.

The generated GACT.BAT appends the DOS BASEBOX_RELEASE_TAG value to
the root VERSION.TXT during activation. The version file under
SETUP/ACTIVATE stays unchanged. An activation copy error leaves GS=2 and
prevents the GFS writer from running. ENSEMBLE.BAT stops before LOADER.EXE if activation fails.

The root `VERSION.TXT` records the copy phase, which can run before
activation succeeds. The generated `GACT.BAT` copies it before
`GSETUP.EXE /WRITEGFS`. A writer error can leave the old GFS image
selected and the new version text in the root. See `buildbbx.pl`
(`GenerateFreeGEOSSetupCopyScript`) and `gsetup.bat` (`COPYACT`).

The Basebox entry in
`VERSION.TXT` identifies the build at activation. `HostIfDetect(HIF_API_HOST)`
checks the Basebox signature and returns a host API version. See
`Library/HostIf/hostif.asm:HostIfDetect` and `CInclude/hostif.h`.

`SysGetDosEnvironment` reads the DOS environment block of the GEOS
loader. A DOS `SET` command before `LOADER.EXE` is a way to pass startup
data to a GEOS app. The name comparison is case-sensitive. The C
function returns false on success, including when the value is
truncated to fit. See `Library/Kernel/Sys/sysMisc.asm`
(`SysGetDosEnvironmentReal`) and `Library/Kernel/Sys/sysC.asm`
(`SYSGETDOSENVIRONMENT`).

The SBCS factory `Template/net.ini` supplies `[system] version = 4.100`.
`Library/Kernel/Timer/timerInit.asm:ComputeCPUSpeed` reads this key
as an integer and uses 4 to enable a CPU speed clamp. The GPC-only
Preferences information dialog reads the key as text. See
`Appl/Preferences/PrefMgr/prefmgrApplication.asm:PrefMgrGenPrimaryKbd`.

Setup reads the release of the loaded kernel with `GeodeGetInfo`
and `GGIT_GEODE_RELEASE`. See
`Appl/Preferences/Setup/setupSysInfo.asm:SysInfoPrintRelease`.
`Include/Win32/geos.mk` can set `RN_engineering`, the fourth word
of the release number, from `GEOS_BUILD_NUMBER` when it builds with
the installed revision file. This is separate from the distribution
tag that `var.pl` uses for `VERSION.TXT`.

## Literal parentheses in INI templates

The legacy template processor in `Tools/build/build/template.pl`,
`ParseTemplateFileAndSend`, closes conditional and language macros at the first `)`.
Backslash-parenthesis does not escape that delimiter. Use `\[` and `\]`
for literal parentheses inside a macro. The processor converts these after
it processes the macros. See the languageName entries in
`Tools/build/product/bbxensem/Template/net.ini` and the runnable check
`Tools/build/Tests/ini-language.pl`.

An inactive language entry with backslash-parentheses can leave a standalone
`)` line in the generated INI. The kernel rejects such a line during any
later commit, so Apply can fail in an unrelated preferences module.
Evidence: `Library/Kernel/Initfile/initfileLow.asm:ValidateIniFile`,
`VIF_LOOKING_FOR_EQUAL`, and `initfileHigh.asm:INITFILECOMMIT`.

## Product build after cleanup

`Tools/build/build/build.pl` deletes the destination tree before shipping
files when `deleteDestTree` and `shipFiles` are true.
`Tools/build/product/bbxensem/fg.build` sets `deleteDestTree=true`.
A full FreeGEOS product build removes the complete destination tree,
including the local installation and its user files.
`buildbbx.pl` disables the deletion prompt; a nonempty `.local` list
disables deletion. `miscbuild.pl:DeleteTreeCommon` stops the build if
cleanup leaves files. The Windows `RmTree` routines in
`Tools/build/build/fileutil.pl` and `Scripts/buildbbx.pl` use
`rmtree(path, 0, 0)` so File::Path can clear read-only attributes.
The third argument must not be 1: that mode skips read-only files,
including the INI files protected by GSETUP. Unix cleanup uses
`rm -rf`; file read-only bits do not prevent deletion from a writable
parent directory.

The deletion prompt flag does not enable deletion.
`var.pl:SetVars` reads `default.build` through `FindBuildFile`;
`ReadVars` returns without settings when the file is missing.
If no build file or argument sets `deleteDestTree`, the destination
tree is reused. Do not infer deletion from the prompt setting.

`template.pl:ParseTemplateFileAndSend` checks input and output open
failures. `fileutil.pl:Unix2Dos` converts the output through a temporary
file and copies it back. GSETUP marks its lower INI files read-only
during activation; full product builds remove them before generation.
`build.pl` stops before image creation after file-generation errors
and returns a nonzero status for recorded errors.
`Scripts/buildbbx.pl` returns 1 when gbuild fails; a raw Perl
`system` wait status must not be passed directly to `exit`.

`~/pcgeos-tools/shinyproduct.sh` removes the GFS source tree before it
runs `Scripts/buildbbx.pl`. The build must then use `shipFiles=true`
(answer `y` to `Copy geodes from Installed to target?`). The prompt default
is stored in `$LOCAL_ROOT/.bbxxip/.bbxxip.fg`.

`Tools/build/build/build.pl` calls `OpenAndSendFileTreeFile` only when
`shipfiles` is true. With `shipFiles=false`, it can create the empty
`image` directory, but `Tools/scripts/perl/lib/imageutil.pl:CreateGFS`
reports that the missing `gfs` directory prevents image creation.

The native Windows cleanup command is bin/clean.cmd. It does not ask for
confirmation. Invoke it as `call clean` from another batch file. Its Perl
wrapper uses `perl -S %0.cmd`, so a call that already includes the .cmd suffix
would add that suffix twice. Evidence: `bin/clean.cmd`, its batch header and
argument handling; compare the confirmation prompt in `bin/clean`.

## Distribution tags

Tools/build/build/var.pl:SetVars resolves versionTag once. It saves the
uppercase value in updatetag before removing BLD from buildnumber.
Tools/build/product/bbxensem/Template/net.ini uses VAR(updatetag) for
[system] versionTag. The ZIP directory and the INI tag must match the
PC/GEOS offer (Appl/EnsUpd/package.h:ExtractTree and ensupd.goc:Metadata).

The packaging script pack-ensemble.sh checks both components in
extract_component. EnsUpd uses HostIfDetect(HIF_API_HOST) to detect Basebox.
