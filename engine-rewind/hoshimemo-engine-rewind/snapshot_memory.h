#ifndef FVP_SNAPSHOT_MEMORY_H
#define FVP_SNAPSHOT_MEMORY_H

#include <windows.h>

enum { SNAPSHOT_COUNT = 64, SNAPSHOT_MAX = 16 * 1024 * 1024 };

BOOL memory_history(char command, unsigned slot, const char *path, unsigned *rows);
BOOL memory_enabled(void);
unsigned memory_capture(const wchar_t *label, const void *data, DWORD size);
unsigned memory_select(HWND owner);
void memory_branch(unsigned tag);
DWORD memory_size(unsigned index);
BOOL memory_discard(unsigned index);
BOOL memory_prepare_load(unsigned index);
void memory_finish_load(void);
HANDLE memory_open(unsigned index);
BOOL memory_close(HANDLE handle, BOOL *closed);

#endif
