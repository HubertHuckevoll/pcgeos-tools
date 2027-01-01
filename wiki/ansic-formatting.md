# ANSI C string formatting

Do not use %.4s or %.*s to limit the number of characters that sprintf
writes. The format parser skips the precision and the %s handler uses
the full string. Limit the source string first and include a terminating
zero. See Library/AnsiC/stdio.c, the precision parser and the string
cases in vsprintf and vsprintfsbcs.
