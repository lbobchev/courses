#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>

constexpr uintptr_t FLASH_BASE = 0x08000000u;
constexpr size_t FLASH_SIZE = 1u << 20;
constexpr uintptr_t RAM_BASE = 0x20000000u;
constexpr size_t RAM_SIZE = 128u << 10;

int main(int argc, char **argv)
{
    if (argc != 2) {
        fprintf(stderr, "usage: sim flash.bin\n");
        return 2;
    }
    int fd = open(argv[1], O_RDONLY);
    if (fd < 0) {
        perror("open");
        return 2;
    }
    void *flash = mmap((void *)FLASH_BASE, FLASH_SIZE, PROT_READ | PROT_WRITE | PROT_EXEC,
                       MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    void *ram = mmap((void *)RAM_BASE, RAM_SIZE, PROT_READ | PROT_WRITE,
                     MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
    if (flash == MAP_FAILED || ram == MAP_FAILED) {
        perror("mmap");
        return 2;
    }
    ssize_t n = read(fd, flash, FLASH_SIZE);
    if (n <= 0) {
        fprintf(stderr, "empty image\n");
        return 2;
    }
    close(fd);
    for (size_t i = 0; i < RAM_SIZE; i++)
        ((unsigned char *)ram)[i] = 0xAA;

    const uintptr_t *vectors = flash;
    uintptr_t entry = vectors[1];
    if (entry < FLASH_BASE || entry >= FLASH_BASE + (size_t)n) {
        fprintf(stderr, "reset vector 0x%lx is outside the image\n", (unsigned long)entry);
        return 3;
    }
    ((void (*)(void))entry)();
    return 4;
}
