/* arkhelper: the ARK app runs as `mobile`; the agent's enrollment secret and actions need root.
 * This setuid-root helper runs ONLY `ark <allow-listed subcommand>` with a fixed environment, never a shell.
 * Installed 4755 root:wheel by the package's postinst. */
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#if defined(ROOTHIDE)
#include <roothide.h>
#define ARK_PATH jbroot("/usr/bin/ark")
#define ARK_SH jbroot("/bin/sh")
#elif defined(ROOTLESS)
#define ARK_PATH "/var/jb/usr/bin/ark"
#define ARK_SH "/var/jb/bin/sh"
#else
#define ARK_PATH "/usr/bin/ark"
#define ARK_SH "/bin/sh"
#endif

static int allowed(int argc, char **argv) {
    if (argc == 2 && (!strcmp(argv[1], "status") || !strcmp(argv[1], "checkin") || !strcmp(argv[1], "info") ||
                      !strcmp(argv[1], "respring") || !strcmp(argv[1], "safemode")))
        return 1;
    if (argc == 3 && !strcmp(argv[1], "theme") && !strcmp(argv[2], "sync")) return 1;
    if (argc == 4 && !strcmp(argv[1], "theme") && !strcmp(argv[2], "sync") && !strcmp(argv[3], "--respring")) return 1;
    if ((argc == 4 || argc == 5) && !strcmp(argv[1], "enroll")) {
        /* server and code: letters, digits, . : - only; optional name: printable, no quotes */
        for (int i = 2; i < 4; i++)
            for (const char *p = argv[i]; *p; p++)
                if (!((*p >= 'a' && *p <= 'z') || (*p >= 'A' && *p <= 'Z') || (*p >= '0' && *p <= '9') ||
                      *p == '.' || *p == ':' || *p == '-'))
                    return 0;
        if (argc == 5)
            for (const char *p = argv[4]; *p; p++)
                if (*p < 0x20 || *p == '"' || *p == '\'' || *p == '`' || *p == '\\' || *p == '$') return 0;
        return 1;
    }
    return 0;
}

/* Defense in depth: only exec files owned by root and not writable by group/other. */
static int trusted(const char *path) {
    struct stat st;
    if (stat(path, &st) != 0) return 0;
    return st.st_uid == 0 && !(st.st_mode & (S_IWGRP | S_IWOTH));
}

int main(int argc, char **argv) {
    if (!allowed(argc, argv)) {
        fprintf(stderr, "arkhelper: not allowed\n");
        return 64;
    }
    if (!trusted(ARK_PATH) || !trusted(ARK_SH)) {
        fprintf(stderr, "arkhelper: %s or %s is not root-owned or is writable by others\n", ARK_PATH, ARK_SH);
        return 77;
    }
    if (setgid(0) != 0 || setuid(0) != 0) {
        fprintf(stderr, "arkhelper: not installed setuid root\n");
        return 77;
    }
    char *envp[] = {"PATH=/var/jb/usr/bin:/var/jb/bin:/usr/bin:/bin:/usr/sbin:/sbin", "HOME=/var/root", NULL};
    char *args[8] = {(char *)ARK_SH, (char *)ARK_PATH, NULL};
    int n = 2;
    for (int i = 1; i < argc && n < 7; i++) args[n++] = argv[i];
    args[n] = NULL;
    execve(ARK_SH, args, envp);
    perror("arkhelper: exec");
    return 126;
}
