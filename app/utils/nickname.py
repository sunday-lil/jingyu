"""昵称校验工具：注册与修改资料共用同一套 emoji 判定。"""

from __future__ import annotations

# 用户可见的统一提示文案（注册 / 个人资料 / 前端共用口径）
NICKNAME_EMOJI_DETAIL = "昵称不能使用 emoji，请使用文字、数字或常规标点"


def contains_emoji(value: str) -> bool:
    """判断字符串是否包含 emoji 或 emoji 组合符。

    覆盖常见 emoji、区域指示符（国旗）、变体选择符、零宽连接符、键帽组合符、
    标签序列，以及 ©/®/™ 等易被当作 emoji 呈现的符号。
    """
    for ch in value:
        cp = ord(ch)
        if (
            0x1F000 <= cp <= 0x1FAFF       # 表情、交通、符号、国旗区域指示符
            or 0x2600 <= cp <= 0x27BF      # 杂项符号与装饰符（☀✈❤ 等）
            or 0x2B00 <= cp <= 0x2BFF      # ⭐⬛ 等
            or 0x2300 <= cp <= 0x23FF      # ⌚⏰⏳ 等
            or 0xFE00 <= cp <= 0xFE0F      # 变体选择符（emoji presentation）
            or cp == 0x200D                # 零宽连接符（组合 emoji）
            or cp == 0x20E3                # 组合用键帽
            or 0xE0020 <= cp <= 0xE007F    # 标签字符（旗帜子序列）
            or cp in (
                0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139,
                0x3030, 0x303D, 0x3297, 0x3299,
            )
        ):
            return True
    return False
