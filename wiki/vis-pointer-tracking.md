# Pointer tracking in visual objects

VisCallChildUnderPoint in Library/User/Vis/visUtilsResident.asm sets UIFA_IN
for the child under the pointer. To detect movement outside the child in
the same window, use MSG_VIS_GRAB_MOUSE. The grab dispatch code in
Library/User/Vis/visContentCommon.asm (near VisTestPointInBounds) clears
UIFA_IN if the pointer is outside the object or in another window.
Release the grab and return MRF_REPLAY to route that event again.
See CInclude/Objects/visC.goh and CInclude/Objects/uiInputC.goh.
