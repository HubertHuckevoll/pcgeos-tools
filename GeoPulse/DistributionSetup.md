# Component setup and update contract

## Ownership

PC/GEOS and Basebox each publish a component ZIP. A combined ZIP contains
both components. Installation, complete manual ZIP overlays and EnsUpd
use the setup scripts supplied by those components.

The PC/GEOS component contains ENSEMBLE/ENSEMBLE.BAT,
ENSEMBLE/FREEGEOS/SETUP.BAT and one ENSEMBLE/FREEGEOS/tag directory.
The tag directory contains GSETUP.EXE, GSETUP.BAT, GINST.BAT, GACT.BAT,
BOOT and SETUP. Keep ENSEMBLE.BAT out of SETUP/ACTIVATE.

The Basebox component contains ENSEMBLE/BASEBOX/setup.sh,
ENSEMBLE/BASEBOX/setup.cmd and one ENSEMBLE/BASEBOX/tag directory.
Each version contains ensemble-run.sh, ensemble-run.cmd,
ensemble-linux-deps.sh, basebox.launch.templ.conf and the four platform
directories binl64, binmac, binnt64 and binrpi64 with their resources.

Packaging supplies root ensemble.sh, ensemble.cmd and the initial
basebox.conf. It copies component setup without changes. EnsUpd never
replaces the permanent outer launchers or user configuration. Basebox
build integration is owned by its maintainer. The separate handoff at
~/basebox-packaging supplies templates, interface requirements and a demo.

## Archive rules

Use the exact case and layout above. Include ordinary files and directories
only. Write directory entries before their children. Include no absolute
path, link, traversal component, DOS device name, duplicate target or
second version. GEOS names use DOS 8.3 form and uppercase tags. Basebox
tags have at most 32 ASCII letters, digits, dots, underscores or hyphens,
start with a letter or digit and do not end in a dot.

EnsUpd keeps its existing limits: at most 4096 entries, 150 bytes per ZIP
path, 12 path components, 128 MiB per extracted file and 256 MiB per archive
or total extracted data. It accepts stored and deflated entries and checks
CRCs. It retains the existing HostFS 32-byte filename exception for the
long shader name. General ZIP-limit changes are a separate task.

Setup files are nonempty ordinary files of at most 65535 bytes. Put setup
entries after the complete version payload. In a combined ZIP, put the two
Basebox setup entries next to last and FREEGEOS/SETUP.BAT last. The product
filetree generates the DOS setup with VAR(updatetag). The permanent DOS
launcher has no version tag. zip-freegeos.sh in this pcgeos-tools/GeoPulse
directory packs an existing ENSEMBLE tree with DOS setup last. Use it from
the external release job; that job is not part of this source checkout.

BOOT/NET.INI must identify the offered versionTag, languageTag and platform.
EnsUpd checks these values and all required component files before it
publishes setup. A retained version is checked byte for byte and is never
modified. Each setup is staged separately even when its payload is reused.
The current updater accepts NC pm32 packages; GSetup itself supports EC
and NC distributions. The service API is unchanged.

## DOS startup

Start ENSEMBLE.BAT with the Ensemble root as the working directory. If
FREEGEOS/SETUP.BAT exists, the launcher clears GEOSSETUP and CALLs setup.
The setup checks its root and versioned GSetup. Without a user INI, it
calls GSetup without a mode for installation. If GFS.INI exists without
GEOS.INI or GEOSEC.INI, it stops to protect user data. With either user INI,
it calls GSetup ACTIVATE.

Setup checks ERRORLEVEL immediately and sets GEOSSETUP=1 only on success.
GSetup first checks required bootstrap files. Its internal result file
remains necessary because COMMAND.COM may return zero after batch errors.
Only the successful GSETUP.BAT path writes OK to that file.

The outer launcher requires GEOSSETUP=1, GFS.INI and its loader before it
deletes setup. A failure keeps setup and stops startup. Setup never deletes
itself. Without pending setup, startup calls the loader directly. /SETUP
performs pending setup but skips the loader. EC/NC loader names and the
first nine DOS arguments are retained. Manual FREEGEOS\tag\GSETUP ACTIVATE
still works. There is no /START mode or distribution search.

## Host startup

Each outer host launcher enters the Ensemble root. If FREEGEOS/SETUP.NEW
exists, it ignores host setup. Otherwise, when either host setup file
exists, it calls the platform's setup and requires a zero return value.
It then reads exactly one # BASEBOX_VERSION=tag comment from
BASEBOX/basebox.launch.conf and checks the selected inner launcher. Only
after these checks does it remove both host setup files. A failure starts
no emulator. Without setup, it uses the saved selection directly. Removal deletes the other platform script
first, so a failed removal leaves this platform setup for retry.

Setup writes its selection through a temporary file on the same volume.
A write failure preserves the previous generated configuration. Setup
must be repeatable, must not delete itself and must not change basebox.conf.
The inner launcher may generate runtime configuration but must retain the
selection comment. It must pass the actual BASEBOX_RELEASE_TAG to DOS,
enter the Ensemble root and CALL ENSEMBLE.BAT. It must not bypass setup by
calling the loader separately. The maintainer must supply and test these
interfaces in the future Basebox component.

## EnsUpd publication and recovery

EnsUpd obtains its existing exclusive update lock before cleanup or writes.
A pending FREEGEOS/SETUP.BAT blocks a new update and must not be overwritten.
All package downloads finish before preparation starts. Version payloads
are checked in the private ENSUPD/GEOS and ENSUPD/BASEBOX directories.
Only after all required archives pass validation are new versions moved to
their final paths. Setup files remain outside the payload directories in
private staging.

Publication uses these steps, in order:

1. Move the validated DOS setup to FREEGEOS/SETUP.NEW.
2. For a combined update, move host scripts to BASEBOX/setup.sh.new and
   BASEBOX/setup.cmd.new, then rename them to setup.sh and setup.cmd.
3. Rename FREEGEOS/SETUP.NEW to SETUP.BAT as the final release step.

The updater does not generate any of these scripts. All files are closed
and CRC-checked before publication. It refuses to overwrite an existing
setup or public temporary file. A GEOS-only update omits step 2.

Before final publication, SETUP.NEW makes the host launcher use its old
selection. A failed operation retains the guard. On the next attempt,
under the same exclusive lock, EnsUpd removes the guarded host setup and
temporary files and removes SETUP.NEW last. Interrupted cleanup can repeat.
Private staging is removed before the next download and after an operation.
Verified version directories can remain for byte-checked reuse.

After final publication, the host activates Basebox before starting DOS.
A host failure keeps its setup and starts no GEOS session. After host
success, a GEOS failure keeps DOS setup. The next launch uses the saved
Basebox selection and retries DOS setup. No UPDATE.TXT, UPDATE.INI or
UPDATE.BAT compatibility is provided.

## Supported use

The same flow supports first installation, GEOS-only and combined overlays,
separate complete component overlays in either order, EnsUpd updates with
or without a Basebox change, and downgrades. Old version directories remain.
User files, primary INI files and basebox.conf remain in the writable root.
Independent Basebox updates and EnsUpd under native DOS are outside scope.

A manual ZIP overlay requires a stopped Ensemble and full extraction before
startup. An external unzip program cannot guarantee atomic installation.
Do not start a launcher during extraction or an active updater operation.

## Validation

Run python3 ~/pcgeos-tools/GeoPulse/Test/publication.py with the Watcom environment.
It compiles the actual publication and recovery functions for Linux and
injects failures before each write and during recovery. It also checks a
completed publication, pending-setup protection and a GEOS-only update.

Run sh ~/basebox-packaging/Demo/test.sh for simulated host activation and
failure checks. Review and test ensemble.cmd and setup.cmd on Windows.
Use Test/stage.py only with a maintainer component that contains both setup
files and the required inner-launcher interfaces. Its fixtures use simulated
tags; production Packaging and EnsUpd preserve component setup bytes.

The final integration check requires the maintainer's new Basebox component.
Check HostFS rename behavior, actual DOS environment propagation, complete
first installation, both update types, downgrade and interruption recovery.
