# Memory compaction and manual cleanup

- Glue's `Fixed size should be reduced` warning is a heuristic at more than 1024 bytes, summing `sd->size` for `RESF_FIXED` resources. Uninitialized data and stack are reported separately, so this is not the full runtime fixed-memory footprint (`Tools/glue/geo.c:GeoPrepare`, resource summary loop and `fixedSize` test).
- Glue's large-resource warning starts above 10000 bytes per resource, not at the 64 KB segment limit. Its empty-code-segment message comes from moving zero-length, ungrouped CODE segments into dgroup so that they do not become geode resources. These messages alone do not indicate invalid output (`Tools/glue/geo.c:GeoPrepare`, empty CODE loop and resource summary loop).
- C `ThreadCreate` accepts a virtual far entry pointer: `Library/Kernel/Thread/threadC.asm:THREADCREATE` starts `_THREADCREATE_callback`, which invokes the entry through `ProcCallFixedOrMovable`; `Include/thread.def:ThreadCreateVirtual` explicitly documents that the C stub already accepts this. A movable resource containing a thread's whole lifetime loop remains locked for that invocation, including semaphore waits. Merely removing `fixed` therefore does not recover that code's memory while the thread lives; separate short-lived work from the lifetime loop (`Library/Kernel/Geodes/geodesResource.asm:ProcCallFixedOrMovable`).

- A C thread entry in movable code should return its word exit value. The
  `_THREADCREATE_callback` wrapper returns through `ProcCallFixedOrMovable`
  to release the code lock, then passes AX as the exit code to the kernel's
  `ThreadDestroy`. Calling C `ThreadDestroy` directly from movable code
  bypasses that return and raises
  `THREAD_DESTROY_CALLED_FROM_MOVABLE_RESOURCE` in EC builds. Do not mark
  a whole playback module fixed to suppress this warning. Evidence:
  `Library/Kernel/Thread/threadC.asm:THREADDESTROY/_THREADCREATE_callback`,
  `Library/Kernel/Geodes/geodesResource.asm:ResourceCallInt` return path,
  and `Appl/Audio/Bsqp/Main/subcode.goc:BQ_PlayThread`.

- GEOS compacts the global heap during allocation pressure and in the idle-time heap scrub thread. `CompactHeap` is a near, internal routine (`Library/Kernel/Heap/heapCore.asm`; `Library/Kernel/Heap/heapScrub.asm:HeapScrubThread`), with no application-level force-collection API. See also `TechDocs/Markdown/Concepts/cmemory.md`, section 15.2.2.4.
- The scrub thread runs at `PRIORITY_IDLE` (`Library/Kernel/Heap/heapInit.asm:HeapStartScrub`). It waits on `scrubSem` for `SCRUB_TIMEOUT = 60 * INTERRUPT_RATE` ticks, one minute (`Library/Kernel/Heap/heapConstant.def`; `Library/Kernel/kernelConstant.def:INTERRUPT_RATE`). On timeout it compacts the heap. `FindFree` can wake it earlier through `VScrub` near the danger level (`Library/Kernel/Heap/heapCore.asm`; `Library/Kernel/Heap/heapScrub.asm`). Thus there is no required continuous idle period; one minute is its periodic wake-up interval, subject to idle-priority scheduling.
- For a valid ordinary block, C `MemLock` returns NULL when the block has been discarded, not as a recoverable low-memory result. `HF_DYNAMIC` is only `HF_SWAPABLE`, so a live block allocated with it cannot be discarded by heap pressure (`CInclude/heap.h`; `Library/Kernel/Heap/heapHigh.asm:MEMLOCK/NearLock`; `heapLow.asm:FullLockNoReload`). If swapped out, locking uses `MemSwapIn`, which retries allocation via `AllocationFailure`; exhausted retries reach `NotifyAllocError` (retry or shutdown), rather than returning NULL (`heapSwap.asm:MemSwapIn`; `heapLow.asm:AllocationFailure/NotifyAllocError`; `TechDocs/Markdown/Concepts/cmemory.md`, section 15.3.4).
- Applications must free their own allocated blocks and chunks with `MemFree` and `LMemFree`; global compaction rearranges blocks and may discard or swap eligible blocks, but does not reclaim allocated data just because the application no longer uses it (`TechDocs/Markdown/Concepts/cmemory.md`, sections 15.2.2.3-4 and 15.3).
- To compact a specific LMem heap and return its unused space to the global heap, lock its block and call `LMemContract`. The block remains at the same address, but chunk pointers become invalid (`TechDocs/Markdown/Routines/rrouth_l.md:LMemContract`; `Library/Kernel/LMem/lmemCode.asm:LMemContract`; `CInclude/lmem.h`).
- VM file compaction is threshold-driven. In non-backup mode, it may happen on `VMUpdate`; in backup mode, on `VMSave`, `VMSaveAs`, or `VMRevert` (`TechDocs/Markdown/Concepts/cvm.md`, section 18.2.3.3).
- `VMOpen(..., VMO_TEMP_FILE, ...)` creates a temporary file in the passed directory and appends its generated name to the supplied name buffer. `VMClose()` closes it but does not delete it; callers that own temporary VM files must also `FileDelete()` the generated name. The VM manager's temp-file path calls `FileCreateTempFile()` in `Library/Kernel/VMem/vmemHigh.asm` (`VMOpen`) and later `FileClose()` in the same file (`VMClose`); `Library/Breadbox/Ijgjpeg/SUPPT/JMEMGEOS.c` shows the explicit close/delete pattern.
- `SysGetInfo(SGIT_LARGEST_FREE_BLOCK)` reports the largest allocatable block in bytes, but is not a cheap probe: `SGI_LargestFreeBlock()` calls `FindFree` with 0xffff, whose special path calls `CompactHeap` over the entire heap before returning the largest block. Do not poll it in a per-image or per-row diagnostic path (`Library/Kernel/Sys/sysStats.asm:SGI_LargestFreeBlock`; `Library/Kernel/Heap/heapCore.asm:FindFree`). `SGIT_NUMBER_OF_FREE_HANDLES` reports free kernel handles (`CInclude/sysstats.h`). BbxBrow's `EnforceObjCacheHandleLimits()` begins updating VM caches below 500 free handles to stay above a documented 200-handle system limit (`Appl/Breadbox/BbxBrow/cache/ObjectCache.goc`).
- The VM manager normally trims each VM file from 250 resident handles to 150 (`VMEnforceHandleLimit()` in `Library/Kernel/VMem/vmemLow.asm`, called by `VMAlloc()` in `vmemHigh.asm`). This per-file policy can still leave global handles scarce across several cache files. BbxBrow's explicit `VMEnforceHandleLimits(file, 20, 20)` is a stronger pressure response; its progress callback checks it while a graphic keeps adding VM blocks after the first cache insertion (`mime/GraphicImport.goc`, `cache/ObjectCache.goc`).
- A failed reload of a discarded code resource can leave the movable-call target segment zero: `FullLockReload` calls `DoReAlloc` with `HAF_STANDARD_NO_ERR` and then reads `HM_addr`; `RCI_call` raises `RCI_CALL_WANTS_TO_LEAP_INTO_SPACE` when its resulting call-vector segment is zero (`Library/Kernel/Heap/heapLow.asm:FullLockReload`, `Library/Kernel/Geodes/geodesResource.asm:RCI_call`). A stack stopped in `LockDiscardedResource` can therefore reflect heap pressure rather than a null source-level callback.

- Check IJGJPEG's actual virtual-array implementation in `Library/Breadbox/Ijgjpeg/SUPPT/JMEMMGR.c` (`realize_virt_arrays`, `ArrayStoreLockBlock`, `access_virt_sarray/barray`), rather than assuming it uses `SUPPT/JMEMGEOS.c` backing-store routines. The implementation whose `T_arrayStoreHeader` contains `blockArray` allocates one GEOS memory block per touched row, with `HF_DYNAMIC | HF_SHARABLE` and `HAF_NO_ERR`. These handles remain allocated until `ArrayStoreDestroy` during `free_pool(JPOOL_IMAGE)`; unlocking a row does not release its handle. It does not use a temporary VM file or `VMEnforceHandleLimits`. Progressive/multiple-scan decoding in `API/JDAPISTD.c:jpeg_start_decompress` consumes the input scans before the wrapper's output-scanline cancellation checks.
- Native `VMAlloc` allocates row memory through `VMGetMemSpace`, which adds `HAF_NO_ERR` (`Library/Kernel/VMem/vmemHigh.asm:VMAlloc`, `vmemLow.asm:VMGetMemSpace`). To recover from an initial row-memory shortage in a decoder, allocate with checked `MemAlloc(..., HAF_ZERO_INIT)` and transfer ownership with `VMAttach(file, 0, rowH)` instead. Native VM metadata allocation and paging still follow kernel failure behavior.

- `GLOBAL_HEAP_IS_CONGESTED_SO_THREAD_IS_SLEEPING` is the retry warning in `AllocationFailure`, not a fatal error or a free-handle count check. Its callers include `AllocHandleAndBytes` and expanding `DoReAlloc` when `HAF_NO_ERR` is set (`Library/Kernel/Heap/heapLow.asm`), and `MemSwapIn` (`heapSwap.asm`). It releases one heap semaphore acquisition, warns, sleeps for `ALLOCATION_RETRY_WAIT_TIME = 20` ticks, then reacquires the semaphore. `NUMBER_OF_ALLOCATION_RETRIES = 100` controls retries before `NotifyAllocError` (`heapConstant.def`). The warning alone does not identify the requesting subsystem; inspect the stopped thread stack.

- FJPEG and IJGJPEG have different working-storage paths. `FJpegImport` rejects progressive/multiple-scan images and falls back to `JpegImport` (`Library/Breadbox/ImpGraph/IMPBMP/impfjpeg.goc`; `MAIN/impgraph.goc`). FJPEG's `smalloc`/`fjpeg_smallocarr` use chained `malloc` allocations freed by `fjpeg_destroy_decompress` (`Library/Breadbox/Fjpeg/code/main.c`). Its component row buffers and upsampling buffers are allocated in `code/init.c:jinit_d_main_controller` and `jinit_upsampler`; they do not use IJGJPEG's virtual-array store. `AllocWatcherAllocate` only debits `AW_amount`, rather than allocating heap memory (`Library/Breadbox/ImpGraph/MAIN/awatcher.goc`), so importer `usedMem` is budget accounting, not a measurement of resident decoder memory.

- ImpGraph's `PRODUCT_FJPEG` variant still imports both decoder libraries (`Library/Breadbox/ImpGraph/impgraph.gp`); `MAIN/impgraph.goc:ImpJPG` tries `FJpegImport` first and calls `JpegImport` on a null result. FJPEG itself has no IJGJPEG library dependency (`Library/Breadbox/Fjpeg/fjpeg.gp`). The FJPEG wrapper references four tables defined in `IMPBMP/impjpeg.goc`: `color16downgrade`, `monoPattern`, `convertToAllowedDisplayClass`, and `convertToDisplayClass`; removing the IJG wrapper file also removes those shared definitions. `IMPBMP/impfjpeg.goc:FJpegImport` requires the current display class to be `DC_CF_RGB`, rejects progressive/multiple-scan JPEGs, and limits each dimension to 2048 and total pixels to 1024 * 1024. The Ensemble file tree selects the FJPEG variant (`Tools/build/product/bbxensem/bbxensem.filetree`), while Graphvwr, Dump, and the JPEG Impex translator independently import IJGJPEG (their `.gp` files).

- GEOS `malloc` is the AnsiC `_Malloc` wrapper (`CInclude/Ansi/stdlib.h`), backed by native GEOS allocations. Requests up to 511 bytes use fixed 1024-byte LMem heaps; larger requests use individual fixed blocks. `Library/AnsiC/malloc_asm.asm:_Malloc`, `MemAllocFixed`, and `MALLOC_LARGE_THRESHOLD` establish the policy; `MemAllocFixed` uses `HF_FIXED | HF_SHARABLE` through `MemAllocSetOwnerOrDefault`. Thus replacing `malloc` with a movable `MemAlloc` only permits movement while unlocked; persistent pointers must be reacquired or kept valid by locking.

- FJPEG uses replication upsampling: `Library/Breadbox/Fjpeg/code/decode.c:h2v2_upsample_a` physically copies each expanded chroma row into a second row; `sep_upsample_a` keeps that row group alive until its output rows are consumed, and `ycc_rgb_convert_a` only reads the component samples. `jinit_upsampler` in `code/init.c` allocates `max_v_samp_factor` full-width rows per subsampled component. ImpGraph also has an existing `[impgraph] lzgCompress=false` selection for PackBits scanline output (`IMPBMP/impfjpeg.goc`), avoiding `LZGAllocCompressStack`; `Library/Kernel/Heap/heapCompress.asm:LZGCompressStack` contains 256-word and 1024-word tables plus a 256-byte stack and thread bookkeeping.

- FJPEG sample-buffer lifetimes span more than their active phases. `code/decode.c:decompress_onepass_a` calls `decode_mcu_a` (which can call the streamed input callback through `fill_input_buffer_a`) before writing each component through IDCT; the entropy path does not consume `main.buffer` or `upsample.color_buf`. `sep_upsample_a` expands components separately, then color-converts their rows. `fullsize_upsample_a` aliases the main row-pointer array, and `upsample.next_row_out` can retain that alias across scanline calls. `code/main.c:fjpeg_smallocarr` embeds absolute row pointers in each allocation. A movable-buffer conversion therefore needs row-pointer rebuilding after relocation and alias refresh even when the upsampled row group is partially consumed. For ordinary 4:2:0 at width 2048, the three main buffers contain 32+8+8 KiB and the two expanded chroma buffers 4+4 KiB, excluding pointer tables; all three main buffers are movable between `fjpeg_read_scanlines` calls, while the two expanded chroma buffers remain fixed via `smalloc`. The wrapper rebuilds row pointers and full-size-component aliases when relocking, then clears those pointers before unlocking. A later lock failure releases every earlier acquired lock; destruction frees every allocated component handle, including after partial initialization.

- ImpGraph's IJGJPEG output scanline is wrapper-owned movable storage (`Library/Breadbox/ImpGraph/IMPBMP/impjpeg.goc:JpegImport`, `rowH`, `rowP`). It is locked for `jpeg_read_scanlines` and the wrapper's conversion/copy, then unlocked before compression, HugeArray append, and import-progress notification. `API/JDAPISTD.c:jpeg_read_scanlines` forwards the caller buffer synchronously; the main/post controllers, separate/merged upsamplers, color converters, and quantizers use caller output pointers only for that call (`DECOMP/JDMAINCT.c`, `JDPOSTCT.c`, `JDSAMPLE.c`, `JDMERGE.c`, `JDCOLOR.c`, `JQUANT1.c`, `JQUANT2.c`). Merged upsampling saves excess output in its own `spare_row`. Internal IJG pool allocations still use fixed AnsiC `malloc` via `SUPPT/JMEMMGR.c:alloc_small/alloc_large` and `SUPPT/JMEMGEOS.c:jpeg_get_small/jpeg_get_large`. The separate `cBuf` compression buffer also uses `HF_DYNAMIC` and a per-row lock/unlock.

- Nested `MemLock` calls increment the same block lock count; a callee's matching `MemUnlock` does not release its caller's lock (`TechDocs/Markdown/Concepts/cmemory.md`, section 15.3.4). `MSG_HTML_TEXT_RESOLVE_IMAGE` briefly locks/unlocks the image array before its later VM/region/cell work, but cannot release a caller's outer lock. `MSG_HTML_TEXT_INVALIDATE_IMAGE` also locks the array through GState creation and `DrawVarGraphic` (`Library/Breadbox/Html4Par/htmlclas/htmlclas.goc`). Cache item locks are reference counts, distinct from heap locks: `ObjCacheLockItem`/`ObjCacheUnlockItem` acquire `objCacheSem` and separately lock `objCacheArray`; final unlock of an `OCDF_NOCACHE` item can call `ObjCacheRemoveEntry` and free its VM chain (`cache/ObjectCache.goc`; `htmlview.goh:ObjCacheGrab`).

- PNGLib chunk metadata has a separate ownership handoff from the output bitmap. A successful `pngImportProcessChunks()` returns `idatChunksHan` to the caller; `pngImportInitIDATProcessingState()` stores it in `pngIDATState.idatChunksHan`, and `pngImportCleanupIDATProcessingState()` frees it along with the row/input buffers. An early exit between scanning and state initialization must release the metadata itself. Evidence: `Library/PngLib/pngimp.c` (these three routines), `Library/Breadbox/ImpGraph/IMPBMP/imppng.goc:PngImport`, and `Appl/Breadbox/Graphvwr/IMPBMP/imp_bmp.goc:ImpPNGProcessFile`.

- `ObjCallInstanceNoLock` returns DS fixed up to the original block after relocation; even a locked LMem/object block may move during a call. Do not restore a saved raw DS over that returned segment. Save chunk handles instead, and re-dereference instance pointers after calls. Evidence: `Library/Kernel/Object/objectClass.asm:ObjCallInstanceNoLock` (contract); `Library/User/Gen/genClassCommon.asm:GenGenSetUsable` forces specific building through `MSG_SPEC_SET_USABLE`.

- The zlib compressor retains the address of the caller's `z_stream` in
  `deflate_state.strm`. Keep `z_stream` in a locked block when the caller
  unlocks its own context between calls. Evidence:
  `Library/Breadbox/zlib/DEFLATE.c` (deflateInit2_, deflate, fill_window).

## Movable code and stable resource IDs

Adding a code segment can change implicit resource IDs. To fix the order,
list all existing resources in their linked order in the GP file, retain
their allocation attributes, enable nosort, and append new resources.
Tools/glue/parse.y records resource declarations in seg_Info; geo.c,
GeoPrepare, uses that list when noSort is set. Without nosort it sorts
resources by fixed/preload attributes. Check both EC and NC resource maps.

A near function pointer contains no code segment. Its caller and target
must stay in the same code resource. PDFViewer's Operator.func in gfx.h
is a near pointer: GfxExecOp and all opTab handlers stay in GFXCore.
Helpers in another resource must use far calls, including any calls back
to the core. gfx.goc keeps its near GfxObjFree in the operator loop and
uses the general ObjFree in moved helpers. Check compiler object code for
cross-segment calls as well as linker success.

## Browser progressive image callbacks

BbxBrow's `urltext/URLTextImages.goc:ProcessSingleGraphic` stores an exported
virtual pointer to `LoadGraphicProgressCallback`. The JPEG and GIF importers
invoke it through `ProcCallFixedOrMovable_pascal`
(`Library/Breadbox/ImpGraph/IMPBMP/impjpeg.goc`, `impfjpeg.goc`, `impgifc.goc`).
The callback can wait in `Block` for downloaded bytes
(`Appl/Breadbox/BbxBrow/urltext/URLTextImageProgress.goc`, LPCT_READ).
The movable-call resource lock therefore remains held during that wait.

Separate source files do not necessarily mean separate code resources.
BbxBrow combines several URLText modules with explicit compiler segment
pragmas and matching Watcom `-nt` settings in `local.mk`. Check both settings
when changing resource placement. Also check the stream helpers called by
the callback: a helper in another code resource requires that resource for
the call. Evidence: `urltext/MemStream.c`, `URLTextImageProgress.goc` and
`URLTextImages.goc`; kernel lock/return behavior in
`Library/Kernel/Geodes/geodesResource.asm:ResourceCallInt`.

BbxBrow's `mime/GraphicImport.goc` keeps the
`MSG_IMPORT_THREAD_ENGINE_IMPORT_GRAPHIC` handler, `ToolsImportGraphicByDriver`
and `ImportGraphicByNative` together in `ImportG_TEXT`. The handler calls these
wrappers synchronously; `ImportGraphicByNative` calls the decoder through
`ProcCallFixedOrMovable`. These wrappers therefore keep only their existing
import resource locked during decoding. A concurrent fetch can still lock
`LoadURL_TEXT`, which contains `urlfetch/URLLoad.goc` and the transfer-progress
routines at the end of `htmlview/HTMLViewStatus.goc`.
