#define WIN32_LEAN_AND_MEAN
#include "snapshot_memory.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { STORE_FIRST = 600, RAW_QUEUE_BUDGET = 40 * 1024 * 1024 };

typedef struct {
    LONG references;
    DWORD size;
    unsigned char bytes[];
} Blob;

typedef struct {
    unsigned tag;
    DWORD size;
    Blob *raw;
} Slot;

static SRWLOCK lock = SRWLOCK_INIT;
static INIT_ONCE initialized = INIT_ONCE_STATIC_INIT;
static char pipe_name[MAX_PATH];
static HANDLE changed;
static Slot slots[SNAPSHOT_COUNT];
static unsigned next_tag;
static size_t queued_bytes;
static uint64_t discard_mask;

static Blob *prepared;
static unsigned prepared_index;
static Blob *opened;
static HANDLE opened_handle;
static DWORD cursor;

static Blob *new_blob(DWORD size) {
    if (!size || size > SNAPSHOT_MAX) return NULL;
    Blob *blob = HeapAlloc(GetProcessHeap(), 0, sizeof(*blob) + size);
    if (blob) {
        blob->references = 1;
        blob->size = size;
    }
    return blob;
}

static void release_blob(Blob *blob) {
    if (blob && !InterlockedDecrement(&blob->references)) HeapFree(GetProcessHeap(), 0, blob);
}

static void clear_raw(Slot *slot) {
    if (!slot->raw) return;
    queued_bytes -= slot->raw->size;
    release_blob(slot->raw);
    slot->raw = NULL;
}

static HANDLE open_transport(void) {
    HANDLE pipe = CreateFileA(pipe_name, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING, 0, NULL);
    if (pipe == INVALID_HANDLE_VALUE && GetLastError() == ERROR_PIPE_BUSY && WaitNamedPipeA(pipe_name, 1000))
        pipe = CreateFileA(pipe_name, GENERIC_READ | GENERIC_WRITE, 0, NULL, OPEN_EXISTING, 0, NULL);
    if (pipe != INVALID_HANDLE_VALUE) {
        DWORD mode = PIPE_READMODE_MESSAGE;
        if (!SetNamedPipeHandleState(pipe, &mode, NULL, NULL)) {
            CloseHandle(pipe);
            return INVALID_HANDLE_VALUE;
        }
    }
    return pipe;
}

static BOOL send_message(HANDLE pipe, const void *message, DWORD length) {
    DWORD written = 0;
    return WriteFile(pipe, message, length, &written, NULL) && written == length;
}

static BOOL read_message(HANDLE pipe, void *message, DWORD length) {
    DWORD read = 0;
    return ReadFile(pipe, message, length, &read, NULL) && read == length;
}

static BOOL compress_slot(unsigned index, unsigned tag, const Blob *blob, uint64_t *live) {
    HANDLE pipe = open_transport();
    if (pipe == INVALID_HANDLE_VALUE) return FALSE;
    char request[40];
    int size = snprintf(request, sizeof request, "W %u %u", STORE_FIRST + index, tag);
    BOOL ok = send_message(pipe, request, size) && send_message(pipe, blob->bytes, blob->size) &&
              read_message(pipe, live, sizeof *live);
    CloseHandle(pipe);
    return ok;
}

static void discard_slots(uint64_t mask) {
    HANDLE pipe = open_transport();
    if (pipe == INVALID_HANDLE_VALUE) return;
    char request[24];
    int size = snprintf(request, sizeof request, "D %016llx", (unsigned long long)mask);
    unsigned char ack;
    if (send_message(pipe, request, size)) read_message(pipe, &ack, 1);
    CloseHandle(pipe);
}

static Blob *restore_slot(unsigned index, unsigned tag) {
    HANDLE pipe = open_transport();
    if (pipe == INVALID_HANDLE_VALUE) return NULL;
    char request[40];
    int size = snprintf(request, sizeof request, "R %u %u", STORE_FIRST + index, tag);
    DWORD length = 0;
    Blob *blob = NULL;
    if (send_message(pipe, request, size) && read_message(pipe, &length, sizeof length)) {
        blob = new_blob(length);
        if (blob && !read_message(pipe, blob->bytes, length)) {
            release_blob(blob);
            blob = NULL;
        }
    }
    CloseHandle(pipe);
    return blob;
}

// Caller holds the lock. A slot keeps its raw bytes until the background write completes.
static unsigned oldest_pending(void) {
    unsigned oldest = SNAPSHOT_COUNT;
    for (unsigned i = 0; i < SNAPSHOT_COUNT; ++i) {
        if (slots[i].raw && (oldest == SNAPSHOT_COUNT || slots[i].tag < slots[oldest].tag)) oldest = i;
    }
    return oldest;
}

static DWORD WINAPI compress_worker(void *unused) {
    (void)unused;
    while (WaitForSingleObject(changed, INFINITE) == WAIT_OBJECT_0) {
        for (;;) {
            AcquireSRWLockExclusive(&lock);
            uint64_t deleted = discard_mask;
            discard_mask = 0;
            if (deleted) {
                ReleaseSRWLockExclusive(&lock);
                discard_slots(deleted);
                continue;
            }
            unsigned index = oldest_pending();
            if (index == SNAPSHOT_COUNT) {
                ReleaseSRWLockExclusive(&lock);
                break;
            }
            const unsigned tag = slots[index].tag;
            Blob *blob = slots[index].raw;
            InterlockedIncrement(&blob->references);
            ReleaseSRWLockExclusive(&lock);

            uint64_t live = 0;
            BOOL ok = compress_slot(index, tag, blob, &live);
            AcquireSRWLockExclusive(&lock);
            if (slots[index].tag == tag) {
                if (ok) clear_raw(&slots[index]);
                else {
                    // Keep a usable raw copy and back off if the companion process is unavailable.
                    ReleaseSRWLockExclusive(&lock);
                    release_blob(blob);
                    Sleep(200);
                    continue;
                }
            }
            if (ok) {
                for (unsigned i = 0; i < SNAPSHOT_COUNT; ++i) {
                    if (!slots[i].raw && !(live & (UINT64_C(1) << i))) slots[i] = (Slot){0};
                }
            }
            ReleaseSRWLockExclusive(&lock);
            release_blob(blob);
        }
    }
    return 0;
}

static BOOL CALLBACK start_worker(INIT_ONCE *once, void *parameter, void **context) {
    (void)once;
    (void)parameter;
    (void)context;
    DWORD length = GetEnvironmentVariableA("FVP_BENCH_PIPE", pipe_name, sizeof pipe_name);
    if (!length || length >= sizeof pipe_name) return TRUE;
    changed = CreateEventW(NULL, FALSE, FALSE, NULL);
    if (!changed) return FALSE;
    HANDLE thread = CreateThread(NULL, 0, compress_worker, NULL, 0, NULL);
    if (!thread) {
        CloseHandle(changed);
        changed = NULL;
        return FALSE;
    }
    SetThreadPriority(thread, THREAD_PRIORITY_BELOW_NORMAL);
    CloseHandle(thread);
    return TRUE;
}

BOOL memory_enabled(void) {
    return InitOnceExecuteOnce(&initialized, start_worker, NULL, NULL) && changed;
}

BOOL memory_capture(unsigned index, const void *data, DWORD size) {
    if (index >= SNAPSHOT_COUNT || !memory_enabled()) return FALSE;
    Blob *blob = new_blob(size);
    if (!blob) return FALSE;
    memcpy(blob->bytes, data, size);

    AcquireSRWLockExclusive(&lock);
    clear_raw(&slots[index]);
    while (queued_bytes + size > RAW_QUEUE_BUDGET) {
        unsigned oldest = oldest_pending();
        clear_raw(&slots[oldest]);
        slots[oldest] = (Slot){0};
        discard_mask |= UINT64_C(1) << oldest;
    }
    slots[index] = (Slot){++next_tag, size, blob};
    queued_bytes += size;
    ReleaseSRWLockExclusive(&lock);
    SetEvent(changed);
    return TRUE;
}

DWORD memory_size(unsigned index) {
    if (index >= SNAPSHOT_COUNT) return 0;
    AcquireSRWLockShared(&lock);
    DWORD size = slots[index].size;
    ReleaseSRWLockShared(&lock);
    return size;
}

BOOL memory_discard(unsigned index) {
    if (index >= SNAPSHOT_COUNT || !memory_enabled()) return FALSE;
    AcquireSRWLockExclusive(&lock);
    BOOL existed = slots[index].size != 0;
    if (existed) {
        clear_raw(&slots[index]);
        slots[index] = (Slot){0};
        discard_mask |= UINT64_C(1) << index;
    }
    ReleaseSRWLockExclusive(&lock);
    if (existed) SetEvent(changed);
    return existed;
}

BOOL memory_prepare_load(unsigned index) {
    if (index >= SNAPSHOT_COUNT) return FALSE;
    AcquireSRWLockShared(&lock);
    Slot slot = slots[index];
    if (slot.raw) InterlockedIncrement(&slot.raw->references);
    ReleaseSRWLockShared(&lock);
    if (!slot.size) return FALSE;
    Blob *blob = slot.raw ? slot.raw : restore_slot(index, slot.tag);
    if (!blob) return FALSE;
    AcquireSRWLockExclusive(&lock);
    release_blob(prepared);
    prepared = blob;
    prepared_index = index;
    ReleaseSRWLockExclusive(&lock);
    return TRUE;
}

void memory_finish_load(void) {
    AcquireSRWLockExclusive(&lock);
    release_blob(prepared);
    prepared = NULL;
    ReleaseSRWLockExclusive(&lock);
}

HANDLE memory_open(unsigned index) {
    AcquireSRWLockExclusive(&lock);
    HANDLE handle = INVALID_HANDLE_VALUE;
    if (prepared && prepared_index == index && !opened_handle) {
        handle = CreateEventW(NULL, FALSE, FALSE, NULL);
        if (handle) {
            opened_handle = handle;
            opened = prepared;
            InterlockedIncrement(&opened->references);
            cursor = 0;
        } else {
            handle = INVALID_HANDLE_VALUE;
        }
    } else {
        SetLastError(ERROR_FILE_NOT_FOUND);
    }
    ReleaseSRWLockExclusive(&lock);
    return handle;
}

BOOL memory_close(HANDLE handle, BOOL *closed) {
    AcquireSRWLockExclusive(&lock);
    BOOL is_memory = opened_handle && handle == opened_handle;
    if (is_memory) {
        opened_handle = NULL;
        release_blob(opened);
        opened = NULL;
        *closed = CloseHandle(handle);
    }
    ReleaseSRWLockExclusive(&lock);
    return is_memory;
}

__declspec(dllexport) BOOL WINAPI rw_read(HANDLE handle, void *data, DWORD bytes, DWORD *read, OVERLAPPED *overlap) {
    AcquireSRWLockExclusive(&lock);
    if (!opened_handle || handle != opened_handle) {
        ReleaseSRWLockExclusive(&lock);
        return ReadFile(handle, data, bytes, read, overlap);
    }
    if (read) *read = 0;
    if (overlap || !read || (!data && bytes)) {
        ReleaseSRWLockExclusive(&lock);
        SetLastError(ERROR_INVALID_PARAMETER);
        return FALSE;
    }
    DWORD available = cursor < opened->size ? opened->size - cursor : 0;
    *read = bytes < available ? bytes : available;
    if (*read) memcpy(data, opened->bytes + cursor, *read);
    cursor += *read;
    ReleaseSRWLockExclusive(&lock);
    return TRUE;
}

__declspec(dllexport) DWORD WINAPI rw_size(HANDLE handle, DWORD *high) {
    AcquireSRWLockShared(&lock);
    if (!opened_handle || handle != opened_handle) {
        ReleaseSRWLockShared(&lock);
        return GetFileSize(handle, high);
    }
    DWORD size = opened->size;
    if (high) *high = 0;
    ReleaseSRWLockShared(&lock);
    return size;
}

__declspec(dllexport) DWORD WINAPI rw_seek(HANDLE handle, LONG distance, LONG *high, DWORD mode) {
    AcquireSRWLockExclusive(&lock);
    if (!opened_handle || handle != opened_handle) {
        ReleaseSRWLockExclusive(&lock);
        return SetFilePointer(handle, distance, high, mode);
    }
    LARGE_INTEGER offset;
    offset.LowPart = distance;
    offset.HighPart = high ? *high : (distance < 0 ? -1 : 0);
    DWORD base = mode == FILE_END ? opened->size : mode == FILE_CURRENT ? cursor : 0;
    if (mode > FILE_END || offset.QuadPart < -(int64_t)base ||
        offset.QuadPart > UINT32_MAX - (int64_t)base) {
        ReleaseSRWLockExclusive(&lock);
        SetLastError(ERROR_INVALID_PARAMETER);
        return INVALID_SET_FILE_POINTER;
    }
    DWORD result = cursor = (DWORD)(base + offset.QuadPart);
    if (high) *high = 0;
    ReleaseSRWLockExclusive(&lock);
    SetLastError(ERROR_SUCCESS);
    return result;
}
