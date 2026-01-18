#include <gtest/gtest.h>
#include "parser_length_prefixed.hpp"

using namespace msgstream;

class LengthPrefixedParserTest : public ::testing::Test {
protected:
    void SetUp() override {}
    void TearDown() override {}
};

TEST_F(LengthPrefixedParserTest, BasicOneByte) {
    LengthPrefixedParser parser(1, ByteOrder::BIG_ENDIAN);
    
    // 長さ=5, ペイロード="hello"
    std::vector<uint8_t> data = {5, 'h', 'e', 'l', 'l', 'o'};
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'h', 'e', 'l', 'l', 'o'}));
    EXPECT_EQ(msg->meta.header_size, 1);
}

TEST_F(LengthPrefixedParserTest, TwoBytesBigEndian) {
    LengthPrefixedParser parser(2, ByteOrder::BIG_ENDIAN);
    
    // 長さ=0x0100 (256), ペイロードは簡略化して3バイト
    std::vector<uint8_t> data = {0x00, 0x03, 'a', 'b', 'c'};
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
    EXPECT_EQ(msg->meta.header_size, 2);
}

TEST_F(LengthPrefixedParserTest, TwoBytesLittleEndian) {
    LengthPrefixedParser parser(2, ByteOrder::LITTLE_ENDIAN);
    
    // 長さ=0x0300 (リトルエンディアンで3)
    std::vector<uint8_t> data = {0x03, 0x00, 'x', 'y', 'z'};
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'x', 'y', 'z'}));
}

TEST_F(LengthPrefixedParserTest, PartialData) {
    LengthPrefixedParser parser(1);
    
    // 長さフィールドのみ
    parser.feed({5});
    auto msg1 = parser.try_extract();
    EXPECT_FALSE(msg1.has_value());
    
    // ペイロードを追加
    parser.feed({'h', 'e', 'l', 'l', 'o'});
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'h', 'e', 'l', 'l', 'o'}));
}

TEST_F(LengthPrefixedParserTest, LengthIncludesHeader) {
    LengthPrefixedParser parser(2, ByteOrder::BIG_ENDIAN, true);
    
    // 長さ=5 (ヘッダ2バイト + ペイロード3バイト)
    std::vector<uint8_t> data = {0x00, 0x05, 'a', 'b', 'c'};
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
}

TEST_F(LengthPrefixedParserTest, MultipleMessages) {
    LengthPrefixedParser parser(1);
    
    std::vector<uint8_t> data = {
        3, 'a', 'b', 'c',
        2, 'x', 'y'
    };
    parser.feed(data);
    
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
    
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'x', 'y'}));
}
