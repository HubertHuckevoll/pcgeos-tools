# VisText read ranges

For MSG_VIS_TEXT_GET_TEXT_RANGE, give an end position at or before the
current text length. The EC check in TA_GetTextRange raises
VIS_TEXT_ILLEGAL_TEXT_POSITION for a numeric end beyond the text.
VisTextGetTextRange calls that check before it clamps the offsets. The
comment in CInclude/Objects/vTextC.goh describes the clamp but omits
the earlier EC check.

Use TEXT_ADDRESS_PAST_END to request the full text if the destination
can hold it. For a fixed buffer, get the actual text size and check
the capacity, including the null terminator. Prevent edits between
the size query and the copy.

Evidence: Library/Text/TextAttr/taRange.asm (TA_GetTextRange),
Library/Text/Text/textMethodGet.asm (VisTextGetTextRange), and
CInclude/Objects/Text/tCommon.h (TEXT_ADDRESS_PAST_END).
