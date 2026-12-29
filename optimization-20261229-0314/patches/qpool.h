#pragma once
#include "ggml-backend.h"
#include <stddef.h>
#include <stdint.h>

#define QPOOL_MAX_SLOTS 64

struct qcopy {
    struct ggml_tensor * dst;
    size_t offset;
    size_t skew;
    size_t n;
    size_t slot;
};

struct qpool_stats {
    uint64_t cmd_bufs;
    uint64_t copies;
    uint64_t bytes;
    uint64_t wait_calls;
    uint64_t wait_blocked;
    uint64_t wait_ns;
    uint64_t poll_calls;
    uint64_t poll_ready;
    uint64_t submit_ns;
    uint64_t alloc_cb_ns;
    uint64_t enc_ns;
    uint64_t commit_ns;
    uint64_t reject_bounds;
    uint64_t reject_ticket;
    uint64_t reject_dst;
    uint64_t reject_align;
    uint64_t reject_enc;
};

struct qpool {
    void * metal;
    uint8_t * base;
    size_t stride;
    size_t count;
    void * tickets[QPOOL_MAX_SLOTS];
    struct qpool_stats stats;
};

enum qaction {
    Q_INIT = 0,
    Q_COPY = 1,
    Q_WAIT = 2,
    Q_FREE = 3,
    Q_POLL = 4,
    Q_RESET_STATS = 5,
    Q_CAN_DIRECT = 6,
};

typedef bool (*qproc)(ggml_backend_t, enum qaction, struct qpool *, const struct qcopy *, size_t);
