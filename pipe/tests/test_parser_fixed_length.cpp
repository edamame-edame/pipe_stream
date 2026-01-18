#include <gtest/gtest.h>
#include "parser_fixed_length.hpp"

using namespace msgstream;

class FixedLengthParserTest : public ::testing::Test {
protected:
    void SetUp() override {}
    void TearDown() override {}
};

TEST_F(FixedLengthParserTest, BasicFixedLength) {
    FixedLengthParser parser(4);
    
    std::vector<uint8_t> data = {'a', 'b', 'c', 'd', 'e', 'f', 'g', 'h'};
    parser.feed(data);
    
    // 1つ目のメッセージ
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'a', 'b', 'c', 'd'}));
    
    // 2つ目のメッセージ
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'e', 'f', 'g', 'h'}));
    
    // もうメッセージはない
    auto msg3 = parser.try_extract();
    EXPECT_FALSE(msg3.has_value());
}

TEST_F(FixedLengthParserTest, PartialData) {
    FixedLengthParser parser(4);
    
    // 最初の2バイト
    parser.feed({'a', 'b'});
    auto msg1 = parser.try_extract();
    EXPECT_FALSE(msg1.has_value());
    
    // 残り2バイト
    parser.feed({'c', 'd'});
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'a', 'b', 'c', 'd'}));
}

TEST_F(FixedLengthParserTest, AllowPartialAtEof) {
    FixedLengthParser parser(4, true);  // allow_partial_at_eof=true
    
    parser.feed({'a', 'b', 'c', 'd', 'e', 'f'});
    
    // 完全なメッセージ
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'a', 'b', 'c', 'd'}));
    
    // EOF シグナル
    parser.signal_eof();
    
    // 部分メッセージ
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'e', 'f'}));
}

TEST_F(FixedLengthParserTest, NoPartialAtEof) {
    FixedLengthParser parser(4, false);  // allow_partial_at_eof=false
    
    parser.feed({'a', 'b', 'c', 'd', 'e', 'f'});
    
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    
    parser.signal_eof();
    
    // 部分メッセージは取得できない
    auto msg2 = parser.try_extract();
    EXPECT_FALSE(msg2.has_value());
}
