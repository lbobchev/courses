#include <stdio.h>
#include <string.h>

struct account {
    char name[8];
    int balance;
};

int main(void)
{
    struct account acct = {.name = "", .balance = 100};
    const char *input = "customer-long-name";
    strncpy(acct.name, input, 12);
    acct.name[7] = '\0';
    printf("%s has %d\n", acct.name, acct.balance);
    return 0;
}
