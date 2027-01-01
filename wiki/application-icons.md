# Application icons

For single icons, cvtpcx accepts -x and -y offsets into a shared PCX sheet.
The help lists these options under grids. Tools/misc/cvtpcx/cvtpcx.c,
main, also passes xoffset and yoffset to ConvertFormat in the single-icon
branch. Use -G -2 -t for GOC token monikers and -b -f for mono. In readega,
-b tests index zero for black. The color mask uses the raw -m index before
the converter maps the pixels to GEOS colors.

Use DI_vRes / DI_hRes to scale the height of a square-pixel source before
padding it to the target raster. For a 48 by 30 source, use 22 rows for
EGA (47/64), 20 for HGC (49/72), and 13 for CGA (28/64). HGC and mono
EGA share the same selection fields in Include/win.def. One static
moniker cannot match both resolutions exactly.

See Driver/Video/VGAlike/EGA/egaDevInfo.asm and
Driver/Video/Dumb/DumbCom/dumbcomDevInfo.asm with the constants in
Driver/Video/Dumb/HGC/hgcConstant.def and Driver/Video/Dumb/CGA/cgaConstant.def.

A GenGlyph can use a GI_visMoniker list of file icons from a shared
resource. The default VisSpecResolveMonikerList in Library/User/Vis/visSpec.asm
uses the current display type, VMSF_GSTRING and VMS_ICON. It copies the
selected chunk over the local list. Library/User/Vis/visUtilsClass.asm
scores the GString size, color class and aspect ratio in VisFindMoniker.

# Folder icons and link attributes

Library/FMTools/FolderEd/foldered.goc:FEDChangeSingleToken stores the selected
GeodeToken in FEA_TOKEN. FEDChangeDosFolderToken creates a GFT_DIRECTORY
@dirname.000 for a DOS directory without GEOS metadata and sets its token.
FolderEd selects an existing token; tool and standard icon variants belong
to that token's moniker list in the token database.

FileCreateLink with its final argument zero copies target attributes into
the link when it is created. The linkAttrs table in
Library/Kernel/File/fileLink.asm includes FEA_TOKEN, FEA_CREATOR,
FEA_FILE_TYPE and FEA_DESKTOP_INFO. The DOS driver reads a link's FEA_TOKEN
from DLH_token, not directly from the current target metadata
(Driver/IFS/DOS/Common/dosLink.asm:getAttrLinkRoutTable, linkAttrOffsetTable
and DOSLinkGetExtAttr). Thus changing a target folder's icon later does not
by itself replace the token stored in an existing link. A client that needs
the current target icon must resolve the link and read the target metadata.

# Icons in dynamic lists

Scrolling can request the same row again after a search ends. Resolve the
path and load the icon when adding the row. Keep the display text and a
chunk handle for the icon. Share icons by token and keep them until all
lists that use them have discarded their rows. This keeps file and token
database access out of the moniker query.

See Appl/FFinder/FFProcess.goc, MSG_FFRL_ADD_MONIKER, GetResultIcon,
MSG_FFRL_QUERY_MONIKER and MSG_FFRL_CLEAN_SAVED_LIST.

A synchronous call to another thread waits for that thread to finish the
message. A Stop handler can set a flag while the caller waits, but the
caller can check the flag only after it resumes. TimerSleep also blocks
the caller. Use elapsed ticks to limit progress updates without adding
a sleep. The last displayed file and byte count identify the last update
only. They do not identify the operation that is waiting.

See Library/Kernel/Geodes/geodesEvent.asm (ObjMessage, WaitForRemoteCall),
Library/Kernel/Timer/timerList.asm (TimerSleep) and FFProcess.goc
(UpdateSearchStatus, MSG_FFRL_STOP_SEARCH).
