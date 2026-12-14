#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <sys/neutrino.h>
#include <sys/slog2.h>

int main(void) {
    slog2_buffer_set_config_t cfg;
    slog2_buffer_t buf;
    memset(&cfg, 0, sizeof(cfg));
    cfg.buffer_set_name = "qnx_sentinel_fault_demo";
    cfg.num_buffers = 1;
    cfg.verbosity_level = SLOG2_INFO;
    cfg.buffer_config[0].buffer_name = "faults";
    cfg.buffer_config[0].num_pages = 2;
    slog2_register(&cfg, &buf, 0);

    /* Intentional bug: attempting to send a pulse to an invalid connection ID (9999) */
    int invalid_coid = 9999;
    int rc = MsgSendPulse(invalid_coid, 255, _PULSE_CODE_MINAVAIL, 42);
    if (rc == -1) {
        slog2f(buf, 0, SLOG2_ERROR,
               "FAULT in sample_fault_demo: MsgSendPulse(coid=%d, prio=255) failed with errno=%d (%s)",
               invalid_coid, errno, strerror(errno));
        fprintf(stderr, "Fatal QNX IPC error: %s (errno=%d)\n", strerror(errno), errno);
        return EXIT_FAILURE;
    }

    return EXIT_SUCCESS;
}
