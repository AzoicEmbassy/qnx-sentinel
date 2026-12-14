CC = qcc
TARGET_ARCH = gcc_ntox86_64
CFLAGS = -V$(TARGET_ARCH) -Wall -Wextra -O2
LDFLAGS = -lslog2

TARGET = pulse_worker
SRC = pulse_worker.c

all: $(TARGET)

$(TARGET): $(SRC)
	$(CC) $(CFLAGS) -o $(TARGET) $(SRC) $(LDFLAGS)

clean:
	rm -f $(TARGET) *.o

.PHONY: all clean
