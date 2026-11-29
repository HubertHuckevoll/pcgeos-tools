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
