#include <stdio.h>

void test_function(int x) {
    if (x > 0)
        printf("x is positive\n"); // VIOLATION: Rule 15.6 - missing compound statement braces
}
