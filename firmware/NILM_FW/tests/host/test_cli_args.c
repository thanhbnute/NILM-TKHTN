/* test_cli_args.c — thử common/cli_args: tách từ và đọc số nguyên của dòng lệnh */
#include <string.h>

#include "cli_args.h"
#include "tcheck.h"

TEST(cli_args_split_words)
{
    char line[] = "  cal  set 1 -2  ";
    char *av[4];
    uint8_t n = cli_args_split(line, av, 4);
    CHECK_EQ(n, 4);
    CHECK_STR(av[0], "cal");
    CHECK_STR(av[1], "set");
    CHECK_STR(av[2], "1");
    CHECK_STR(av[3], "-2");
}

TEST(cli_args_split_too_many_and_empty)
{
    char line[] = "a b c d e";
    char *av[3];
    CHECK_EQ(cli_args_split(line, av, 3), 255);   /* quá số từ cho phép */
    char empty[] = "   ";
    CHECK_EQ(cli_args_split(empty, av, 3), 0);
}

TEST(cli_args_u32_ok_and_bad)
{
    uint32_t v = 7;
    CHECK(cli_args_u32("0", &v));
    CHECK_EQ(v, 0);
    CHECK(cli_args_u32("4294967295", &v));
    CHECK_EQ(v, 4294967295U);
    v = 7;
    CHECK(!cli_args_u32("4294967296", &v));   /* tràn */
    CHECK(!cli_args_u32("", &v));
    CHECK(!cli_args_u32("12a", &v));
    CHECK(!cli_args_u32("-1", &v));
    CHECK(!cli_args_u32("+", &v));
    CHECK_EQ(v, 7);                            /* hỏng thì không ghi */
}

TEST(cli_args_i32_ok_and_bad)
{
    int32_t v = 7;
    CHECK(cli_args_i32("-2147483648", &v));
    CHECK_EQ(v, INT32_MIN);
    CHECK(cli_args_i32("2147483647", &v));
    CHECK_EQ(v, INT32_MAX);
    CHECK(cli_args_i32("+15", &v));
    CHECK_EQ(v, 15);
    v = 7;
    CHECK(!cli_args_i32("2147483648", &v));
    CHECK(!cli_args_i32("-2147483649", &v));
    CHECK(!cli_args_i32("-", &v));
    CHECK(!cli_args_i32("1-", &v));
    CHECK_EQ(v, 7);
}
