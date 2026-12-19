# File manager folder opening

CInclude/fmtool.goh and Include/fmtool.def declare MSG_FM_OPEN_FILES on
FileManagerClass. Its documented input is a memory-block chain containing
FileQuickTransferHeader and FileOperationInfoEntry records, not clipboard
VM blocks. The documented contract includes directory opening and receiver
cleanup of all input blocks. However, the current handler in
Appl/FileMgrs2/CommonDesktop/CTool/ctoolProcess.asm:FMOpenFiles is an empty
stub. The method is installed by CommonDesktop/CMain/cmainVariable.def when
INSTALLABLE_TOOLS is enabled. Do not treat this declaration as a working API.

ISDesk uses Appl/FileMgrs2/CommonDesktop/CUtil/cutilUtil.asm:
CreateNewFolderWindow and CreateFolderWindowCommon to create folder windows.
They accept a disk handle and folder path. For NewDesk, AX=NIL indicates
that no containing FolderRecord is supplied. The NewDesk object type is
also required. CheckFolderWindow brings an existing matching folder window
to the front rather than creating a duplicate and enforces the window limit.

CommonDesktop/CFolder/cfolderButton.asm:InheritAndCreateNewFolderWindow also
implements the single-window browse policy, which can reuse an unrelated
folder window. An external request for a separate folder window should not
blindly use this source-folder-dependent routine.

The default NewDesk folder token is nFDR, manufacturer 0. It is installed in
CommonDesktop/CMain/cmainMonikers.asm and used as a fallback in
CommonDesktop/CFolder/cfolderDisplay.asm:InitFileHeaderToken.
CommonIS/CArt/cmkrNDFileFolder.ui includes existing 15 by 15 tool monikers.
No new artwork is required for a small generic folder icon.
