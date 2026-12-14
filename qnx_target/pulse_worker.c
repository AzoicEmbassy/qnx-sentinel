#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <time.h>
#include <errno.h>
#include <sys/neutrino.h>
#include <sys/netmgr.h>
#include <sys/slog2.h>

#define PULSE_CODE_TIMER (_PULSE_CODE_MINAVAIL + 1)
#define PERIOD_NS        10000000L   /* 10 ms period */
#define DEFAULT_CYCLES   50

static uint64_t now_ns(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec * 1000000000ULL + (uint64_t)ts.tv_nsec;
}

int main(int argc, char *argv[]) {
    int cycles = (argc > 1) ? atoi(argv[1]) : DEFAULT_CYCLES;
    if (cycles <= 0) cycles = DEFAULT_CYCLES;

    /* Register slog2 buffer so QNX Sentinel can harvest real system logs */
    slog2_buffer_set_config_t buffer_config;
    slog2_buffer_t buffer_handle;
    memset(&buffer_config, 0, sizeof(buffer_config));
    buffer_config.buffer_set_name = "qnx_sentinel_probe";
    buffer_config.num_buffers = 1;
    buffer_config.verbosity_level = SLOG2_INFO;
    buffer_config.buffer_config[0].buffer_name = "telemetry";
    buffer_config.buffer_config[0].num_pages = 4;

    if (slog2_register(&buffer_config, &buffer_handle, 0) == -1) {
        perror("slog2_register");
        return EXIT_FAILURE;
    }

    int chid = ChannelCreate(0);
    if (chid == -1) {
        slog2f(buffer_handle, 0, SLOG2_ERROR, "ChannelCreate failed: %s", strerror(errno));
        perror("ChannelCreate");
        return EXIT_FAILURE;
    }

    int coid = ConnectAttach(ND_LOCAL_NODE, 0, chid, _NTO_SIDE_CHANNEL, 0);
    if (coid == -1) {
        slog2f(buffer_handle, 0, SLOG2_ERROR, "ConnectAttach failed: %s", strerror(errno));
        perror("ConnectAttach");
        return EXIT_FAILURE;
    }

    struct sigevent event;
    SIGEV_PULSE_INIT(&event, coid, SIGEV_PULSE_PRIO_INHERIT, PULSE_CODE_TIMER, 0);

    timer_t timer_id;
    if (timer_create(CLOCK_MONOTONIC, &event, &timer_id) == -1) {
        slog2f(buffer_handle, 0, SLOG2_ERROR, "timer_create failed: %s", strerror(errno));
        perror("timer_create");
        return EXIT_FAILURE;
    }

    struct itimerspec itime;
    itime.it_value.tv_sec = 0;
    itime.it_value.tv_nsec = PERIOD_NS;
    itime.it_interval.tv_sec = 0;
    itime.it_interval.tv_nsec = PERIOD_NS;

    slog2f(buffer_handle, 0, SLOG2_INFO, "Starting QNX pulse telemetry probe for %d cycles", cycles);
    printf("{\"status\":\"started\",\"cycles\":%d,\"period_ns\":%ld}\n", cycles, PERIOD_NS);

    uint64_t prev = now_ns();
    int64_t max_jitter_ns = 0;
    int64_t total_abs_jitter_ns = 0;

    if (timer_settime(timer_id, 0, &itime, NULL) == -1) {
        slog2f(buffer_handle, 0, SLOG2_ERROR, "timer_settime failed: %s", strerror(errno));
        perror("timer_settime");
        return EXIT_FAILURE;
    }

    struct _pulse pulse;
    for (int i = 0; i < cycles; i++) {
        int rcvid = MsgReceivePulse(chid, &pulse, sizeof(pulse), NULL);
        if (rcvid == -1) {
            slog2f(buffer_handle, 0, SLOG2_ERROR, "MsgReceivePulse error on cycle %d: %s", i, strerror(errno));
            perror("MsgReceivePulse");
            return EXIT_FAILURE;
        }

        uint64_t current = now_ns();
        int64_t delta = (int64_t)(current - prev);
        int64_t jitter = delta - PERIOD_NS;
        int64_t abs_jitter = (jitter < 0) ? -jitter : jitter;

        if (abs_jitter > max_jitter_ns) max_jitter_ns = abs_jitter;
        total_abs_jitter_ns += abs_jitter;
        prev = current;

        if (abs_jitter > 2000000L) { /* Warn if jitter exceeds 2 ms */
            slog2f(buffer_handle, 0, SLOG2_WARNING,
                   "High scheduling jitter detected at cycle %d: %lld ns", i, (long long)jitter);
        }
    }

    timer_delete(timer_id);
    ConnectDetach(coid);
    ChannelDestroy(chid);

    int64_t avg_jitter_ns = total_abs_jitter_ns / cycles;
    slog2f(buffer_handle, 0, SLOG2_INFO,
           "Probe complete: avg_jitter=%lld ns, max_jitter=%lld ns",
           (long long)avg_jitter_ns, (long long)max_jitter_ns);

    printf("{\"status\":\"completed\",\"cycles\":%d,\"avg_jitter_ns\":%lld,\"max_jitter_ns\":%lld}\n",
           cycles, (long long)avg_jitter_ns, (long long)max_jitter_ns);

    return EXIT_SUCCESS;
}
