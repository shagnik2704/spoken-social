export interface GuideFact {
    value: string
    label: string
}

const match = (text: string, pattern: RegExp): string | undefined => pattern.exec(text)?.[1]

export const getIntroFacts = (intro: string | null | undefined): GuideFact[] => {
    if (!intro) return []
    const facts: GuideFact[] = []
    const credits = match(intro, /(\d+)-credit/)
    const weeks = match(intro, /(\d+)-week/)
    const hours = match(intro, /about (\d+(?: to \d+)?) hours of learning a week/)
    if (credits) facts.push({ value: credits, label: Number(credits) === 1 ? 'credit' : 'credits' })
    if (weeks) facts.push({ value: weeks, label: 'weeks' })
    if (hours) facts.push({ value: `~${hours.replace(' to ', '–')}`, label: 'hours a week' })
    return facts
}
