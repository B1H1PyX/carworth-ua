// Word codes of a description; must match carworth/domain/words.py exactly.

const STEM_LENGTH = 6
const MAX_CODES = 300
const NEGATIONS = new Set(['не', 'ни', 'ні', 'без', 'нет'])
const ENTITIES: Record<string, string> = { amp: '&', lt: '<', gt: '>', quot: '"', nbsp: ' ', '#39': "'" }

const CRC_TABLE = Uint32Array.from({ length: 256 }, (_, n) => {
  let value = n
  for (let bit = 0; bit < 8; bit += 1) value = value & 1 ? (value >>> 1) ^ 0xedb88320 : value >>> 1
  return value
})

function crc32(text: string): number {
  let crc = 0xffffffff
  for (const byte of new TextEncoder().encode(text)) crc = (crc >>> 8) ^ CRC_TABLE[(crc ^ byte) & 0xff]
  return (crc ^ 0xffffffff) >>> 0
}

/** Code -> the word as the visitor wrote it, for the first 300 codes in numeric order. */
export function wordCodes(text: string): Map<number, string> {
  const plain = text
    .replace(/&(amp|lt|gt|quot|nbsp|#39);/g, (_, name: string) => ENTITIES[name])
    .replace(/<[^>]+>/g, ' ')
    .toLowerCase()
    .replace(/['’ʼ`]/g, '')
  const found = new Map<number, string>()
  let negation = ''
  for (const word of plain.match(/[a-zа-яіїєґё]+/g) ?? []) {
    if (NEGATIONS.has(word)) {
      negation = word
      continue
    }
    if (word.length > 2) {
      const code = crc32((negation ? '!' : '') + word.slice(0, STEM_LENGTH)) & 0xffff
      if (!found.has(code)) found.set(code, negation ? `${negation} ${word}` : word)
    }
    negation = ''
  }
  return new Map([...found].sort(([a], [b]) => a - b).slice(0, MAX_CODES))
}
