"""Check production ZIP validation with Watcom and local Info-ZIP fixtures."""
from pathlib import Path
import os
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[3]
APP = ROOT / 'pcgeos/Appl/EnsUpd'
PACK = ROOT / 'pcgeos-packaging/pack-ensemble.sh'


def function(source, name):
    start = source.index('static ', source.index(name) - 30)
    return source[start:source.index('\n}', start) + 2]


HEADER = r'''
#include <stdio.h>
#include <string.h>
#include <ctype.h>
#include <stdlib.h>
#define _pascal
typedef unsigned short word;
typedef unsigned long dword;
typedef int Boolean;
typedef word FileHandle;
typedef word MemHandle;
typedef char PathName[198];
typedef char FileLongName[36];
typedef enum {
    OFFER_INVALID, OFFER_OK, NO_PLATFORM, WRONG_PLATFORM, WRONG_LANGUAGE,
    NO_CHANNEL, NO_LANGUAGE, BAD_DEPENDENCY
} OfferResult;
#define TRUE 1
#define FALSE 0
#define FA_SUBDIR 16
#define FA_LINK 64
#define FEA_NAME 1
#define ERROR_FILE_NOT_FOUND 2
#define FILE_CREATE_ONLY 1
#define FCF_NATIVE 0
#define FILE_DENY_RW 0
#define FILE_ACCESS_RW 0
#define FILE_ACCESS_R 0
#define FILE_DENY_W 0
#define CHUNK 4096
#define MAX_EXPANDED (512UL * 1024 * 1024)
#define NEW_FILE FILE_CREATE_ONLY
#define READ_FILE 0
#define GEOS_PART 1
#define BOX_PART 2
#define UNZ_OK 0
typedef struct { dword number_entry; } unz_global_info;
typedef struct {
    dword size_filename, disk_num_start, version_needed, flag;
    dword compression_method, compressed_size, uncompressed_size, external_fa, crc;
} unz_file_info;
typedef struct {
    char name[256];
    unz_file_info info;
    const char *dataP;
    int badCRC, shortRead;
} Entry;
typedef struct {
    char name[198];
    word attr;
    dword size, pos;
    const char *dataP;
} Node;
static Entry entries[4200];
static Node nodes[4300];
static word count, nodeCount, current, error;
static dword freeSpace, writes, zipPos, infoCalls, virtualCount;
static int queryError;
static char buffer[CHUNK * 2], netData[CHUNK * 4];
static char *ioP = buffer;
static PathName entryName, stagePath, oldPath, treePath, rootPath;
static char stageDir[40] = "PRIVDATA\\ENSUPD";
static char language[] = "EN", platform[] = "pm32";
static dword extracted, extractTotal;
static word stagedParts;
static void Check(int condition, const char *messageP)
{
    if (!condition) { printf("FAIL: %s\n", messageP); exit(1); }
}
static int Find(const char *nameP)
{
    word i;
    for (i = 0; i < nodeCount; i++)
        if (*nodes[i].name && !stricmp(nameP, nodes[i].name)) return i;
    return -1;
}
static word FileGetAttributes(const char *nameP)
{
    int i = Find(nameP);
    error = i < 0 ? ERROR_FILE_NOT_FOUND : 0;
    return i < 0 ? 0 : nodes[i].attr;
}
static word ThreadGetError(void) { return error; }
static word AddNode(const char *nameP, word attr)
{
    Node *nodeP;
    Check(nodeCount < 4300 && strlen(nameP) < sizeof(PathName), "node capacity");
    nodeP = &nodes[nodeCount++];
    memset(nodeP, 0, sizeof(*nodeP));
    strcpy(nodeP->name, nameP);
    nodeP->attr = attr;
    return nodeCount;
}
static int Parent(const char *nameP)
{
    char path[198], *endP;
    int i;
    strcpy(path, nameP);
    endP = strrchr(path, '\\');
    if (!endP) return TRUE;
    *endP = 0;
    i = Find(path);
    return i >= 0 && nodes[i].attr == FA_SUBDIR;
}
static word FileCreateDir(const char *nameP)
{
    if (Find(nameP) >= 0 || !Parent(nameP)) return 1;
    AddNode(nameP, FA_SUBDIR);
    return error = 0;
}
static word FileGetPathExtAttributes(const char *nameP, word attr, char *outP, word size)
{
    int i = Find(nameP);
    const char *leafP;
    (void)attr;
    if (i < 0) return 1;
    leafP = strrchr(nodes[i].name, '\\');
    leafP = leafP ? leafP + 1 : nodes[i].name;
    if (strlen(leafP) >= size) return 1;
    strcpy(outP, leafP);
    return error = 0;
}
static FileHandle FileOpen(const char *nameP, word flags)
{
    int i = Find(nameP);
    (void)flags;
    if (i < 0 || nodes[i].attr) return 0;
    nodes[i].pos = 0;
    return i + 1;
}
static FileHandle FileCreate(const char *nameP, word flags, word attr)
{
    (void)flags;
    if (Find(nameP) >= 0 || !Parent(nameP)) return 0;
    return AddNode(nameP, attr);
}
static dword FileSize(FileHandle fileH) { return nodes[fileH - 1].size; }
static word FileRead(FileHandle fileH, char *outP, word amount, int flags)
{
    Node *nodeP = &nodes[fileH - 1];
    (void)flags;
    if (amount > nodeP->size - nodeP->pos) amount = (word)(nodeP->size - nodeP->pos);
    if (nodeP->dataP) memcpy(outP, nodeP->dataP + nodeP->pos, amount);
    else memset(outP, 'x', amount);
    nodeP->pos += amount;
    return amount;
}
static word FileWrite(FileHandle fileH, const char *dataP, word amount, int flags)
{
    Node *nodeP = &nodes[fileH - 1];
    (void)flags;
    if (freeSpace < amount) return 0;
    if (strstr(nodeP->name, "\\NET.INI")) {
        Check(nodeP->size + amount <= sizeof(netData), "metadata capacity");
        memcpy(netData + nodeP->size, dataP, amount);
        nodeP->dataP = netData;
    }
    nodeP->size += amount;
    writes += amount;
    freeSpace -= amount;
    return amount;
}
static word FileClose(FileHandle fileH, int flags) { (void)fileH; (void)flags; return 0; }
static word FileCommit(FileHandle fileH, int flags) { (void)fileH; (void)flags; return 0; }
static word FileDelete(const char *nameP)
{
    int i = Find(nameP);
    if (i < 0) return 1;
    *nodes[i].name = 0;
    return 0;
}
static void FilePushDir(void) {}
static void FilePopDir(void) {}
static int FileSetCurrentPathRaw(word disk, const char *nameP)
{ (void)disk; (void)nameP; return TRUE; }
static word FileGetCurrentPath(char *outP, word size)
{ Check(!outP && !size, "disk-only query"); return 42; }
static dword DiskGetVolumeFreeSpace(word disk)
{ Check(disk == 42, "installation disk"); error = queryError; return freeSpace; }
static void ByteProgress(dword currentBytes, dword total)
{ Check(currentBytes <= total, "byte progress"); }
static int UnzGetGlobalInfo(MemHandle zipH, unz_global_info *infoP)
{ (void)zipH; infoP->number_entry = virtualCount ? virtualCount : count; return 0; }
static int UnzGoToFirstFile(MemHandle zipH) { (void)zipH; current = 0; return 0; }
static int UnzGoToNextFile(MemHandle zipH) { (void)zipH; current++; return 0; }
static int UnzGetCurrentFileInfo(MemHandle zipH, unz_file_info *infoP,
                                char *nameP, dword size, void *extraP,
                                dword extraSize, void *commentP, dword commentSize)
{
    Entry *entryP = &entries[virtualCount ? 0 : current];
    (void)zipH; (void)extraP; (void)extraSize; (void)commentP; (void)commentSize;
    infoCalls++;
    *infoP = entryP->info;
    if (nameP) {
        memset(nameP, 0, size);
        memcpy(nameP, entryP->name, strlen(entryP->name) < size ? strlen(entryP->name) : size);
    }
    return 0;
}
static int UnzOpenCurrentFile(MemHandle zipH) { (void)zipH; zipPos = 0; return 0; }
static int UnzReadCurrentFile(MemHandle zipH, char *outP, word amount)
{
    Entry *entryP = &entries[current];
    (void)zipH;
    if (entryP->shortRead) return amount - 1;
    if (entryP->dataP) memcpy(outP, entryP->dataP + zipPos, amount);
    else memset(outP, 'x', amount);
    zipPos += amount;
    return amount;
}
static int UnzCloseCurrentFile(MemHandle zipH)
{ (void)zipH; return entries[current].badCRC; }
'''

TESTS = r'''
static const char meta[] = "[system]\nversionTag = 601\nlanguageTag = EN\nplatform = pm32";
static void Add(const char *nameP, const char *dataP, dword size)
{
    Entry *entryP;
    Check(count < 4200 && strlen(nameP) < 256, "entry capacity");
    entryP = &entries[count++];
    memset(entryP, 0, sizeof(*entryP));
    strcpy(entryP->name, nameP);
    entryP->info.size_filename = strlen(nameP);
    entryP->info.uncompressed_size = entryP->info.compressed_size = size;
    entryP->info.external_fa = (nameP[strlen(nameP)-1] == '/' ? 0040755UL : 0100644UL) << 16;
    entryP->dataP = dataP;
}
static void Payload(const char *nameP, const char *dataP, dword size)
{
    char path[256];
    sprintf(path, "ENSEMBLE/FREEGEOS/601/%s", nameP);
    Add(path, dataP, size);
}
static void Reset(void)
{
    static const char *required[] = {"GSETUP.EXE", "GSETUP.BAT", "GACT.BAT", "GINST.BAT",
        "BOOT/GFS.IMG", "BOOT/SYSTEM/GEOS.GEO", "SETUP/ACTIVATE/LOADER.EXE",
        "SETUP/ACTIVATE/VERSION.TXT"};
    word i;
    nodeCount = count = stagedParts = 0;
    infoCalls = virtualCount = writes = 0;
    queryError = 0;
    freeSpace = 0xffffffffUL;
    AddNode("PRIVDATA", FA_SUBDIR);
    AddNode("PRIVDATA\\ENSUPD", FA_SUBDIR);
    AddNode("PRIVDATA\\ENSUPD\\GEOS", FA_SUBDIR);
    AddNode("FREEGEOS", FA_SUBDIR);
    AddNode("BASEBOX", FA_SUBDIR);
    strcpy(treePath, "PRIVDATA\\ENSUPD\\GEOS");
    Add("ENSEMBLE/FREEGEOS/SETUP.BAT", "setup", 5);
    Add("ENSEMBLE/ENSEMBLE.BAT", "launcher", 8);
    Payload("BOOT/NET.INI", meta, sizeof(meta)-1);
    for (i = 0; i < sizeof(required)/sizeof(required[0]); i++) Payload(required[i], 0, 1);
}
static Boolean Run(void)
{
    OfferResult result = OFFER_OK;
    return ExtractTree(1, GEOS_PART, "601", &result);
}
static Boolean Box(void)
{
    static const char *files[] = {"ensemble-run.sh", "ensemble-run.cmd",
        "ensemble-linux-deps.sh", "basebox.launch.templ.conf", "binl64/basebox",
        "binmac/basebox", "binnt64/basebox.exe", "binrpi64/basebox"};
    OfferResult result = OFFER_OK;
    char name[256];
    word i;
    Reset();
    count = 0;
    AddNode("PRIVDATA\\ENSUPD\\BASEBOX", FA_SUBDIR);
    strcpy(treePath, "PRIVDATA\\ENSUPD\\BASEBOX");
    Add("ENSEMBLE/BASEBOX/setup.cmd", "cmd", 3);
    for (i = 0; i < sizeof(files)/sizeof(files[0]); i++) {
        sprintf(name, "ENSEMBLE/BASEBOX/203/%s", files[i]);
        Add(name, 0, i == 4 ? 262UL * 1024 * 1024 : 1);
    }
    Add("ENSEMBLE/BASEBOX/setup.sh", "sh", 2);
    return ExtractTree(1, BOX_PART, "203", &result);
}
static void Retain(void)
{
    word i, fileH;
    char path[256], *p;
    for (i = 2; i < count; i++) {
        strcpy(path, entries[i].name + 9);
        for (p = path; *p; p++) if (*p == '/') *p = '\\';
        Check(CheckParents(path, FALSE, TRUE), "retained parents");
        fileH = AddNode(path, 0);
        nodes[fileH-1].size = entries[i].info.uncompressed_size;
        nodes[fileH-1].dataP = entries[i].dataP;
    }
}
int main(void)
{
    char name[256], path[198], manyLines[9000];
    word i;
    Reset(); Check(Run() && stagedParts == GEOS_PART, "no directories, setup first, final INI line");
    Reset(); strcpy(nodes[0].name, "privdata"); Check(Run(), "trusted private root case");
    Reset(); Add("ENSEMBLE/FREEGEOS/601/BOOT/", 0, 0);
    Add("ENSEMBLE/FREEGEOS/601/", 0, 0); Add("ENSEMBLE/", 0, 0);
    Check(Run(), "directories after children");
    Reset(); Payload("LongFileName.with.dots", 0, 1); Check(Run(), "ordinary non-DOS name");
    Reset(); Payload("abc/CON.txt", 0, 1); Check(!Run(), "device");
    Reset(); Payload("abc/../bad", 0, 1); Check(!Run(), "traversal");
    Reset(); Payload("abc//bad", 0, 1); Check(!Run(), "empty component");
    Reset(); Payload("file", 0, 1); Payload("FILE", 0, 1); Check(!Run(), "duplicate file alias");
    Reset(); Payload("a", 0, 1); Payload("a/b", 0, 1); Check(!Run(), "file before directory conflict");
    Reset(); Payload("a/b", 0, 1); Payload("a", 0, 1); Check(!Run(), "directory before file conflict");
    Reset(); Payload("a/b", 0, 1); AddNode("PRIVDATA\\ENSUPD\\GEOS\\a", FA_SUBDIR | FA_LINK);
    Check(!Run(), "linked parent");
    Reset(); Payload("a/b", 0, 1); Payload("A/c", 0, 1); Check(!Run(), "parent case alias");
    Reset(); Payload("link", 0, 1); entries[count-1].info.external_fa = 0120777UL << 16;
    Check(!Run(), "archive link");
    Reset(); entries[2].badCRC = 1; Check(!Run(), "CRC failure");
    Reset(); entries[2].shortRead = 1; Check(!Run(), "short extraction");
    Reset(); entries[2].info.size_filename++; Check(!Run(), "embedded NUL entry name");
    Reset(); freeSpace = 1; Check(!Run() && !writes, "insufficient space before writes");
    Reset(); queryError = 1; Check(!Run() && !writes, "free-space query failure");
    Reset(); Payload("large.bin", 0, 129UL * 1024 * 1024); Check(Run(), "file above 128 MiB");
    Reset(); Payload("large.bin", 0, 262UL * 1024 * 1024); Retain(); freeSpace = 5;
    Check(Run() && writes == 5 && !stagedParts, "retained payload comparison needs only setup bytes");
    Reset(); Retain(); nodes[Find("FREEGEOS\\601\\GSETUP.EXE")].size++;
    Check(!Run() && !stagedParts, "retained mismatch");
    Reset(); Retain(); nodes[Find("FREEGEOS\\601\\GSETUP.EXE")].attr = FA_LINK;
    Check(!Run() && !stagedParts, "retained linked file");
    Reset(); Payload("BOOT/@DIRNAME.000", 0, 3); Retain();
    Check(Run() && !stagedParts, "retained DOS directory header");
    Reset(); Payload("large.bin", 0, MAX_EXPANDED); Check(!Run() && !writes, "expanded ceiling");
    Reset(); Payload("large.bin", 0, MAX_EXPANDED - (sizeof(meta)-1) - 21);
    Check(Run() && extractTotal == MAX_EXPANDED, "exact expanded ceiling");
    Reset(); entries[2].info.uncompressed_size = 0xffffffffUL; Check(!Run(), "size overflow");
    Reset(); for (i = 0; i < 4100; i++) {sprintf(name, "Extra%u.dat", i); Payload(name, 0, 0);}
    Check(Run(), "more than 4096 entries");
    Reset(); virtualCount = 65535; freeSpace = 0;
    Check(!Run() && infoCalls == 65535, "classic ZIP entry count boundary");
    Reset(); strcpy(name, "abcdefghijklmnopqrstuvwxyz0123/abcdefghijklmnopqrstuvwxyz0123/");
    strcat(name, "abcdefghijklmnopqrstuvwxyz0123/abcdefghijklmnopqrstuvwxyz0123/LongFileName.data");
    Payload(name, 0, 1); Check(Run(), "path above 150 bytes");
    Reset(); memset(name, 'a', 199); name[199] = 0; Add(name, 0, 1);
    Check(!Run(), "entry buffer capacity");
    Reset(); strcpy(name, "abcdefghijklmnopqrstuvwxyz0123/abcdefghijklmnopqrstuvwxyz0123/");
    strcat(name, "abcdefghijklmnopqrstuvwxyz0123/abcdefghijklmnopqrstuvwxyz0123/abcdefghijklmnopqrstuvwxyz0123/end");
    Payload(name, 0, 1); strcpy(treePath, "PRIVDATA\\ENSUPD\\abcdefghijklmnopqrstuvwxyz0123");
    Check(!Run(), "full staging path capacity");
    Reset(); strcpy(path, "FREEGEOS/601/abcdefghijklmnopqrstuvwxyz0123456.glsl");
    Check(!SafePath(path, GEOS_PART), "HostFS name capacity");
    Reset(); strcpy(path, "BASEBOX/203/binl64/resources/shaders/_internal/checkerboard-dedither-linearize.glsl");
    Check(SafePath(path, BOX_PART) && strstr(path, "~DEBD17"), "shader workaround");
    Reset(); strcpy(path, "FREEGEOS/601/a/a/a/a/a/a/a/a/a/a/a/file");
    Check(!SafePath(path, GEOS_PART), "cleanup depth protection");
    Reset(); for (i = 0; i < 800; i++) memcpy(manyLines + i * 10, "; comment\n", 10);
    strcpy(manyLines + 8000, meta); entries[2].dataP = manyLines;
    entries[2].info.uncompressed_size = entries[2].info.compressed_size = strlen(manyLines);
    Check(Run(), "metadata after first 4 KiB");
    Reset(); entries[2].dataP = "[other]\nversionTag = BAD\n[SyStEm]\n VersionTag = 601\r\n LanguageTag = EN\nPlatform = pm32";
    entries[2].info.uncompressed_size = entries[2].info.compressed_size = strlen(entries[2].dataP);
    Check(Run(), "system scope and case-insensitive keys");
    Reset(); entries[2].dataP = "[system]\nversionTag=601\nlanguageTag=EN\nplatform=pm32\n[other]\nx=1\n[system]\nversionTag=601";
    entries[2].info.uncompressed_size = entries[2].info.compressed_size = strlen(entries[2].dataP);
    Check(!Run(), "duplicate metadata in repeated system section");
    Reset(); entries[2].dataP = "[system]\nversionTag=601\nlanguageTag=DE\nplatform=pm32\n";
    entries[2].info.uncompressed_size = entries[2].info.compressed_size = strlen(entries[2].dataP);
    Check(!Run(), "wrong language");
    Check(Box() && stagedParts == BOX_PART, "262 MiB Basebox without directory entries");
    printf("Watcom ZIP validation checks passed.\n");
    return 0;
}
'''


GEOS_FILES = ('GSETUP.EXE', 'GSETUP.BAT', 'GINST.BAT', 'GACT.BAT',
              'BOOT/GFS.IMG', 'BOOT/SYSTEM/GEOS.GEO',
              'SETUP/ACTIVATE/LOADER.EXE', 'SETUP/ACTIVATE/VERSION.TXT')
BOX_FILES = ('binl64/basebox', 'binmac/basebox', 'binnt64/basebox.exe',
             'binrpi64/basebox', 'ensemble-run.sh', 'ensemble-run.cmd',
             'ensemble-linux-deps.sh', 'basebox.launch.templ.conf')
META = b'[system]\nversionTag = 601\nlanguageTag = EN\nplatform = pm32'


def packaging(work):
    source = PACK.read_text()
    code = source[source.index('extract_component() {'):source.index('prepare_output_paths() {')]
    runner = work / 'pack.sh'
    runner.write_text('set -euo pipefail\ndie() { echo "$1" >&2; exit 1; }\n' + code +
                      '\nextract_component "$1" "$2" "$3" "$4"\n')

    def check(label, members, expected=True, component='FREEGEOS', language='EN',
              compression=zipfile.ZIP_DEFLATED, version=20):
        archive = work / (label + '.zip')
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as out:
            for name, content, mode in members:
                info = zipfile.ZipInfo(name)
                info.external_attr = mode << 16
                info.compress_type = compression
                info.extract_version = version
                out.writestr(info, content)
        dest = work / label
        dest.mkdir()
        result = subprocess.run(['bash', runner, archive, dest, component, language],
                                text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        if (result.returncode == 0) != expected:
            raise AssertionError(label + ': ' + result.stdout)

    def files(metadata=META):
        return [('ENSEMBLE/FREEGEOS/SETUP.BAT', b'setup', 0o100644),
                ('ENSEMBLE/ENSEMBLE.BAT', b'launcher', 0o100644),
                ('ENSEMBLE/FREEGEOS/601/BOOT/NET.INI', metadata, 0o100644)] + [
                    ('ENSEMBLE/FREEGEOS/601/' + name, b'x', 0o100644) for name in GEOS_FILES]

    check('NoDirectories', files())
    check('Stored', files(), compression=zipfile.ZIP_STORED)
    check('UnsupportedVersion', files(), False, version=45)
    check('UnsupportedCompression', files(), False, compression=zipfile.ZIP_BZIP2)
    check('LateDirectories', files() + [('ENSEMBLE/FREEGEOS/601/BOOT/', b'', 0o40755),
                                       ('ENSEMBLE/', b'', 0o40755)])
    check('LongNames', files() + [('ENSEMBLE/FREEGEOS/601/LongFileName.with.dots', b'x', 0o100644)])
    check('LateMetadata', files(b'; comment\n' * 800 + META))
    check('ScopedMetadata', files(b'[other]\nversionTag=BAD\n' + META))
    check('German', files(META.replace(b'EN\n', b'DE\n')), language='DE')
    for label, metadata in (
            ('WrongVersion', META.replace(b'601', b'602')),
            ('WrongLanguage', META.replace(b'EN\n', b'DE\n')),
            ('WrongPlatform', META.replace(b'pm32', b'other')),
            ('MissingLanguage', META.replace(b'languageTag = EN\n', b'')),
            ('Duplicate', META + b'\nversionTag=601'),
            ('RepeatedSystem', META + b'\n[other]\nx=1\n[system]\nversionTag=601'),
            ('NulMetadata', META + b'\0'),
            ('LongLine', META + b'\n;' + b'x' * 4095)):
        check(label, files(metadata), False)
    for label, names in (
            ('Traversal', ['abc/../bad']), ('Device', ['abc/CON.txt']),
            ('DuplicateFile', ['a', 'A']), ('FileParent', ['a', 'a/b']),
            ('ParentFile', ['a/b', 'a']), ('ParentAlias', ['a/b', 'A/c']),
            ('LongHostName', ['x' * 33]), ('Depth', ['a/' * 11 + 'b'])):
        check(label, files() + [('ENSEMBLE/FREEGEOS/601/' + name, b'x', 0o100644)
                                for name in names], False)
    for label, mode in (('Link', 0o120777), ('DeviceType', 0o20644), ('Pipe', 0o10644)):
        check(label, files() + [('ENSEMBLE/FREEGEOS/601/extra', b'x', mode)], False)
    check('DirectoryType', files() + [('ENSEMBLE/FREEGEOS/601/extra', b'', 0o40755)], False)
    check('DirectoryData', files() + [('ENSEMBLE/FREEGEOS/601/extra/', b'x', 0o40755)], False)
    check('LargeSetup', [(n, b'x' * 65536 if n.endswith('SETUP.BAT') else data, mode)
                         for n, data, mode in files()], False)
    box = [('ENSEMBLE/BASEBOX/setup.sh', b'setup', 0o100644),
           ('ENSEMBLE/BASEBOX/setup.cmd', b'setup', 0o100644)] + [
               ('ENSEMBLE/BASEBOX/203/' + name, b'x', 0o100644) for name in BOX_FILES]
    shader = 'ENSEMBLE/BASEBOX/203/binl64/resources/shaders/_internal/checkerboard-dedither-linearize.glsl'
    check('Shader', box + [(shader, b'x', 0o100644)], component='BASEBOX')
    check('MissingSetup', box[1:], False, component='BASEBOX')
    # Use the real entry point once, including language selection and output order.
    config = work / 'pack.conf'
    config.write_text('OUTPUT_DIR="' + str(work / 'Output') + '"\n' +
                      'GEOS_ZIP_URL="' + (work / 'NoDirectories.zip').as_uri() + '"\n' +
                      'GEOS_GERMAN_ZIP_URL="' + (work / 'German.zip').as_uri() + '"\n' +
                      'BASEBOX_ZIP_URL="' + (work / 'Shader.zip').as_uri() + '"\n' +
                      'ENSEMBLE_PACKAGE_VERSION=test\nBUILD_OPTIONAL_VARIANTS=yes\n' +
                      'DELETE_STAGED_ENSEMBLE_DIRS=yes\n')
    result = subprocess.run(['bash', PACK], env=dict(os.environ, PACK_ENSEMBLE_CONFIG=str(config)),
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        raise AssertionError('Complete packaging: ' + result.stdout)
    for language_dir, suffix in (('english', 'e'), ('german', 'd')):
        with zipfile.ZipFile(work / 'Output' / language_dir / ('enstest' + suffix + '.zip')) as out:
            assert out.namelist()[-3:] == ['ENSEMBLE/BASEBOX/setup.sh',
                                          'ENSEMBLE/BASEBOX/setup.cmd', 'ENSEMBLE/FREEGEOS/SETUP.BAT']
            assert out.read('ENSEMBLE/FREEGEOS/SETUP.BAT') == b'setup'
            assert out.read('ENSEMBLE/BASEBOX/setup.sh') == b'setup'
    print('Packaging ZIP validation checks passed.')


def main():
    source = (APP / 'ensupd.goc').read_text()
    package = (APP / 'package.h').read_text()
    functions = '\n\n'.join(function(source, name) for name in
                            ('AlphaNum(', 'SameName(', 'Device(', 'SafePath(', 'SkipSpace(', 'Trim('))
    functions += '\n\n' + '\n\n'.join(function(package, name) for name in
                                            ('Missing(', 'ExtractFile(', 'CheckParents(',
                                             'Metadata(', 'RequiredFile(', 'ExtractTree('))
    folder = APP / 'Test'
    folder.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='Validation', dir=folder) as temp:
        work = Path(temp)
        (work / 'check.c').write_text(HEADER + functions + TESTS)
        subprocess.run(['wcl386', '-q', '-bt=linux',
                        '-i=' + str(Path(os.environ['WATCOM']) / 'lh'),
                        '-fe=check', 'check.c'], cwd=work, check=True)
        subprocess.run([work / 'check'], check=True)
        packaging(work)


if __name__ == '__main__':
    main()
