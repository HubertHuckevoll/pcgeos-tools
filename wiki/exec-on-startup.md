# Application launch at startup

In Library/User/User/userMain.asm, StartupAppls reads each execOnStartup entry as an application name. It passes one ALB_extraData value to all entries. UserDeleteStateFilesDialogResponse sets this value to zero. There is no per-entry argument parser.

StartupAppls_callback sets ALF_NO_ACTIVATION_DIALOG. StartupApplsBG_callback also sets ALF_OPEN_IN_BACK and ALF_DO_NOT_OPEN_ON_TOP. The background launch still opens the UI. Library/User/User/userUtils.asm stores the flags in ALB_launchFlags and clears only the queue request bit at dispatch.

Include/alb.def defines ALF_NO_ACTIVATION_DIALOG (0x02). CInclude/ui.goh omits this name. The flag suppresses the activation dialog. It does not identify the caller. Library/User/Gen/genField.asm also sets it for the default launcher. The normal executable launch in Appl/FileMgrs2/CommonDesktop/CFolder/cfolderButton.asm starts with a zeroed launch block.

CInclude/Objects/gProcC.goh declares the launchBlock parameter of MSG_GEN_PROCESS_OPEN_APPLICATION. See CInclude/alb.goh for AppLaunchBlock.
