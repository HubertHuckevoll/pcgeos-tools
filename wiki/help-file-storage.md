# Help text attribute storage

A HelpFileMapBlock stores VM handles for shared name, character, paragraph,
type, and graphic arrays. A saved help page contains text and runs only.
Each run token is an index in the corresponding shared element array.
Evidence: Include/helpFile.def (HelpFileMapBlock),
Appl/GeoWrite/Document/documentHelp.asm (CopyOneHelpPage,
MSG_VIS_TEXT_SAVE_TO_DB_ITEM with VTST_RUNS_ONLY), and
Library/User/Help/helpTextUtils.asm (HTConnectTextAttributes).

The help viewer reads type attributes during pointer movement, before a
link is activated. HelpTextPtr calls HTGetLinkForPos, which sends
MSG_VIS_TEXT_GET_TYPE. GetElement rejects an entry whose three-byte
reference count has WAAH_high equal to EA_FREE_ELEMENT (0xff). A run can
therefore cause TEXT_ATTRIBUTE_ELEMENT_IS_FREE when the pointer reaches
it, even if its hyperlink name is absent. Evidence:
Library/User/Help/helpTextClass.asm (HelpTextPtr, HTGetLinkForPos),
Library/Text/TextAttr/taType.asm (VisTextGetType), and taElement.asm
(GetElement).

A free element uses its low reference-count word as the next free token.
EAH_freePtr is the first token; 0xffff ends the list. Restoring a saved
entry requires a valid reference count and removal from the free list.
Fixed-size elements retain their other fields while free, but later
allocation can replace those fields. Evidence: Include/chunkarr.def
(ElementArrayHeader, RefElementHeader) and
Library/Kernel/LMem/lmemElementArray.asm (ElementArrayAddElement,
ElementArrayRemoveReference).
