// 【3】 or 【3†L10-L12】 -> [3]   (style some models emit despite the prompt)
const LENTICULAR_CITATION = /【\s*(\d+)[^】]*】/g
// [1, 2] -> [1][2]
const GROUPED_CITATION = /\[(\d+(?:\s*,\s*\d+)+)\]/g
// A single [n] marker that isn't the text of a Markdown link "[n](...)"
export const CITATION = /\[(\d+)\](?!\()/g

export const CITATION_HREF_PREFIX = '#source-'

// A citation cut off at the end of the text (mid-stream or stopped): "【1†", "[2"
const UNFINISHED_CITATION = /(【[^】]*|\[\d*)$/

export function normalizeCitations(text) {
  return text
    .replace(UNFINISHED_CITATION, '')
    .replace(LENTICULAR_CITATION, '[$1]')
    .replace(GROUPED_CITATION, (_, numbers) =>
      numbers
        .split(',')
        .map((n) => `[${n.trim()}]`)
        .join('')
    )
}
