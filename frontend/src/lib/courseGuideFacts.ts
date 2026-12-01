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

export const getExamFacts = (text: string | null | undefined): GuideFact[] => {
    if (!text) return []
    const facts: GuideFact[] = []
    const questions = match(text, /(\d+) multiple-choice questions/)
    const minutes = match(text, /(\d+) minutes/)
    const hours = match(text, /takes (\d+) hours?/)
    const weight = match(text, /(\d+)% of (?:your|the course) marks/)
    const pass = match(text, /at least (\d+)% in (?:it|the final exam)/)
    if (questions) facts.push({ value: questions, label: 'multiple-choice questions' })
    if (minutes) facts.push({ value: minutes, label: 'minutes' })
    else if (hours) facts.push({ value: hours, label: Number(hours) === 1 ? 'hour' : 'hours' })
    if (/supervised/i.test(text)) facts.push({ value: 'Supervised', label: 'exam' })
    if (weight) facts.push({ value: `${weight}%`, label: 'of your marks' })
    if (pass) facts.push({ value: `${pass}%`, label: 'needed to pass' })
    return facts
}

export const EXAM_EMPHASIS: RegExp[] = [
    /not whether you remember the videos/,
    /\d+% of the questions ask you to [^,.]+/,
    /\d+% ask you to [^,.]+/,
    /You cannot pass by memorising the tutorials/,
    /practise [^.]*every week/,
]
