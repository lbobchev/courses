#ifndef SANDBOX_H
#define SANDBOX_H

int sandbox_set_no_new_privs(void);
int sandbox_enter_userns(void);
int sandbox_last_cap(void);
int sandbox_drop_bounding_set(int *dropped);

#endif
