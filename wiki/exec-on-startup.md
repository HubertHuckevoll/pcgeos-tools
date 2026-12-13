# Application launch at startup

In Library/User/User/userMain.asm, StartupAppls reads each execOnStartup entry as an application name. It passes one ALB_extraData value to all entries. UserDeleteStateFilesDialogResponse sets this value to zero. There is no per-entry argument parser.

StartupAppls_callback sets ALF_NO_ACTIVATION_DIALOG. StartupApplsBG_callback also sets ALF_OPEN_IN_BACK and ALF_DO_NOT_OPEN_ON_TOP. The background launch still opens the UI. Library/User/User/userUtils.asm stores the flags in ALB_launchFlags and clears only the queue request bit at dispatch.

Include/alb.def defines ALF_NO_ACTIVATION_DIALOG (0x02). CInclude/ui.goh defines the same value. The flag suppresses the activation dialog. It does not identify the caller. Library/User/Gen/genField.asm also sets it for the default launcher. The normal executable launch in Appl/FileMgrs2/CommonDesktop/CFolder/cfolderButton.asm starts with a zeroed launch block.

CInclude/Objects/gProcC.goh declares the launchBlock parameter of MSG_GEN_PROCESS_OPEN_APPLICATION. See CInclude/alb.goh for AppLaunchBlock.

To prevent a new application state file at shutdown, handle MSG_GEN_PROCESS_CREATE_NEW_STATE_FILE on the process class. Return NullHandle without calling the superclass. In Library/User/Proc/procClass.asm, createStateFile releases the application reference when this message returns zero. See Appl/PDFViewer/ui/pdfvu.goc for a GOC example. This does not disable execOnStartup.

For MSG_META_IACP_NEW_CONNECTION, a zero appLaunchBlock means an engine connection. With a block, only ALB_appMode zero or MSG_GEN_PROCESS_OPEN_APPLICATION means application mode. If justLaunched is nonzero, the initial launch already handled the block. See GenApplicationIACPNewConnection in Library/User/Gen/genAppCommonIACP.asm and CInclude/iacp.goh.
