"""Run the production publication functions with a Watcom host simulation."""
from pathlib import Path
import os
import subprocess
import tempfile

APP = Path(__file__).resolve().parents[3] / 'pcgeos/Appl/EnsUpd'


def function(source, name):
    start = source.index('static ', source.index(name) - 30)
    end = source.index('\n}', start) + 2
    return source[start:end]


def main():
    source = (APP / 'package.h').read_text()
    functions = '\n\n'.join(function(source, name) for name in
                            ('Missing(', 'PendingUpdate(', 'RecoverSetup(', 'CommitUpdate('))
    header = r'''
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define _pascal
typedef unsigned short word;
typedef int Boolean;
#define TRUE 1
#define FALSE 0
#define ERROR_FILE_NOT_FOUND 2
#define REQUEST "FREEGEOS\\SETUP.BAT"
#define SETUP_NEW "FREEGEOS\\SETUP.NEW"
#define GEOS_PART 1
#define BOX_PART 2
static word stagedParts;
static char oldPath[256];
static struct { struct { const char *tag; } geo, box; } offer = {{"601"}, {"203"}};
static char stagePath[256], stageDir[80] = "PRIVDATA\\ENSUPD";
static char names[16][256];
static int data[16], count, error, calls, failAt;
static int Find(const char *p)
{
    int i;
    for (i = 0; i < count; i++) if (!strcmp(names[i], p)) return i;
    return -1;
}
static void Add(const char *p, int value)
{
    strcpy(names[count], p);
    data[count++] = value;
}
static int FileGetAttributes(const char *p)
{
    error = Find(p) < 0 ? ERROR_FILE_NOT_FOUND : 0;
    return 0;
}
static int ThreadGetError(void) { return error; }
static int FileDelete(const char *p)
{
    int i = Find(p);
    if (++calls == failAt || i < 0) return 1;
    count--;
    strcpy(names[i], names[count]);
    data[i] = data[count];
    return 0;
}
static int FileMove(const char *from, const char *to, int a, int b)
{
    int i = Find(from);
    (void)a; (void)b;
    if (++calls == failAt || i < 0 || Find(to) >= 0) return 1;
    strcpy(names[i], to);
    return 0;
}
static int FileRename(const char *from, const char *leaf)
{
    char to[256], *p;
    if (strchr(leaf, '\\')) exit(20);
    strcpy(to, from);
    p = strrchr(to, '\\');
    strcpy(p ? p + 1 : to, leaf);
    return FileMove(from, to, 0, 0);
}
static void Check(int condition)
{
    if (!condition) { printf("Failed at fault %d, call %d\n", failAt, calls); exit(1); }
}
static void Reset(void)
{
    count = calls = failAt = error = stagedParts = 0;
    Add("PRIVDATA\\ENSUPD\\SETUP.BAT", 1);
    Add("PRIVDATA\\ENSUPD\\setup.sh", 2);
    Add("PRIVDATA\\ENSUPD\\setup.cmd", 3);
}
'''
    tests = r'''
int main(void)
{
    int cut, recovery, i;
    /* Fail before each publication write, including the final rename. */
    for (cut = 1; cut <= 6; cut++) {
        Reset(); failAt = cut;
        Check(!CommitUpdate(GEOS_PART | BOX_PART));
        Check(!PendingUpdate());
        Check(cut == 1 || Find(SETUP_NEW) >= 0);
        failAt = calls = 0;
        Check(RecoverSetup());
        Check(Find(SETUP_NEW) < 0);
        Check(Find("BASEBOX\\setup.sh") < 0 && Find("BASEBOX\\setup.cmd") < 0);
        Check(Find("BASEBOX\\setup.sh.new") < 0 && Find("BASEBOX\\setup.cmd.new") < 0);
    }
    /* An interrupted recovery must keep its guard until host setup is gone. */
    for (recovery = 1; recovery <= 3; recovery++) {
        Reset(); failAt = 6;
        Check(!CommitUpdate(GEOS_PART | BOX_PART));
        calls = 0; failAt = recovery;
        Check(!RecoverSetup());
        Check(Find(SETUP_NEW) >= 0);
        calls = failAt = 0;
        Check(RecoverSetup());
    }
    Reset();
    stagedParts = GEOS_PART | BOX_PART;
    Add("PRIVDATA\\ENSUPD\\GEOS", 4);
    Add("PRIVDATA\\ENSUPD\\BASEBOX", 5);
    Check(CommitUpdate(GEOS_PART | BOX_PART));
    Check(data[Find("FREEGEOS\\601")] == 4 && data[Find("BASEBOX\\203")] == 5);
    Check(PendingUpdate() && Find(SETUP_NEW) < 0);
    Check(data[Find(REQUEST)] == 1);
    Check(data[Find("BASEBOX\\setup.sh")] == 2);
    Check(data[Find("BASEBOX\\setup.cmd")] == 3);
    i = calls;
    Check(!RecoverSetup() && !CommitUpdate(GEOS_PART | BOX_PART) && calls == i);
    Reset();
    Check(CommitUpdate(GEOS_PART));
    Check(PendingUpdate() && Find("BASEBOX\\setup.sh") < 0);
    Check(Find("PRIVDATA\\ENSUPD\\setup.sh") >= 0);
    Reset(); Add(REQUEST, 9);
    Check(!CommitUpdate(GEOS_PART | BOX_PART) && data[Find(REQUEST)] == 9 && !calls);
    Reset(); Add("BASEBOX\\setup.sh", 9);
    Check(!CommitUpdate(GEOS_PART) && !calls);
    Reset(); Add(SETUP_NEW, 9);
    Check(!CommitUpdate(GEOS_PART | BOX_PART) && !calls);
    puts("Publication and recovery checks passed.");
    return 0;
}
'''
    with tempfile.TemporaryDirectory(prefix='Publication', dir=Path(__file__).resolve().parent) as folder:
        work = Path(folder)
        (work / 'check.c').write_text(header + functions + tests)
        subprocess.run(['wcl386', '-q', '-bt=linux',
                        '-i=' + str(Path(os.environ['WATCOM']) / 'lh'),
                        '-fe=check', 'check.c'],
                       cwd=work, check=True)
        subprocess.run([work / 'check'], check=True)


if __name__ == '__main__':
    main()
