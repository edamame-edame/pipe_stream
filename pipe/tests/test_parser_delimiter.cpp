#include <gtest/gtest.h>
#include "parser_delimiter.hpp"

using namespace msgstream;

class DelimiterParserTest : public ::testing::Test {
protected:
    void SetUp() override {}
    void TearDown() override {}
};

TEST_F(DelimiterParserTest, BasicDelimiter) {
    DelimiterParser parser({'\n'});
    
    // データを供給
    std::vector<uint8_t> data = {'h', 'e', 'l', 'l', 'o', '\n'};
    parser.feed(data);
    
    // メッセージを抽出
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    
    std::vector<uint8_t> expected = {'h', 'e', 'l', 'l', 'o'};
    EXPECT_EQ(msg->payload, expected);
    EXPECT_EQ(msg->meta.sequence_id, 0);
}

TEST_F(DelimiterParserTest, MultipleMessages) {
    DelimiterParser parser({'\n'});
    
    std::vector<uint8_t> data = {
        'a', 'b', 'c', '\n',
        'd', 'e', 'f', '\n'
    };
    parser.feed(data);
    
    // 1つ目のメッセージ
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
    EXPECT_EQ(msg1->meta.sequence_id, 0);
    
    // 2つ目のメッセージ
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'d', 'e', 'f'}));
    EXPECT_EQ(msg2->meta.sequence_id, 1);
    
    // もうメッセージはない
    auto msg3 = parser.try_extract();
    EXPECT_FALSE(msg3.has_value());
}

TEST_F(DelimiterParserTest, IncludeDelimiter) {
    DelimiterParser parser({'\n'}, true);  // include_delimiter=true
    
    std::vector<uint8_t> data = {'a', 'b', 'c', '\n'};
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    
    std::vector<uint8_t> expected = {'a', 'b', 'c', '\n'};
    EXPECT_EQ(msg->payload, expected);
}

TEST_F(DelimiterParserTest, PartialData) {
    DelimiterParser parser({'\n'});
    
    // 最初の部分
    parser.feed({'h', 'e', 'l'});
    auto msg1 = parser.try_extract();
    EXPECT_FALSE(msg1.has_value());
    
    // 続きを供給
    parser.feed({'l', 'o', '\n'});
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'h', 'e', 'l', 'l', 'o'}));
}

TEST_F(DelimiterParserTest, MultiByteDelimiter) {
    DelimiterParser parser({'\r', '\n'});
    
    std::vector<uint8_t> data = {'a', 'b', 'c', '\r', '\n', 'd', 'e', '\r', '\n'};
    parser.feed(data);
    
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
    
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'d', 'e'}));
}

TEST_F(DelimiterParserTest, OversizeDrop) {
    DelimiterParser parser({'\n'}, false, false, 5, OversizeAction::DROP);
    
    // オーバーサイズのメッセージ
    std::vector<uint8_t> data = {'1', '2', '3', '4', '5', '6', '\n', 'o', 'k', '\n'};
    parser.feed(data);
    
    // オーバーサイズは DROP される
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'o', 'k'}));
}

TEST_F(DelimiterParserTest, OversizeTruncate) {
    DelimiterParser parser({'\n'}, false, false, 5, OversizeAction::TRUNCATE);
    
    std::vector<uint8_t> data = {'1', '2', '3', '4', '5', '6', '7', '\n'};
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'1', '2', '3', '4', '5'}));
}
