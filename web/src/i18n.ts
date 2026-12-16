// Ukrainian and English from day one. The choice is saved in localStorage, mirrored to
// <html lang>, and can be forced with ?lang=en.
import { createContext, useContext } from 'react'
import type { Verdict } from './model'

export type Lang = 'uk' | 'en'

const uk = {
  title: 'CarWorth UA - скільки коштує авто',
  tagline: 'Скільки насправді просять за таке авто',
  langSwitch: 'English',
  tabs: { estimate: 'Оцінити авто', deals: 'Нижче ринку', about: 'Наскільки це точно' },
  loading: 'Завантажуємо модель…',
  loadError: 'Не вдалося завантажити дані:',
  yourCar: 'Ваше авто',
  make: 'Марка', model: 'Модель', year: 'Рік', km: 'Пробіг, км', fuel: 'Паливо', engine: "Об'єм двигуна, л",
  gearbox: 'Коробка', body: 'Кузов', region: 'Область', damaged: 'Було в ДТП', notRunning: 'Не на ходу', power: 'Потужність, к.с.', horsepower: 'к.с.',
  description: 'Текст оголошення', descriptionHint: "Необов'язково. Вставте опис від продавця: модель прочитає, що він каже про стан",
  textFromAd: 'Враховано опис з оголошення.', dropText: 'Не враховувати',
  wordsTitle: 'Слова, які змінили ціну', wordsNote: 'Зазвичай авто з такими словами в описі дорожчі або дешевші на стільки', wordsNone: 'Помітних для ціни слів в описі немає.',
  asking: 'Скільки просить продавець, $',
  askingHint: "необов'язково",
  unknown: 'не знаю', all: 'Усі',
  fairPrice: 'Ринкова ціна',
  range: (low: string, high: string) => `Зазвичай просять від ${low} до ${high}`,
  rangeNote: 'У цей діапазон потрапляють 8 із 10 схожих оголошень',
  basis: (ads: string, model: string) => `${model}: модель бачила ${ads} таких оголошень`,
  fewAds: 'Оголошень мало, тож оцінка приблизна.',
  outOfRange: (from: number, to: number) => `Майже всі такі авто в продажу ${from}-${to} років, тож для цього року оцінка ненадійна.`,
  verdicts: {
    suspicious: 'Підозріло дешево',
    below: 'Дешевше за ринок',
    fair: 'Ціна в межах ринку',
    above: 'Дорожче за ринок',
  } as Record<Verdict, string>,
  verdictText: (asking: string, diff: string, kind: Verdict) =>
    kind === 'suspicious' ? `${asking} - це на ${diff} нижче за ринкову ціну. Часто за такою ціною ховається бите чи нерозмитнене авто або шахрайство.`
      : `${asking} - це на ${diff} ${kind === 'above' ? 'вище' : 'нижче'} за ринкову ціну.`,
  verdictSame: (asking: string) => `${asking} - майже точно ринкова ціна.`,
  factorsTitle: 'Що впливає на ціну',
  factorsNote: 'Порівняно з типовим авто цієї моделі того самого року',
  factorsNone: 'Це типове авто: нічого помітно не змінює ціну.',
  vs: (typical: string) => `типово: ${typical}`,
  factors: { km: 'Пробіг', fuel: 'Паливо', engine: 'Двигун', gearbox: 'Коробка', body: 'Кузов', region: 'Область', damaged: 'Було в ДТП', notRunning: 'Не на ходу', power: 'Потужність', text: 'Опис оголошення' },
  byYear: 'Ціна за роком випуску', byYearNote: 'Таке саме авто з типовим для року пробігом',
  byKm: 'Ціна за пробігом', byKmNote: 'Таке саме авто з іншим пробігом',
  chartHint: 'Смуга - звичайний діапазон цін, лінія - ринкова ціна',
  thousandKm: (km: string) => `${km} тис. км`, litres: 'л', oblast: 'обл.',
  seeAds: 'Схожі оголошення на CarScope UA',
  dealsTitle: 'Оголошення, дешевші за ринок',
  dealsNote: 'Ціна нижча за звичайний діапазон для такого авто. Це привід придивитися, а не порада купувати: низька ціна часто означає приховану проблему.',
  maxPrice: 'Ціна до, $', found: (n: string) => `Знайдено: ${n}`,
  market: 'ринок', cheaper: (share: string) => `на ${share} дешевше`,
  noDeals: 'Під ці фільтри нічого не знайшлося.',
  more: 'Показати ще', noPhoto: 'без фото', check: 'Розрахунок ціни',
  aboutTitle: 'Наскільки можна вірити оцінці',
  aboutLead: (test: string) => `Перевірено на ${test} авто, яких модель не бачила під час навчання.`,
  medianError: 'Типова похибка', within20: 'Оцінок із похибкою до 20%', coverage: 'Цін у межах діапазону',
  vsBaseline: (value: string) => `проста медіана за моделлю й роком: ${value}`,
  coverageTarget: 'ціль: 80%',
  byPrice: 'Похибка за ціною авто', cars: 'Авто', priceBand: 'Ціна', meanUsd: 'Середня похибка, $',
  textTitle: 'Що дає опис оголошення', withoutText: 'Без опису', withText: 'З описом',
  textLead: (cars: string) => `Ті самі ${cars} авто оцінили дві моделі: одна бачить лише поля форми, друга ще й текст оголошення.`,
  allCars: 'Усі авто', cheapCars: 'Авто до $5 000',
  limitsTitle: 'Чого модель не знає',
  limits: [
    'Вона навчена на цінах з оголошень, а не на цінах продажу. Після торгу авто зазвичай коштує менше.',
    'Про стан вона знає лише зі слів продавця. Якщо дефект не згадано в описі, модель його не помітить.',
    'Дешеві авто оцінює гірше: до $5 000 стан важить більше, ніж марка й рік.',
  ],
  howTitle: 'Як це працює',
  how: (cars: string) =>
    `Три моделі LightGBM навчено на ${cars} оголошеннях AUTO.RIA та OLX, які щодня збирає CarScope UA. Одна прогнозує ринкову ціну, дві інші - межі діапазону. Розрахунок іде у вашому браузері: дані про авто нікуди не надсилаються.`,
  trained: 'Модель навчено', source: 'Код і документація',
  footer: "Навчальний проєкт, не пов'язаний з AUTO.RIA чи OLX. Оцінка орієнтовна і не є офіційною оцінкою майна.",
}

export type Strings = typeof uk

const en: Strings = {
  title: 'CarWorth UA - what a car is worth',
  tagline: 'What cars like this are really listed for',
  langSwitch: 'Українська',
  tabs: { estimate: 'Price a car', deals: 'Below market', about: 'How accurate it is' },
  loading: 'Loading the model…',
  loadError: 'Could not load the data:',
  yourCar: 'Your car',
  make: 'Make', model: 'Model', year: 'Year', km: 'Mileage, km', fuel: 'Fuel', engine: 'Engine size, L',
  gearbox: 'Gearbox', body: 'Body', region: 'Oblast', damaged: 'Has been in an accident', notRunning: 'Does not run', power: 'Power, hp', horsepower: 'hp',
  description: 'Ad text', descriptionHint: "Optional. Paste the seller's description: the model reads what it says about condition",
  textFromAd: 'The description from the ad is included.', dropText: 'Ignore it',
  wordsTitle: 'Words that moved the price', wordsNote: 'Cars described with these words are usually this much dearer or cheaper', wordsNone: 'Nothing in the description affects the price noticeably.',
  asking: "Seller's asking price, $",
  askingHint: 'optional',
  unknown: "don't know", all: 'All',
  fairPrice: 'Market price',
  range: (low, high) => `Usually listed from ${low} to ${high}`,
  rangeNote: '8 out of 10 similar ads fall in this range',
  basis: (ads, model) => `${model}: the model has seen ${ads} such ads`,
  fewAds: 'There are few ads, so this is a rough estimate.',
  outOfRange: (from, to) => `Almost all of these cars on sale are from ${from}-${to}, so the estimate for this year is unreliable.`,
  verdicts: {
    suspicious: 'Suspiciously cheap',
    below: 'Below market',
    fair: 'Within the market range',
    above: 'Above market',
  },
  verdictText: (asking, diff, kind) =>
    kind === 'suspicious' ? `${asking} is ${diff} below the market price. A price like this often hides a wreck, an uncleared import or a scam.`
      : `${asking} is ${diff} ${kind === 'above' ? 'above' : 'below'} the market price.`,
  verdictSame: (asking) => `${asking} is almost exactly the market price.`,
  factorsTitle: 'What moves the price',
  factorsNote: 'Compared with a typical car of this model and year',
  factorsNone: 'This is a typical car: nothing changes the price noticeably.',
  vs: (typical) => `typical: ${typical}`,
  factors: { km: 'Mileage', fuel: 'Fuel', engine: 'Engine', gearbox: 'Gearbox', body: 'Body', region: 'Oblast', damaged: 'Accident', notRunning: 'Does not run', power: 'Power', text: 'Ad description' },
  byYear: 'Price by model year', byYearNote: 'The same car with the mileage typical for each year',
  byKm: 'Price by mileage', byKmNote: 'The same car with a different mileage',
  chartHint: 'The band is the usual price range, the line is the market price',
  thousandKm: (km) => `${km}k km`, litres: 'L', oblast: 'oblast',
  seeAds: 'Similar ads on CarScope UA',
  dealsTitle: 'Ads priced below market',
  dealsNote: 'The price is under the usual range for such a car. Treat it as a reason to look closer, not as advice to buy: a low price often means a hidden problem.',
  maxPrice: 'Price up to, $', found: (n) => `Found: ${n}`,
  market: 'market', cheaper: (share) => `${share} cheaper`,
  noDeals: 'Nothing matches these filters.',
  more: 'Show more', noPhoto: 'no photo', check: 'See the estimate',
  aboutTitle: 'How far to trust the estimate',
  aboutLead: (test) => `Measured on ${test} cars the model did not see in training.`,
  medianError: 'Typical error', within20: 'Estimates within 20%', coverage: 'Prices inside the range',
  vsBaseline: (value) => `plain median by model and year: ${value}`,
  coverageTarget: 'target: 80%',
  byPrice: 'Error by car price', cars: 'Cars', priceBand: 'Price', meanUsd: 'Mean error, $',
  textTitle: 'What the ad text adds', withoutText: 'Without text', withText: 'With text',
  textLead: (cars) => `Two models priced the same ${cars} cars: one sees only the form fields, the other also reads the ad.`,
  allCars: 'All cars', cheapCars: 'Cars under $5,000',
  limitsTitle: 'What the model does not know',
  limits: [
    'It learned from asking prices, not sale prices. After haggling a car usually goes for less.',
    'It knows the condition only from what the seller writes. A defect the description leaves out stays invisible.',
    'It is weaker on cheap cars: under $5,000 condition matters more than make and year.',
  ],
  howTitle: 'How it works',
  how: (cars) =>
    `Three LightGBM models are trained on ${cars} AUTO.RIA and OLX ads that CarScope UA collects daily. One predicts the market price, the other two the ends of the range. The calculation runs in your browser: the car details are not sent anywhere.`,
  trained: 'Model trained', source: 'Code and docs',
  footer: 'A study project, not affiliated with AUTO.RIA or OLX. The estimate is indicative and is not an official appraisal.',
}

type LabelKind = 'fuel' | 'gearbox' | 'body'

export const LABELS: Record<Lang, Record<LabelKind, Record<string, string>>> = {
  uk: {
    fuel: { petrol: 'Бензин', diesel: 'Дизель', gas_petrol: 'Газ / бензин', hybrid: 'Гібрид', electric: 'Електро', other: 'Інше' },
    gearbox: { manual: 'Механіка', automatic: 'Автомат' },
    body: {
      sedan: 'Седан', hatchback: 'Хетчбек', wagon: 'Універсал', suv: 'Позашляховик / кросовер', minivan: 'Мінівен',
      coupe: 'Купе', convertible: 'Кабріолет', pickup: 'Пікап', van: 'Фургон', other: 'Інше',
    },
  },
  en: {
    fuel: { petrol: 'Petrol', diesel: 'Diesel', gas_petrol: 'LPG / petrol', hybrid: 'Hybrid', electric: 'Electric', other: 'Other' },
    gearbox: { manual: 'Manual', automatic: 'Automatic' },
    body: {
      sedan: 'Sedan', hatchback: 'Hatchback', wagon: 'Estate', suv: 'SUV / crossover', minivan: 'Minivan',
      coupe: 'Coupe', convertible: 'Convertible', pickup: 'Pickup', van: 'Van', other: 'Other',
    },
  },
}

// Oblast names are stored in Ukrainian; English readers get the usual romanised names.
const REGIONS_EN: Record<string, string> = {
  'Вінницька': 'Vinnytsia', 'Волинська': 'Volyn', 'Дніпропетровська': 'Dnipropetrovsk', 'Донецька': 'Donetsk',
  'Житомирська': 'Zhytomyr', 'Закарпатська': 'Zakarpattia', 'Запорізька': 'Zaporizhzhia',
  'Івано-Франківська': 'Ivano-Frankivsk', 'Київська': 'Kyiv', 'Кіровоградська': 'Kirovohrad', 'Луганська': 'Luhansk',
  'Львівська': 'Lviv', 'Миколаївська': 'Mykolaiv', 'Одеська': 'Odesa', 'Полтавська': 'Poltava', 'Рівненська': 'Rivne',
  'Сумська': 'Sumy', 'Тернопільська': 'Ternopil', 'Харківська': 'Kharkiv', 'Херсонська': 'Kherson',
  'Хмельницька': 'Khmelnytskyi', 'Черкаська': 'Cherkasy', 'Чернівецька': 'Chernivtsi', 'Чернігівська': 'Chernihiv',
}

// Official Ukrainian romanisation (Cabinet of Ministers resolution 55, 2010), so English
// readers see "Kamianka-Buzka" rather than Cyrillic. Word-initial є/ї/й/ю/я differ.
const TRANSLIT: Record<string, [string, string?]> = {
  а: ['a'], б: ['b'], в: ['v'], г: ['h'], ґ: ['g'], д: ['d'], е: ['e'], є: ['ie', 'ye'], ж: ['zh'], з: ['z'],
  и: ['y'], і: ['i'], ї: ['i', 'yi'], й: ['i', 'y'], к: ['k'], л: ['l'], м: ['m'], н: ['n'], о: ['o'], п: ['p'],
  р: ['r'], с: ['s'], т: ['t'], у: ['u'], ф: ['f'], х: ['kh'], ц: ['ts'], ч: ['ch'], ш: ['sh'], щ: ['shch'],
  ю: ['iu', 'yu'], я: ['ia', 'ya'], ь: [''], ы: ['y'], э: ['e'], ё: ['io', 'yo'], ъ: [''], "'": [''], '’': [''],
}

export function transliterate(text: string): string {
  let out = ''
  let prev = ''
  for (const char of text) {
    const lower = char.toLowerCase()
    const rule = TRANSLIT[lower]
    if (!rule) { out += char; prev = char; continue }
    const initial = !/[\p{L}'’]/u.test(prev)
    let latin = initial && rule[1] !== undefined ? rule[1] : rule[0]
    if (lower === 'г' && prev.toLowerCase() === 'з') latin = 'gh'
    if (char !== lower && latin) latin = latin[0].toUpperCase() + latin.slice(1)
    out += latin
    prev = char
  }
  return out
}

export const LANG_KEY = 'carworth-lang'

export function detectLang(search: string, stored: string | null, browser: string): Lang {
  const forced = new URLSearchParams(search).get('lang')
  if (forced === 'en' || forced === 'uk') return forced
  if (stored === 'en' || stored === 'uk') return stored
  return /^(uk|ru)/i.test(browser) ? 'uk' : 'en'
}

export function makeI18n(lang: Lang, setLang: (lang: Lang) => void = () => {}) {
  const locale = lang === 'en' ? 'en-GB' : 'uk-UA'
  const num = (value: number) => Math.round(value).toLocaleString(locale)
  return {
    lang, locale, setLang, num,
    t: lang === 'en' ? en : uk,
    usd: (value: number) => `$${num(value)}`,
    percent: (share: number, digits = 0) => `${(share * 100).toLocaleString(locale, { maximumFractionDigits: digits })}%`,
    label: (kind: LabelKind, key: string) => LABELS[lang][kind][key] ?? key,
    region: (name: string) => (lang === 'en' ? REGIONS_EN[name] ?? transliterate(name) : name),
    place: (name: string) => (lang === 'en' ? transliterate(name) : name),
  }
}

export type I18n = ReturnType<typeof makeI18n>
export const I18nContext = createContext<I18n>(makeI18n('uk'))
export const useI18n = (): I18n => useContext(I18nContext)
