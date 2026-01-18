#include <gtest/gtest.h>
#include "parser_header_format.hpp"

using namespace msgstream;

class HeaderFormatParserTest : public ::testing::Test {
protected:
    void SetUp() override {}
    void TearDown() override {}
};

TEST_F(HeaderFormatParserTest, BasicHeaderFormat) {
    // フォーマット: "BBH" (1バイト + 1バイト + 2バイト)
    // length_field_index=2 (3つ目のフィールドが長さ)
    std::vector<std::string> field_names = {"type", "flags", "length"};
    
    HeaderFormatParser parser(
        "BBH", 2, field_names, ByteOrder::BIG_ENDIAN
    );
    
    // ヘッダ: type=1, flags=2, length=5
    // ペイロード: "hello"
    std::vector<uint8_t> data = {
        1, 2, 0x00, 0x05,  // ヘッダ (4バイト)
        'h', 'e', 'l', 'l', 'o'  // ペイロード (5バイト)
    };
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    
    // ペイロードチェック
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'h', 'e', 'l', 'l', 'o'}));
    
    // ヘッダチェック
    ASSERT_TRUE(msg->header.has_value());
    EXPECT_EQ(msg->header->get_field("type"), 1);
    EXPECT_EQ(msg->header->get_field("flags"), 2);
    EXPECT_EQ(msg->header->get_field("length"), 5);
    
    // メタ情報
    EXPECT_EQ(msg->meta.header_size, 4);
    EXPECT_EQ(msg->meta.payload_size, 5);
}

TEST_F(HeaderFormatParserTest, LittleEndian) {
    HeaderFormatParser parser(
        "HH", 1, {"id", "length"}, ByteOrder::LITTLE_ENDIAN
    );
    
    // id=0x1234, length=3 (リトルエンディアン)
    std::vector<uint8_t> data = {
        0x34, 0x12,  // id=0x1234
        0x03, 0x00,  // length=3
        'a', 'b', 'c'
    };
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
    ASSERT_TRUE(msg->header.has_value());
    EXPECT_EQ(msg->header->get_field("id"), 0x1234);
    EXPECT_EQ(msg->header->get_field("length"), 3);
}

TEST_F(HeaderFormatParserTest, LengthIncludesHeader) {
    HeaderFormatParser parser(
        "BH", 1, {"type", "length"}, 
        ByteOrder::BIG_ENDIAN, true  // length_includes_header=true
    );
    
    // type=5, length=6 (ヘッダ3バイト + ペイロード3バイト)
    std::vector<uint8_t> data = {
        5, 0x00, 0x06,  // ヘッダ
        'x', 'y', 'z'   // ペイロード
    };
    parser.feed(data);
    
    auto msg = parser.try_extract();
    ASSERT_TRUE(msg.has_value());
    EXPECT_EQ(msg->payload, std::vector<uint8_t>({'x', 'y', 'z'}));
}

TEST_F(HeaderFormatParserTest, PartialData) {
    HeaderFormatParser parser("BH", 1, {"type", "length"});
    
    // ヘッダの一部のみ
    parser.feed({1, 0x00});
    auto msg1 = parser.try_extract();
    EXPECT_FALSE(msg1.has_value());
    
    // ヘッダの残りとペイロード
    parser.feed({0x03, 'a', 'b', 'c'});
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'a', 'b', 'c'}));
}

TEST_F(HeaderFormatParserTest, MultipleMessages) {
    HeaderFormatParser parser("BH", 1, {"type", "length"});
    
    std::vector<uint8_t> data = {
        1, 0x00, 0x02, 'a', 'b',  // 1つ目
        2, 0x00, 0x03, 'x', 'y', 'z'  // 2つ目
    };
    parser.feed(data);
    
    auto msg1 = parser.try_extract();
    ASSERT_TRUE(msg1.has_value());
    EXPECT_EQ(msg1->payload, std::vector<uint8_t>({'a', 'b'}));
    EXPECT_EQ(msg1->header->get_field("type"), 1);
    
    auto msg2 = parser.try_extract();
    ASSERT_TRUE(msg2.has_value());
    EXPECT_EQ(msg2->payload, std::vector<uint8_t>({'x', 'y', 'z'}));
    EXPECT_EQ(msg2->header->get_field("type"), 2);
}
