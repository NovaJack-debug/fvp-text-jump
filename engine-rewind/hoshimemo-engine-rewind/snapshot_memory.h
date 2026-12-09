#ifndef FVP_SNAPSHOT_MEMORY_H
#define FVP_SNAPSHOT_MEMORY_H

#include <windows.h>

enum { SNAPSHOT_COUNT = 64, SNAPSHOT_MAX = 16 * 1024 * 1024 };

BOOL memory_enabled(void);
BOOL memory_capture(unsigned index, const void *data, DWORD size);
DWORD memory_size(unsigned index);
BOOL memory_discard(unsigned index);
BOOL memory_prepare_load(unsigned index);
void memory_finish_load(void);
HANDLE memory_open(unsigned index);
BOOL memory_close(HANDLE handle, BOOL *closed);

#endif
