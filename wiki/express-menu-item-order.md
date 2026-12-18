# Express menu panel item order

Library/User/UI/uiExpress.asm:ExpressMenuControlCreateItem adds system tray
objects with MSG_GEN_ADD_CHILD. CEMCIF_SYSTEM_TRAY is 4, so it does not match
the test for EMCF_CONTROL_PANEL (0x8) or EMCF_UTILITIES_PANEL (0x2) that selects
MSG_EMC_PANEL_ADD_CHILD. Standard tray items therefore follow request order.

EMCPanelInteractionAddChild sorts control and utilities panel items using
CEMCIP_itemPriority. It appends CEMCIP_STANDARD_PRIORITY items directly,
without stored priority data or sorting. Other priorities are stored as
TEMP_GEN_EMC_PANEL_ITEM_PRIORITY. EMCPanelInteractionProcessChild inserts a
new item before the first child without that attribute, or before a child
with a higher signed priority. CEMCIP_STANDARD_PRIORITY is CCO_LAST (0x7fff)
in Include/Objects/eMenuC.def and Include/Objects/metaC.def.

# Reordering an existing visible generic object

MSG_GEN_MOVE_CHILD changes only GI_link. MSG_VIS_MOVE_CHILD changes only
VI_link. Both call ObjCompMoveChild, which removes and adds the selected link.
See Library/User/Gen/genClassBuild.asm:GenMoveGenChild,
Library/User/Vis/visComp.asm:VisCompMoveVisChild, and
Library/Kernel/Object/objectComposite.asm:ObjCompMoveChild. Moving to CCO_LAST
avoids child-index adjustment. Mark the visual parent's geometry invalid
to request layout after a visible reorder. OLMenuWinVisAddChild in
Library/SpecUI/CommonUI/CWin/cwinMenu.asm uses a visible move to keep Exit last.

VGA_NOTIFY_GEOMETRY_VALID enables MSG_VIS_NOTIFY_GEOMETRY_VALID after child
positioning. Library/User/Vis/visUtilsClass.asm:VisSendPositionAndInvalIfNeeded
sends it even when bounds have not changed. Its caller can still be traversing
the parent's children. Queue list changes rather than change those links
inside the notification. A queued handler must recheck that its visual master
exists, the object is realized, and the links still require a move.
