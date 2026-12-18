# Quick-transfer mouse routing

ClipboardStartQuickTransfer starts transfer feedback and state. A source gadget
must also send MSG_VIS_VUP_ALLOW_GLOBAL_TRANSFER after it registers the item.
Include/Objects/visC.def documents this message for any VisClass source gadget.
Library/Pref/Preffont/preffont.goc uses it after ClipboardRegisterItem.

Library/User/Vis/visClass.asm routes the message to the visible parent.
Library/User/Vis/visContentClass.asm:VisContentVupAllowGlobalTransfer forwards
it to the associated GenView. For a source in a window without a GenView,
Library/SpecUI/CommonUI/CWin/cwinPtr.asm:OpenWinAllowGlobalTransfer handles it
in OLWinClass. That handler ends the window grab and sends
MSG_FLOW_ALLOW_GLOBAL_TRANSFER. The FlowReleaseMouseHandler in
Library/User/User/userFlowInput.asm clears the active geode mouse grab.
A cursor change alone does not establish cross-window mouse routing.

Appl/FileMgrs2/CommonDesktop/CFolder/cfolderButton.asm:GenerateDragFileListItem
and BuildDragFileList define the CIF_FILES source format. CIFI_extra1 holds
the actual disk handle for feedback, while FQTH_diskHandle and FQTH_pathname
hold the source folder path. FileQuickTransferHeader is followed by the
FileOperationInfoEntry array. The data block is a VM chain with a zero
FQTH_nextBlock for a single block.
