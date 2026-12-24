# Creating exchange files without a GEOS header

Use FCF_NATIVE with FileCreate when another DOS/host application must read the
file bytes directly (for example RIFF/WAVE). Without it, the DOS filesystem
can create a GEOS data file with a header that FileRead/FileWrite hide from
the GEOS caller. The name passed with FCF_NATIVE must be valid for the native
filesystem; ordinary DOS requires 8.3 names. FILE_CREATE_ONLY refuses existing
files and is useful for protecting an input or an unrelated existing output.

FCF_NATIVE_WITH_EXT_ATTRS is not a substitute for a header-free exchange file:
Driver/IFS/DOS/Common/dosPath.asm:handleGeosCreate checks that flag to validate
the long name as a native name, then createGeosUsingNativeName calls
DOSInitGeosFile with GFT_DATA. Evidence: Library/Kernel/File/fileOpenClose.asm:
FileCreate contract; TechDocs/Markdown/Routines/rroute_f.md:FileCreate;
TechDocs/Markdown/Asmref/asmstrdf.md:FileCreateFlags.

HostFS v1 can open a file with its GEOS header visible. FFAF_RAW (0x80)
is in Include/Internal/fileInt.def, FullFileAccessFlags. HostFSAllocOp
in Driver/IFS/HostFS/hostfsPath.asm passes the access byte to the host.
Basebox 2.2-beta1 src/geos/hostfs_volume.cpp uses the flag in open_host
to set the header skip to zero. HostFS hides @DIRNAME.000 in its
directory listing. It limits new names to 32 bytes and can show a short
alias for a longer host name. See make_host_name and lookup.

For a directory move on the same HostFS volume, FileMove(source, dest,
0, 0) accepts two paths relative to the current directory. FileMoveCommonReal
sends FSPOF_MOVE_FILE to the driver. It does not recursively copy a
directory if the move fails. See Library/Kernel/File/fileFile.asm
(callFSD and ensureSrcNotDir) and Driver/IFS/HostFS/hostfsPath.asm
(HFF_MOVE and move).

## HostFS free-space query

After FileSetCurrentPathRaw selects a HostFS root, FileGetCurrentPath with a
zero buffer size returns its disk handle without copying a path. Pass this
handle to DiskGetVolumeFreeSpace and check ThreadGetError before using the
32-bit byte count. The C wrapper clears the error on success and stores the
FileError on failure. A standard-path constant passed directly to the disk
query resolves to topLevelDiskHandle, not an arbitrary HostFS mount.

Evidence: CInclude/file.h and disk.h; Library/Kernel/File/filePath.asm
(FileGetCurrentPath, cx may be zero); Library/Kernel/Disk/diskHigh.asm
(DiskVolumeOp); diskC.asm (DISKGETVOLUMEFREESPACE); and
Driver/IFS/HostFS/hostfsDisk.asm (HostFSDiskFindFree, HFF_DISK_INFO).
The query does not reserve space against other host writes.
