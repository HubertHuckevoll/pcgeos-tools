# IACP document text search

## Remote document access

GeoManager can launch an application and open a document for remote use.
In Appl/FileMgrs2/CommonDesktop/CFolder/cfolderPrint.asm, PrintGeosFile sets
ALF_OPEN_FOR_IACP_ONLY. LoadApplicationAndPrint uses PrintConnect, sends the
print request, sends MSG_GEN_DOCUMENT_CLOSE_IF_OPEN_FOR_IACP_ONLY, and closes
the connection. This flag does not specify a hidden document window.

MSG_META_IACP_DOC_OPEN_ACK supplies the document optr. Its contract requires
later messages to that object to go through IACP, with TravelOption -1,
because the server can exit. See CInclude/iacp.goh, IACPDocOpenAckParams.
IACPSendMessageAndWait returns the number of servers reached, not the result
registers of the target method. See Library/User/IACP/iacpMain.asm.

The close-if-IACP-only handler checks ATTR_GEN_DOCUMENT_OPEN_FOR_IACP_ONLY.
See Library/SpecUI/CommonUI/CMain/cmainDocumentMisc.asm,
GenDocumentCloseIfOpenForIACPConnectionOnly. IACP close can save a dirty
document. See the MSG_META_IACP_DOC_CLOSE_ACK contract in CInclude/iacp.goh.

## Existing text search operations

MSG_SEARCH is an interactive operation. VisTextSearch selects the match,
makes it the target, and changes the active search state. In contrast,
MSG_VIS_TEXT_SEARCH_FROM_OFFSET fills SearchFromOffsetReturnStruct without
that selection step. It consumes the SearchReplaceStruct memory block and
can traverse other text objects and wrap. See
Library/Text/TextSearchSp/tssMethodSearch.asm, VisTextSearch and
VisTextSearchFromOffset, and CInclude/Objects/vTextC.goh.

GeoWrite implements MSG_META_GET_OBJECT_FOR_SEARCH_SPELL for its document.
It visits articles, the main GrObj body, and master pages. Its GPC wrap
handling can show a question dialog. See
Appl/GeoWrite/Document/documentSearchSp.asm,
WriteDocumentGetObjectForSearchSpell and handleWrap.

GrObjBodyClass implements first/last/next/previous text-object lookup.
GrObjBodyFindTextCB accepts TextGuardianClass objects and gets their wards.
The body iterator uses ObjCompProcessChildren on the body draw list; this
callback does not descend into groups. Do not assume that this iterator
alone covers text inside groups. See
Library/GrObj/Body/bodyProcessChildren.asm,
GrObjBodyGetObjectForSearchSpell, GrObjBodyProcessAllGrObjsInDrawOrderCommon,
and GrObjBodyFindTextCB. Group children are removed from the body list; see
Library/GrObj/Body/bodyGroup.asm, GrObjBodyAddSelectedGrObjsToGroupCB.

GeoWrite's normal text export starts with GetFirstArticle. It does not
perform the complete search-object traversal. Do not use that export alone
as evidence that every text frame and master page was searched. See
Appl/GeoWrite/Document/documentImpex.asm, WriteDocumentExport.

For plain text buffers, TextSearchInString accepts an explicit length and
case/word options. TextSearchInHugeArray searches VM HugeArrays. Their C
interfaces are in CInclude/Objects/vTextC.goh. The ASCII translator converts
DOS bytes to GEOS characters with LocalDosToGeos before it inserts text.
See Library/Trans/Text/Ascii/Import/importMain.asm, ConvertBufferToGeos.

## Raw file searches

The PC kernel configuration sets COMPRESSED_VM to FALSE in
Library/Kernel/kernelConstant.def. VM block data compression is separate
from file compaction: VMCompressBlk uses LZGCompress under COMPRESSED_VM,
while VMDoCompress moves used disk blocks together. Both routines are in
Library/Kernel/VMem/vmemBlkManip.asm.

Small text uses an LMem chunk. Large text uses a VM HugeArray. SBCS text
characters are bytes. See Library/Text/TextStorage/tsSmallAccess.asm,
SmallGetCharAtOffset, and tsLargeAccess.asm, LargeLockTextPtr. A raw byte
scan can find contiguous stored text, but does not follow the logical
order between VM data blocks.

Ordinary GEOS file positioning excludes the outer GeosFileHeader. It does
not remove internal VM or LMem structures. See
Driver/IFS/DOS/Common/dosIO.asm, DOSHandleOpPosition. A byte scan of the
file body therefore needs no document parser, but cannot distinguish
current text from other stored bytes.
