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
