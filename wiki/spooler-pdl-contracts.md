# Spooler PDL completion and error handling

PrintPDLPage checks StartPage, SetPageTransform, PrintGString and EndPage
errors. PrintGString conversion faults should return GSRT_FAULT with carry
clear if the spooler must still destroy the loaded GString; a carry-set
return jumps past that cleanup. Evidence: Library/Spool/Process/
processPDL.asm:PrintPDLPage, loadGString, exitErr, checkFault.

ExitPrinterDriver checks DR_PRINT_END_JOB carry before copying job data.
On a new failure it calls StoppedByError and reports SERROR_CANNOT_CONVERT_PAGE;
CheckForErrors first preserves prior cancellation or an existing error.
Finalization errors matter even if all EndPage calls succeeded, because a PDL
backend can write required document metadata at EndJob. Evidence:
Library/Spool/Process/processThread.asm:ExitPrinterDriver, PrintFile,
StoppedByError, CheckForErrors.

# Printer options without driver UI

The spooler owns the Options dialog and its paper-size control. A printer
driver can return no custom UI and still use this dialog. Evidence:
Library/Spool/UI/uiPrintControl.ui:PrinterChangeBox, PrinterPageSizeControl.

Library/Spool/UI/uiSpoolSummonsUtils.asm:PrinterUICommon returns carry clear
and zero set when neither SSPI_UI_IN_DIALOG_BOX nor SSPI_UI_IN_OPTIONS_BOX
is set. This is success with no UI state to save. SavePrinterUIState must
keep this result when it frees the temporary JobParameters block.
SpoolChangeInteractionInitiate in UI/uiSpoolSummons.asm cancels opening the
dialog if SavePrinterUIState returns carry set.

# Printer device names are configuration identifiers

The printer category's device key is read into JP_deviceName in
Library/Spool/UI/uiPrintControl.asm. InitPrinterDriver in
Library/Spool/Process/processThread.asm passes this string to DRE_SET_DEVICE.
PrintSetDevice in Driver/Printer/PrintCom/printcomInfo.asm uses
EnumerateDevice to map the name to the driver's device table. Thus, a
DefPrinter name change must include an update of saved device values, or
support for the old name. The name is not only a display label.

The printer category's driver key supplies the installed file name to
GeodeUseDriver. The product template uses EC-long with the GEOS long
file name. Keep that name and the device name when changing the
permanent geode name or DOS file name to preserve this configuration.
Evidence: Library/Spool/Process/processLoop.asm (LoadPrinterDriver),
Library/User/User/userUtils.asm (UserLoadExtendedDriver), and
Tools/build/product/bbxensem/Template/net.ini.

# Printer Status and file output

Printer Status is part of spool.geo. It omits individual PPT_FILE printers
from its printer list and adds one shared "Print to File" entry when any
file-only printer is configured. With no file-only printer, it adds this
entry only if SUIO_PRINT_TO_FILE is set and another printer was added.
SUIO_PRINT_TO_FILE also controls the print dialog's "Printer / File"
destination selector. It does not disable a configured file-only printer.
Evidence for the selector: UI/uiSpoolSummonsExternal.asm:
SpoolSummonsInitializeUILevel; UI/uiPrintControl.ui:PrintToOptionsList.
Evidence: Library/Spool/Process/processControlPanel.asm:
SpoolBuildPrinterListFromInitFile, SpoolAddPrinterFromInitFile.
SpoolCheckJobAndPrinter in Process/processQueue.asm accepts all file jobs
without a printer-name check after the file queue is selected.

The panel shows the fixed "Printing" string for an active job. It does not
use JS_curPage or JS_totalPage. Its periodic refresh runs once per minute.
Evidence: Process/processControlPanel.asm:SpoolCreateJobStringFromID,
SpoolCopyPrintingToMoniker, SpoolPanelStartTimer;
UI/uiStrings.ui:printingString.

The PDL path already updates QI_curPhysPg and sends PSCT_NEW_PAGE through
GCNSLT_PRINT_JOB_STATUS before each physical page. SpoolInfoJob returns
the counters as JS_curPage and JS_totalPage. This also applies to the
native PDF printer, whose PrinterInfo selects PS_PDL.
Evidence: Process/processPDL.asm:PrintPDLPage;
Process/processThread.asm:BumpPhysPageNumber;
Process/processQueue.asm:SpoolInfoJob;
Driver/Printer/PDF/pdfDriverInfo.asm:pdfDeviceInfo.

# Stream callback interfaces during file output

A data threshold of one selects the byte callback interface in
Driver/Stream/stream.asm:StreamCheckDataNotify. For a reader callback,
AL is the byte and CX is SN_data. The buffered interface instead passes
SN_data in AX and the byte count in CX through StreamNotifyInt.

Driver/Stream/Filestr/filestrMain.asm:FilestrCommitData requires the
buffered interface: AX selects a FileStrData record. A byte callback
instead treats the output byte as a record offset and can read an invalid
FSD_file handle. StreamShutdown must preserve the callback interface when
it forces notification for the final bytes. It retains a threshold of one
for byte callbacks and uses zero to force buffered notification.
Evidence: Driver/Stream/stream.asm:StreamShutdown, StreamCheckDataNotify,
StreamNotifyInt; Driver/Stream/Filestr/filestrMain.asm:FilestrOpen,
FilestrCommitData; Include/Internal/strDrInt.def:StreamNotifier.

# Native PDF raster output

PdfRasterPaint uses 256-by-8 pixel tiles with separate coverage and RGB
passes. The EC progress warning occurs on the first tile of each drawing
operation and then every 64 tiles. The counter restarts for each call.
Evidence: Library/Trans/Graphics/Vector/PDF/pdfRaster.c:PdfRasterPaint.

RasterBounds starts with physical page bounds and returns those unchanged
for GR_DRAW_PATH, GR_FILL_PATH and GR_BRUSH_POLYLINE. Each such raster
operation therefore scans the whole page. Empty tiles still need the native
coverage replay and mask scan; only their RGB pass and PDF output are
skipped. A Letter page at 300 dpi has 10 by 413 candidate tiles.
Evidence: pdfRaster.c:RasterBounds and PdfRasterPaint.

A raster tile can produce many inline PDF images. pdfImage.c:imageTile
writes one scanline fragment at a time; RGB fragments contain at most
126 data bytes, or 42 pixels. Thus, an inline image count is not a count
of source graphics or raster drawing operations. Evidence:
pdfRaster.c:PdfRasterPaint; pdfImage.c:imageTile, PdfImageRowPart.

Masked inline images also contain per-row clip rectangles for mask runs.
imageHex emits uncompressed ASCIIHex, which doubles the pixel payload.
The EC warning handler in Swat stops at CWARNINGNOTICE, reads the caller
frame and resumes. warning-ignore-list suppresses the printed line, not
the breakpoint or its processing.
Evidence: pdfImage.c:imageTile, imageHex; Tools/swat/lib.new/swat.tcl:
_check_fatal_error; Tools/swat/lib.new/fatalerr.tcl:why-warning.

# Native PDF text outline fallback

pdfGeos.c:text writes each visible character through glyphPath when
nativeGlyphs is set. Triggers include outline style, zero font width or
weight, non-default weight with a maker other than TrueType or Nimbus, or
a family outside Base14Font when PdfFontRegister cannot supply an embedded
font. PdfFontRegister requires a supported physical TrueType face and can
reject synthetic faces.
glyphPath serializes a fresh positioned outline for each occurrence.
There is no reusable fallback-glyph resource. This route can produce
large page streams and no searchable PDF text, even with no raster images.
Evidence: Library/Trans/Graphics/Vector/PDF/pdfGeos.c:Base14Font, text,
glyphPath; pdfFont.c:PdfFontRegister; pdfStream.asm:PDFGETTTFFACE.

For font text, pdfGeos.c:text sets Tz at the start of each PDF text object.
It multiplies the effective GEOS width and weight and divides by 100.
The scale persists across BT and ET, so the writer also emits 100 percent
for text with normal width and weight. pdfWriter.c:PdfText
sets an absolute text matrix for each character to preserve its GEOS position.
The native TrueType outline path applies the width percentage to TM_e11
separately from italic shear. Evidence: pdfGeos.c:text; pdfWriter.c:PdfText;
Driver/Font/TrueType/Adapter/ttpath.c:TrueType_Gen_Path.
