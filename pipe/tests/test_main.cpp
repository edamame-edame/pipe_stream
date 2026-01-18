#include <gtest/gtest.h>

// すべてのテストを実行
int main(int argc, char** argv) {
    ::testing::InitGoogleTest(&argc, argv);
    return RUN_ALL_TESTS();
}
