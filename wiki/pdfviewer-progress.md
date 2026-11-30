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
