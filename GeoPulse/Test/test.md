# Ensemble Update staging tests

## Local staging on Linux x86-64

Use this procedure to create an independent test installation on each machine. It includes a local HTTPS server and all three channels.

### Prepare the host

Use the following checkouts.

- [pcgeos](https://github.com/HubertHuckevoll/pcgeos) in ~/pcgeos. Use the revision that implements the matching component setup contract.
- [pcgeos-packaging](https://github.com/HubertHuckevoll/pcgeos-packaging) in ~/pcgeos-packaging. Use the packager that checks versioned Basebox launchers. Keep pack-ensemble.sh, pack-ensemble.conf and templ together. The script locates this repository next to pcgeos.
- [pcgeos-tools](https://github.com/HubertHuckevoll/pcgeos-tools) in ~/pcgeos-tools. Keep this test directory under GeoPulse/Test. The scripts use the sibling pcgeos checkout and the aihelp.py and temp directory in pcgeos-tools.

Follow the [PC/GEOS build instructions](../../../pcgeos/README.md#how-to-build) and complete an NC build. Use the same shell with WATCOM, ROOT_DIR, LOCAL_ROOT and PATH set for the build. Both EC and NC builds of EnsUpd must work. The test installation uses the NC geode.

Install Bash, Git, Perl, Python 3 with SSL support at /usr/bin/python3, OpenSSL, curl, zip, unzip, find, awk and sed. Use a systemd user session with systemd-run and systemctl. Keep TCP port 8444 free on 127.0.0.1. Use a file system that permits execution of the Basebox binary under your home directory.

Check the environment before setup.

```sh
cd ~/pcgeos
command -v pmake wcc wcl goc glue perl python3 openssl curl zip unzip find awk sed systemd-run systemctl
systemctl --user show-environment >/dev/null
~/pcgeos-tools/aihelp.py build Appl/EnsUpd
```

### Create the installation

Obtain a Basebox component ZIP from the maintainer with the new setup
contract. For these pinned fixtures it must contain tag 202BETA1, both
BASEBOX/setup.sh and BASEBOX/setup.cmd, and the original Basebox 2.2-beta1
platform binaries. Its versioned inner launchers must preserve the saved
selection and pass BASEBOX_RELEASE_TAG into DOS before CALL ENSEMBLE.BAT.
The old launchers-only archive is not sufficient. See the separate
~/basebox-packaging/README.md and the shared
[component contract](../DistributionSetup.md).
The staging script refuses an archive without both setup scripts.

```sh
cd ~/pcgeos
python3 ~/pcgeos-tools/GeoPulse/Test/stage.py --basebox-zip ~/Downloads/pcgeos-basebox-setup.zip
```

A matching maintainer archive is required before this runtime test can run.
Do not generate Basebox setup in Packaging or EnsUpd to bypass that check.

The script verifies the PC/GEOS ZIPs and Linux Basebox executable against the SHA-256 digests in stage.py. It uses matching files from ~/Downloads or downloads the PC/GEOS 6.0-beta1 English and German NC archives from GitHub. It builds GSetup and generates the copy scripts from the product sources. It creates a separate build of Ensemble Update, eight packages and a disposable English installation in ~/EnsUpdStartup. It does not start PC/GEOS. The channel tags simulate different releases. All three channels use the same source binaries for each language.

The Linux x86-64 Basebox test copies retain the public roots and include the local test CA. The host trust store stays unchanged. Do not distribute these fixtures. The CA private key is deleted after signing. The server key is in ~/.local/share/EnsUpdStartup, outside the mounted directory. The certificate is valid for one year.

### Start and test

Start the disposable installation with this command on each full launch.

```sh
~/EnsUpdStartup/start.sh
```

The script checks https://localhost:8444 and starts the ensupd-startup user service if necessary. It then calls the outer launcher. Initial startup runs the supplied Basebox setup and FREEGEOS/SETUP.BAT. Wait for the file copies to finish. Keep the folder name ENSEMBLE. Basebox mounts its parent as drive C, so DOS can access other files in that parent directory. Open Ensemble Update in WORLD.

- Start with Release. Confirm that both columns show 600 in normal text and installation is disabled. The initial Basebox directory is 202.
- Select Beta. Confirm that 600BETA1 is green. Install and exit Ensemble completely. Restart with the same command. Verify that only the PC/GEOS ZIP was requested and both Basebox launchers are unchanged.
- Select Latest. Confirm that BLD1765 is green. Install and restart. Check that the server logged both ZIPs and that the launcher selects BLD573.
- Return to Release. Confirm that 600 is green. Install and restart. Check that both components return to their initial versions.
- After each restart, automatic startup must stay silent on the installed channel. Open EnsUpd manually to verify both tags. Check that the leaf is centered, the channel list spans the window and no Basebox row is visible.

Use these commands to operate the service separately.

```sh
~/EnsUpdStartup/start.sh --server-only
tail -f ~/EnsUpdStartup/Server/requests.log
~/EnsUpdStartup/start.sh --stop
```

### Rebuild only Ensemble Update

Close Ensemble Update after any active operation finishes. Leave it closed until the command completes. Basebox and the test server can stay running. Run this command from ~/pcgeos.

```sh
python3 ~/pcgeos-tools/GeoPulse/Test/stage.py --rebuild
```

The command builds both variants with https://localhost:8444 and replaces only ~/EnsUpdStartup/ENSEMBLE/WORLD/ENSUPD.GEO. It preserves the packages, certificates, installed versions, settings and server scripts. Open Ensemble Update again in WORLD. The normal build uses the production service. Do not copy that geode into the test installation.

### Troubleshooting and reset

- After the first start, check ~/EnsUpdStartup/ENSEMBLE/BASEBOX/basebox.launch.conf. It must contain `mount c .. -t dir` and `cd \ENSEMBLE`. In GEOS, WORLD must open at `C:\ENSEMBLE\WORLD`.
- If desktop icons are missing after a change to the mount, saved paths can be obsolete. Exit GEOS and Basebox. In the disposable installation only, move ISDESK00.000 and UI_STATE.000 from ENSEMBLE/PRIVDATA/STATE to a backup directory outside the installation if present. Restart with start.sh. This resets the saved desktop and window state.
- If setup fails during the build, repeat the environment checks. Check that Installed/Appl/EnsUpd contains Makefile and dependencies.mk and that ~/pcgeos-tools/aihelp.py is executable.
- If the service fails, check `systemctl --user status ensupd-startup.service`, ~/EnsUpdStartup/Server/requests.log and `ss -ltnp 'sport = :8444'`. Resolve any port conflict before you retry with --server-only.
- If HTTPS fails, check the system clock and run `openssl verify -CAfile ~/EnsUpdStartup/Server/ca.pem -verify_hostname localhost ~/EnsUpdStartup/Server/localhost.pem`. Keep the server certificate, key and Basebox fixtures from the same setup. If they differ or the certificate expired, create a fresh installation.
- If --rebuild reports an open geode, close Ensemble Update. If the file stays open, exit the disposable Ensemble session and retry.
- For a fresh baseline or after an incomplete setup, exit Ensemble and stop the test service with ~/EnsUpdStartup/start.sh --stop if the script exists. Move both ~/EnsUpdStartup and ~/.local/share/EnsUpdStartup to unused backup names if present. Run the initial setup again. It refuses to overwrite either directory.

## Additional checks

- Check the server log for one offer request per check. The launcher also makes a separate Release request to check server availability. Repeat with DE and check the German PC/GEOS ZIP and the same Basebox ZIP.
- In a disposable test copy, change only the offered Basebox tag. An equal PC/GEOS tag must keep installation disabled. Test an unknown local Basebox tag with a different PC/GEOS tag. Both packages must be selected.
- Supply a different PC/GEOS tag with an incompatible language, missing platform or absent required Basebox URL. Automatic startup must open the window, show the different tag and disable installation. Check that the error wraps. Return to a valid offer and verify that the window returns to its initial size.
- Check a failed connection, duplicate fields and invalid JSON. A response without a usable tag must not open the window automatically. Manual launch must still work during an automatic check.
- Cancel each download in turn. Check that no temporary ZIPs or pending markers remain. Repeat with a damaged ZIP, a wrong directory, an incorrect NET.INI tag and a missing inner launcher. Reject a combined ZIP. Verify that no failure publishes FREEGEOS/SETUP.BAT.
- In the disposable installation, put a partial file in PRIVDATA\ENSUPD\BOOT. Start an update. Verify that EnsUpd removes the partial tree before the download and moves each complete package to its version directory. A closed PRIVDATA\ENSUPD.LCK file must allow a retry.
- Check all six transitions between Release, Beta and Latest. Preserve a user document, GEOS.INI and basebox.conf. Check manual FREEGEOS\\600\\GSETUP ACTIVATE and restart. A normal start must not call GSetup or search distributions. A missing GFS.INI without pending setup is an incomplete installation, not a request to select another version.
- Check ensemble.sh and ensemble.cmd separately. Move a test copy to a path with spaces. A PC/GEOS-only update must use the saved tag. A combined update must run supplied Basebox setup and use its saved tag. Check duplicate selections, invalid tags and missing inner launchers. Both setup scripts must remain on setup failure.
- Interrupt before FREEGEOS/SETUP.NEW is created, after it is created, after each Basebox temporary move and rename, and after the final rename to SETUP.BAT. Before final publication, host launchers must use the previous saved selection. On the next EnsUpd attempt, locked recovery removes guarded host setup and removes SETUP.NEW last. After publication, a new update must refuse to overwrite SETUP.BAT.
- Force host setup to fail before and after it writes a valid selection. No emulator may start and both setup scripts must remain. Retry successfully, then force GEOS activation to fail. The next host start must use the already selected Basebox version and keep DOS setup until GEOS succeeds.
- Interrupt GEOS activation after GFS.INI changes and retry. Confirm that VERSION.TXT contains one Basebox line and that the source payload stays unchanged. With GFS.INI but neither GEOS.INI nor GEOSEC.INI, pending setup must stop before installation copies.

## Host checks without PC/GEOS

```sh
python3 ~/pcgeos-tools/GeoPulse/Test/publication.py
sh ~/basebox-packaging/Demo/test.sh
```

The first command compiles the production publication and recovery functions
with Watcom for Linux. It injects failures at each publication operation and
during cleanup. Temporary test source and binaries are deleted automatically.
The second command uses the actual outer host launcher and simulated inner
launchers. It checks installation, normal start, updates, downgrade, setup
failure, selection write failure and SETUP.NEW. Neither command starts an
emulator or PC/GEOS. Windows scripts still require cmd.exe integration tests.
