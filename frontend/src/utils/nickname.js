/**
 * 昵称校验（与后端 app/utils/nickname.py 保持同一口径）。
 * 注册页与个人页修改昵称共用，避免两处规则不一致。
 */
export const NICKNAME_EMOJI_HINT = '昵称不能使用 emoji，请使用文字、数字或常规标点'

// Extended_Pictographic 覆盖常见表情/符号；补充变体选择符、零宽连接符、键帽组合符与国旗区域指示符。
const EMOJI_RE = /[\p{Extended_Pictographic}\uFE0F\u200D\u20E3\u{1F1E6}-\u{1F1FF}]/u

export function containsEmoji(value = '') {
  return EMOJI_RE.test(value)
}

/** 返回空字符串表示通过，否则返回可直接展示的错误提示。 */
export function validateNickname(value = '') {
  const nick = String(value).trim()
  if (!nick) return '请输入昵称'
  if (nick.length < 2) return '昵称至少 2 个字'
  if (nick.length > 20) return '昵称最多 20 个字'
  if (containsEmoji(nick)) return NICKNAME_EMOJI_HINT
  return ''
}
