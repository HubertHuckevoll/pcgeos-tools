# PDF Viewer decode progress

The viewer separates page decoding from drawing. PdfDecodePage in
Appl/PDFViewer/main/pdfEngine.c calls PdfDecodePageContent only when the
page is absent from the cache. PdfDrawPage draws the cached GString.
Screen display, printing, and clipboard copy all use PdfDecodePage.

The UI registers PDFDocProgressCallback in
Appl/PDFViewer/ui/pdfvu.goc, MSG_GEN_DOCUMENT_PHYSICAL_OPEN.
The callback runs on the process thread. The progress dialogs are UI
objects. PdfDecodePage sends PDF_PROGRESS_PAGE_BEGIN before decoding a
cache miss and PDF_PROGRESS_PAGE_END after any memory retry, on success,
error or cancellation. The UI opens PDFPageProgressDialog at begin and
closes both progress dialogs at end. Cache hits send neither event.
PDF_PROGRESS_PAGE updates ppValue. PdfProgressCaller in pdfEngine.h gives
the movable call gate a prototype with 32-bit counters; the engine and
GfxReportProgress use it to call the UI callback.

In Appl/PDFViewer/main/gfx.goc, GfxDrawImage and GfxDrawImageMask send
PDF_PROGRESS_IMAGE_BEGIN and PDF_PROGRESS_IMAGE_END only for images
that are not inline. These events open and dismiss PDFImageProgressDialog.
Image updates occur every 32 rows. Image stream setup occurs before the
begin event. GfxGo sends PDF_PROGRESS_PAGE after each group of 201
operators, using parser positions and stream length. These values describe
stream progress, not elapsed time. The event constants and callback type
are in Appl/PDFViewer/pdfEngine.h.

PDFImageInteractionClass handles IC_STOP by calling PdfCancelDecode for
currentlyDecodingDoc. The draw handler records a cancelled page so that
redrawing after dialog dismissal does not restart its decode.

## Text decode cost

A text object can cause many GEOS graphics calls even for one character.
In Appl/PDFViewer/main/gfx.goc, opBeginText saves the transform, sets an
identity text matrix and marks the font as changed. opSetFont and
opSetTextMatrix also mark the font as changed without an equality check.
setTextTransform then calls GfxUpdateFont and checks the font width before
saving and scaling the transform for the string. GfxUpdateFont compares the
font ID, point size and style with the current GEOS GState. Font setters
and GrSetFontWidth run only when the corresponding attributes differ.
These checks use the GState directly, so q/Q needs no separate font cache.
GfxStateSetTextMat in main/gfxState.c restores, saves and applies a GEOS
transform. doShowText places each character with its PDF advance and
records the result in the page GString. Thus short, separate text objects
increase both decode work and the number of cached graphics commands.

The local PDF exporter groups characters within each GEOS text run. In
Library/Trans/Graphics/Vector/PDF/pdfGeos.c, text opens BT before the first
font glyph, calls PdfTextFont only on a font change, and closes ET before
outline fallback or run completion. Decorations follow ET. PdfText in
pdfWriter.c writes only the absolute Tm position and Tj string. This keeps
GEOS widths and kerning without PDF font-width tables or TJ adjustments.
Empty and hidden runs create no text object. Font fallback can select
Symbol inside the same text object.
