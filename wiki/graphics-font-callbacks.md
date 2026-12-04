# Graphics font handles across text callbacks

`GrTextObjCalc` keeps its locked font handle in `TMS_fontHandle`. Its
`DoCallback` path unlocks that font before invoking a graphic or hyphen
callback, then calls `NearLockFont` again. The returned BX is the handle that
must be stored in `TMS_fontHandle` for both SBCS and DBCS builds: `DoFontLock`
can invalidate and free an unreferenced font before choosing the replacement.
The next `CallStyleCallBack` unlocks `TMS_fontHandle`. Evidence:
`Library/Kernel/Graphics/graphicsTextObject.asm` (`DoCallback`,
`CallStyleCallBack`) and `Library/Kernel/Graphics/graphicsChars.asm`
(`NearLockFont`, `DoFontLock`).

`TrueTypeStrategy` reporting `RECURSIVE_CALL_TO_FONT_DRIVER` from
`RemoveGeodes` / `EndGeos` is a shutdown-time failure: `RemoveGeodes`
calls initialized drivers with `DR_EXIT`. An earlier fatal allocation or
handle error inside the driver can leave its EC `inDriverFlag` set. Catch
`FatalError` at entry to retain the original stack; `HANDLE_TABLE_FULL`
skips its normal debugger trap and enters `EndGeos` directly. Evidence:
`Driver/Font/TrueType/Main/mainManager.asm` (`TrueTypeStrategy`),
`Library/Kernel/Geodes/geodesUtils.asm` (`RemoveGeodes`), and
`Library/Kernel/Boot/bootBoot.asm` (`FatalError`, `EndGeos`).

TrueType kerning conversion:

`Driver/Font/TrueType/Adapter/ttwidths.c:ConvertKernPairs` compares the
converted count with `FontBuf.FB_kernCount` at exit. Its previous unnamed
`EC_ERROR_IF(..., -1)` appears as "Death due to nil" in Swat; this is not a
null-pointer diagnosis. The output bound check prevents writing more than
`FB_kernCount`, so this final mismatch means fewer pairs were converted.
`ttinit.c:InitConvertHeader` gets the expected `FH_kernCount` from
`GetKernCount` or a cached header, and `ttwidths.c:TrueType_Gen_Widths` copies
it into the font buffer. `ttacache.c:TrueType_Cache_ReadHeader` keys headers
by filename, size and magic word; `TrueType_Cache_Init` opens `TTF Cache`
in `SP_PRIVATE_DATA` with protocol 3.0. Conversion skips tables when
`TT_Load_Kerning_Table` fails. `FreeType/ftxkern.c` reads and allocates the
pairs again for conversion, separately from the initial count pass.

Static bitmap missing-glyph entries can use CTE_dataOffset=CHAR_NOT_EXIST
(0) with CTF_NO_DATA, plus a valid FB_defaultChar for fallback. Do not assume
all on-disk CTF_NO_DATA entries have zero offsets: FontData/Esquire.fnt has
36 per strike with nonzero offsets to empty CharData records, across all ten
strikes (also preserved in Installed/FontData/Esquire/Esquire.fnt and its ASM/DEF sources). Preserve these records when reconstructing source. CHAR_MISSING=3
is a comparison threshold, not an entry value. VGA-like video drivers accept
0 (use default) or 2 (CHAR_NOT_BUILT, invoke font driver) on the missing-char
path; other values cause FONT_BAD_CHAR_FLAG in EC builds. Evidence:
Include/Internal/fontDr.def and
Driver/Video/VGAlike/VGA16/vga16GenChar.asm (CLF_charMissing, CLF_useDefault).

Bitmap font size labels and raster metrics are independent. PointSizeEntry's
PSE_pointSize selects the strike; FontBuf's FB_baselinePos, FB_accent,
FB_mean, FB_height and FB_descent describe its pixels. GrFontMetrics returns
these stored fields (GFMI_ASCENT is baseline minus accent); it does not infer
them from CharData. Keep baseline/cap/x-height metadata consistent with the
raster, especially for mixed-font alignment and decorations. Evidence:
Include/Internal/fontDr.def, Library/Kernel/Graphics/graphicsTextMetrics.asm
(GFM_table, GrFontMetrics), and FontData/Esquire.fnt's regular 10 pt strike.

Bitmap font file construction uses ESP followed by Glue's -Of output mode,
not a geode/GP link. Tools/glue/main.c registers fontOps for output type f;
Tools/glue/font.c:FontPrepare lays segments out according to their alignment,
and FontWrite writes the image. Include/Win32/geos.mk selects -Of for .fnt
and provides .obj.fnt. Preserve segment order/alignment for byte identity.
SBCS PointSizeEntry is ten bytes, CharTableEntry eight bytes, and the FontBuf
character table starts at offset 71. In existing SBCS FontData/*.fnt, header
bitmap directory pointers at file offsets 33/35 need six added to give file
offsets; PSE_filePosLo/Hi store absolute strike positions. Evidence:
Include/Internal/fontDr.def (PointSizeEntry, FontInfo, FontBuf, CharTableEntry)
and FontData/Berkeley.fnt.

Product filetree paths such as FontData/Berkeley/Berkeley.fnt are relative to configured
source roots. Tools/build/build/fileutil.pl:FindInstalledFile searches those
roots in order. Tools/build/product/bbxensem/Scripts/buildbbx.pl initializes
SourceDir with bbxensem/Installed, Installed, then the source root, allowing
Installed/FontData outputs without adding Installed to logical filetree paths.

Esquire's historical SBCS BSWF header-size field includes the eight-byte
prefix: it is 141, equal to the first strike's file offset, rather than the
usual 133. Its zero-count kerning pointers are 1863 in all ten strikes,
inside the character table (which ends at 2119). These unused values are
preserved by FontData/Esquire/esquire.asm and FontData/Esquire/esquire_*.def; the original
binary is FontData/Esquire.fnt, rebuilt as Installed/FontData/Esquire/Esquire.fnt.

Tools/pmake/pmake/make.c:Make_OODate compares target/prerequisite timestamps
with strict less-than. A remade object's timestamp can equal an existing
output within one second. Installed/FontData/font.mk keeps source/header
prerequisites on both object and FNT targets so a newer input also invalidates
the link directly. Its normal tool path uses ESP then Glue -Of, with temporary
outputs published by native rename only after success.

Standalone cleanup uses explicit extension lists: bin/clean (find expression)
and bin/clean.cmd ($extns) exclude FNT, TTF and SFD. The standard geode clean
target in Include/Win32/geos.mk invokes this standalone command. Bitmap font
cleaning is different: Installed/FontData/Makefile lists generated families
explicitly, and font.mk removes each named FNT plus intermediates. Prebuilt
TTF/Nimbus assets outside that family list survive bitmap cleaning.

TrueType files are loaded directly from SP_FONT/TTF: TrueType_InitFonts and
ProcessFont in Driver/Font/TrueType/Adapter/ttinit.c enumerate the directory,
open each font and call TT_Open_Face. GEOS-tailored TTFs remain TTF binaries;
there is no required TTF-to-FNT packaging conversion.

DejaVuSC provides 9, 10, 12, 14 and 18 pt bitmap strikes. At 10 pt its H
bitmap is 5x8 pixels and x is 4x6; Berkeley has H=6x8 and x=7x6, while
Esquire has H=5x8 and x=5x6. Equal nominal sizes have equal H/x heights
here, but DejaVuSC is narrower. Bitmap fonts select a supported strike;
a larger requested size does not scale a smaller strike. Evidence:
FontData/DejaVuSC/dejavusc.asm and dejavusc_*.def;
FontData/Berkeley/berkeley_10.def; FontData/Esquire/esquire_10.def;
Library/Kernel/Graphics/graphicsFont.asm (FindNearestBitmap).

The original ISUI2000 DejaVuSC reference has only the 10 pt strike, SHA-256
799ec5dacdea01187b6da41198baaf2bf02c0420aaaffe8445e40be88717394e.
Evidence: ISUI2000:FontData/README-DejaVuSC.md and FontData/DejaVuSC.fnt.
Character Map requests a point size based on box size and display build,
not necessarily 10 pt: Appl/Charm/app.goh (CHARM_I_MAP_TEXT_POINT_SIZE),
Process.goc (CMUpdateMapBoxSize), Map.goc (CMMapClass MSG_VIS_DRAW).

FontData/README.md documents DejaVuSC raster regeneration with the original
make_DejaVuSC.py generator (fntpatch revision 3943247357cdfdf8aadf0da968f486e9656974c6).
Use DejaVu Sans Condensed 2.37, Pillow 12.3.0 / FreeType 2.14.3 and 80 dpi
for identical hinting and advances. FontData/tests/bitmap-fonts.pl protects
the original 10 pt strike separately from the complete font hash.

## Script text metrics and outlines

Superscript/subscript widths are already scaled by the font drivers. Do not
halve a native GrTextWidthWBFixed or GrCharWidth result again. Current Nimbus,
Bitstream and TrueType drivers use half-size glyphs. Their script offset uses
FontBuf height + heightAdjust: multiply by 0x1a00/65536 for subscript, or by
0x6000/65536 then subtract baselinePos and baseAdjust for superscript. Subscript
wins when both bits are set. Nimbus rounds with rnduwbf (negative ties upward),
Bitstream with rndwbf (ties away from zero), and TrueType truncates with >>16.
Evidence: Nimbus/nimbusWidths.asm:AddStyleTransforms,
Bitstream/Main/mainWidths.asm:AddStyleTransforms and
TrueType/Adapter/ttwidths.c:CalcTransform under Driver/Font/.

FontBuf header metrics stay in document coordinates even when the generated
character transform is complex. GrFontMetrics exposes heightAdjust only as
part of GFMI_MAX_ADJUSTED_HEIGHT (also including aboveBox and belowBox), and
has no baseAdjust selector. Evidence: the same drivers' ConvertHeader and
transform code; Library/Kernel/Graphics/graphicsTextMetrics.asm:GFM_table.

Outline generation does not necessarily use the rasterizer's script offset.
For example, TrueType/Adapter/ttpath.c:CalcTransformMatrix writes a grid-space
translation, while ttwidths.c:CalcTransform uses the FontBuf metrics above.
A caller that needs rasterizer placement can clear script bits on its temporary
outline GState and apply the half scale and metric displacement itself.
Kernel text decorations use the original font top after draw-mode adjustment;
script displacement belongs to glyphs, not bars. Evidence:
Library/Kernel/Graphics/graphicsText.asm:TextCallDriver and the saved pre-style
position before KERNEL_STYLES processing.

## Width and weight in generated outlines

Native outline transforms must apply the selected font width and weight,
not only the TextStyle bits. Nimbus SetupTMatrix and Bitstream GenerateMatrix
already use the FontCommonAttrs. TrueType_Gen_Path applies the same two
percentage factors to TM_e11 as InitDriversTransformMatrix applies to xx;
the italic shear is a separate component. Widths from GrTextWidthWBFixed
already include these factors, so scaling only the advance changes spacing
without changing the glyph shape. Evidence: Driver/Font/Nimbus/nimbusMetrics.asm:
SetupTMatrix; Bitstream/Main/mainPath.asm:BitstreamGenPath;
TrueType/Adapter/ttpath.c:TrueType_Gen_Path, InitDriversTransformMatrix.

TrueType uses the font ID and style to select the physical face. It applies
the numeric weight to the selected face's horizontal scale. Bitstream also
uses the numeric weight to select an outline entry. Evidence:
Driver/Font/TrueType/Main/truetypePath.asm:TrueTypeGenPath;
Driver/Font/Bitstream/Main/mainPath.asm:BitstreamGenPath;
Driver/Font/Bitstream/Main/mainUtils.asm:BitstreamFontDrFindOutlineData.

The path scale also follows ttwidths.c:CalcScaleForWidths: fake bold, script
half-scale, then width and weight. InitDriversTransformMatrix applies width
and weight before script half-scale. Fixed-point truncation can therefore
give small script differences between these two routes; equal percentage
factors do not imply bit-identical matrices.

CalcTransformMatrix keeps a separate heightScale, so fake bold changes
TM_e11 without increasing TM_e22 for script text. Script scaling halves
the horizontal and vertical scales independently, as the region renderer
does. TrueType_Gen_Path skips percentage arithmetic for FWI_MEDIUM and
FW_NORMAL. Evidence: these functions in Driver/Font/TrueType/Adapter/
ttpath.c; InitDriversTransformMatrix in the same file; CalcScaleForWidths
in Adapter/ttwidths.c.

The EPS downloader creates a separate recording GState and sets its font
and style, leaving width and weight at their default values. AddMetricsStyles
applies the source run's width/weight separately. The driver's normal-value
guards leave percentage scaling inactive in that download state, so it does
not add a second width/weight factor. Evidence: Library/Trans/Graphics/Vector/EPS/Export/
exportText.asm:DownloadFont, EmitCharacter, AddMetricsStyles;
Include/Internal/fontDr.def:FontCommonAttrs default FCA_weight/FCA_width.

## Empty raster spans and bitmap fill counts

Region endpoints are inclusive. TrueType region rasterization rounds the
left endpoint upward and the right endpoint downward. A subpixel interval
can therefore contain no pixel (left > right). Reject it after clipping
in FreeType/ttraster.c:Vertical_Region_Sweep_Span. VidCom/vidcomOutput.asm:
DrawLRClippedRect also rejects such spans, including cached font data.

This protects a count boundary across the font and video drivers:
DrawSimpleRect passes right-left to the low-level rectangle routine.
Dumb/VidMem/Clr24/clr24Output.asm:DrawOptRect increments this count and
executes the pixel body before LOOP. For right-left=-1, the count becomes
zero and LOOP wraps it to 65535, causing a segment-wide overwrite. An
empty inclusive span must be rejected before this routine. A one-pixel
span (left == right) remains valid. All paths are under Driver/Font/TrueType
or Driver/Video as named above.

## Resolve font substitution before direct FontInfo lookup

GrGetFont only reads the selected GState font ID and size. It does not force
font resolution. FontDrFindFontInfo performs an exact ID lookup. To inspect
the font that GEOS will actually use, call FontDrLockFont with the locked
GState in DS, release its returned font handle with FontDrUnlockFont, then
read the updated GS_fontAttr before looking up FontInfo. Keep the GState
locked throughout. MemUnlock alone is not sufficient: DoFontLock calls
HandleP for a non-default font. NearUnlockFont unlocks the memory block and
calls HandleV. Leaving that semaphore held blocks the next font access
without a fatal-error warning.

FindFont/SubstituteFont calls LibFindBestFace. IsFontAvailable can match
manufacturer variants; LibFindBestFace writes the effective font ID, size
and style back into the GState. TrueType getFontID replaces manufacturer
bits with FM_TRUETYPE (0x5000) for configured mappings. An unresolvable
requested Nimbus ID can therefore select a valid TrueType outline font.
Do not classify the request as a bitmap font just because its exact FontInfo
lookup fails. Sample effective IDs after a configured maker substitution
are 0x1000 -> 0x5000 and 0x1200 -> 0x5200.

Evidence: Library/Kernel/Graphics/graphicsGetState.asm:GrGetFont;
graphicsFontDriver.asm:FontDrFindFontInfo; graphicsChars.asm:FontDrLockFont,
FindFont, SubstituteFont, IsFontAvail, DoFontLock, NearUnlockFont;
graphicsFont.asm:LibFindBestFace,
IsFontAvailable; Driver/Font/TrueType/Adapter/ttinit.c:getFontID.

## C nearest-face entry name

CInclude/font.h declares GrFindNearestPointsize, but its Watcom alias names
GRFINDNEARESTPOINTSIZE. The actual C wrapper and kernel export are named
GRFINTNEARESTPOINTSIZE. Code that needs this API must use the existing export
name or correct the binding; adding a new kernel export is not required.
The wrapper returns Boolean success and writes only the low byte of
styleFound, although the C argument points to a word. Initialize that word
before use. Evidence: CInclude/font.h (declaration and pragma Alias),
Library/Kernel/Graphics/graphicsFontC.asm:GRFINTNEARESTPOINTSIZE, and
Library/Kernel/geos.gp (export GRFINTNEARESTPOINTSIZE).

## PDF viewer and TrueType Unicode differences

The TrueType driver's GEOS byte map and PDFViewer's legacy map differ at
C6 and D7. The driver uses U+0394 and U+25C6; the viewer uses U+2206 and
U+25CA. Do not share these two complete maps without accounting for those
differences. Evidence: CInclude/Internal/geosUnicode.h, included by
Driver/Font/TrueType/Adapter/ttcharmapper.c, and
Appl/PDFViewer/gfxFont2.goh:geosCharMap. The native PDF exporter uses the
driver's map; PDFViewer's local TrueType selection retains Symbol fallback
for the legacy Increment/Lozenge bytes.

TrueType cache identity is weak for same-size file replacements:
ttinit.c:CalcMagicNumber returns zero, and ttacache.c uses the registered
filename, size and magic in cache comparisons. TTOE_magicWord must not be
treated as a content checksum.

## Transformed TrueType font cache entries

The persistent font-block cache does not accept transformed font blocks.
TrueType_Gen_Widths bypasses TrueType_Cache_LoadFontBlock when
FontMatrix.FM_flags has TF_COMPLEX, and skips the corresponding initial
cache write. TrueType_Gen_Chars also skips its glyph cache write when
FontBuf.FB_flags has FBF_IS_COMPLEX. The cache key itself contains point
size, width, weight and implemented styles, but no transformation matrix.
The guards are therefore required. Evidence: Driver/Font/TrueType/Adapter/
ttwidths.c:TrueType_Gen_Widths; ttchars.c:TrueType_Gen_Chars;
ttacache.c:TrueType_Cache_UpdateFontBlock; ttacache.h:TrueTypeCacheBufSpec.

The kernel's in-memory font lookup checks the complex-transform flag and
matrix separately (Library/Kernel/Graphics/graphicsChars.asm:IsFontInUse,
AddInUseEntry). These checks must also remain intact.

## C font width getter dispatch

The C entry GRGETFONTWIDTH must call GrGetFontWidth, which selects FCA_width.
GrGetFontWeight selects FCA_weight. The former wrapper called the weight
getter, so C callers read weight as width. Native assembly width queries
were unaffected. This matters for TrueType_Gen_Path and PDF glyph outlines:
a condensed run at normal weight could receive a full-width outline.
Evidence: Library/Kernel/Graphics/graphicsFontC.asm:GRGETFONTWIDTH;
graphicsFont.asm:GrGetFontWidth, GrGetFontWeight;
Driver/Font/TrueType/Adapter/ttpath.c:TrueType_Gen_Path;
Library/Trans/Graphics/Vector/PDF/pdfGeos.c:glyphPath.

## Missing-family fallback and device text

FontMapping assigns GEOS font IDs to installed TrueType family names; it is
not a general missing-font alias table. getFontID in
Driver/Font/TrueType/Adapter/ttinit.c reads the installed family's name and
replaces the mapped ID's manufacturer bits with FM_TRUETYPE.

If LibFindBestFace cannot find the requested family, it calls GrGetDefFontID.
This supplies both the system font ID and the system point size, replacing
the requested size. It also resets width and weight to normal. Evidence:
Library/Kernel/Graphics/graphicsFont.asm:LibFindBestFace (useDefaultFont,
bitmapFontFound); graphicsChars.asm:GrGetDefFontID and FindFont.

The default bitmap font has no transformed glyph data. UpdateFontOpts selects
GS_complexOpcode from FontBuf.FB_flags/FBF_IS_COMPLEX, and VidCom's character
code dispatches through that opcode. The resulting fixed device glyph can
therefore lose the requested rotation and scaling, including printer DPI
scaling. Evidence: graphicsChars.asm:UpdateFontOpts;
Driver/Video/VidCom/vidcomChars.asm (GS_complexOpcode dispatch).


## Native PDF standard fonts and embedded fonts

The native PDF exporter selects a standard PDF face before it tries TrueType
embedding. Base14Font maps Nimbus Mono to Courier, Nimbus Sans to Helvetica,
and Nimbus Roman to Times. Mapped TrueType IDs also require the expected
registered family name. PdfFontRegister is called only when Base14Font has
no match and the run can use PDF text. The exporter uses the registered
outline maker to check whether it can combine width and numeric weight in
Tz. TrueType and Nimbus use the product of the two percentages. Other
makers with non-default weight use native outlines.

PdfBegin writes all 14 standard font objects, even if they are unused.
A pdffonts list alone does not show which face paints the text. Check the
page's Tf and Tj operators and its font resource references. text groups
font glyphs into one text object per GEOS run, with ET before outline
fallback and decorations. PdfText writes one absolute Tm/Tj pair per
character to preserve native advances without PDF font-width tables.

Evidence: Library/Trans/Graphics/Vector/PDF/pdfGeos.c:Base14Font and text;
pdfStream.asm:PDFOUTLINEFONTMAKER; pdfWriter.c:PdfBegin, PdfEndPage and
PdfText.


## Transformed TrueType bitmap limits

TrueType bitmap glyph dimensions use bytes, and their drawing offsets use
signed bytes. IsRegionNeeded in Driver/Font/TrueType/Adapter/ttwidths.c must
use the original FontBuf.FB_height for its glyph-matrix size check.
AdjustFontBuf has already transformed FB_pixHeight; a 90-degree rotation
can make that value zero. Applying the glyph matrix to it again loses the
rotated extent and applies scaling twice.

The baseline and script offset checks must include both signs. A negative
offset outside the signed-byte range wraps by 256 pixels when stored in
CharData.CD_xoff or CD_yoff. A lower zoom can hide this error. Region glyphs
use signed-word offsets instead. Evidence: ttwidths.c:IsRegionNeeded and
AdjustFontBuf; Adapter/ttchars.c:TrueType_Gen_Chars;
Include/Internal/fontDr.def:CharData, RegionCharData. The bitmap/region
selection uses MAX_BITMAP_SIZE (125) from Adapter/ttadapter.h.
