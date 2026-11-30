import { useState } from 'react'
import { Check, ChevronDown, Lock, NotebookPen, PenLine } from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Textarea } from '@/components/ui/textarea'
import { READING_COMPONENTS } from '@/components/tutorial/readingMarkdown'
import { countWords, localDateIso } from '@/lib/learnerPack'
import { cn } from '@/lib/utils'
import type { HabitLogCheckinItem, HabitLogReflection, HabitMilestone } from '@/types'

const shortDate = (iso: string): string =>
    new Date(`${iso}T00:00:00`).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })

const weekSpan = (log: HabitMilestone): string =>
    log.startWeek === log.endWeek ? `Week ${log.startWeek}` : `Weeks ${log.startWeek}–${log.endWeek}`

interface HabitLogCardProps {
    log: HabitMilestone
    weekNumber: number
    checkins: HabitLogCheckinItem[]
    reflection?: HabitLogReflection
    isBusy: boolean
    onCheckin: (dayNumber: number) => void
    onSubmitReflection: (text: string) => Promise<boolean>
}

export const HabitLogCard: React.FC<HabitLogCardProps> = ({
    log,
    weekNumber,
    checkins,
    reflection,
    isBusy,
    onCheckin,
    onSubmitReflection,
}) => {
    const [draft, setDraft] = useState(reflection?.text ?? '')
    const [isEditing, setIsEditing] = useState(false)

    const today = localDateIso()
    const tickedToday = checkins.some(checkin => checkin.checkinDate === today)
    const nextDay = checkins.length + 1
    const isOpenEnded = log.days === null
    const allDaysDone = !isOpenEnded && checkins.length >= (log.days ?? 0)
    const spec = log.reflection
    const isReflectionWeek = spec !== null && weekNumber >= spec.week
    const words = countWords(draft)
    const showForm = spec !== null && isReflectionWeek && (!reflection || isEditing)

    const handleSubmit = async (): Promise<void> => {
        if (await onSubmitReflection(draft)) setIsEditing(false)
    }

    const dayStatus = isOpenEnded
        ? `${checkins.length} ${checkins.length === 1 ? 'day' : 'days'} so far`
        : `${Math.min(checkins.length, log.days ?? 0)} of ${log.days} days`

    return (
        <section
            aria-label={log.title}
            className="rounded-xl border border-teal/25 bg-teal/[0.04] transition-colors duration-200 ease-in-out hover:border-teal/40"
        >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-4">
                <div className="flex items-start gap-3 min-w-0">
                    <span className="size-9 shrink-0 rounded-lg bg-teal/10 text-teal border border-teal/20 flex items-center justify-center">
                        <NotebookPen className="size-4" aria-hidden="true" />
                    </span>
                    <div className="min-w-0">
                        <p className="text-sm font-semibold text-foreground">{log.title}</p>
                        <p className="text-xs text-muted-foreground">
                            {weekSpan(log)}
                            <span aria-hidden="true"> · </span>
                            {isOpenEnded ? 'Tick each day you work on it' : `${log.days} days in your private notebook`}
                        </p>
                    </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                    <Badge variant="outline" className="font-mono text-[11px] bg-background/60 border-border">
                        {dayStatus}
                    </Badge>
                    {reflection && (
                        <Badge variant="outline" className="text-[11px] bg-success/10 text-success border-success/25">
                            <Check className="size-3" aria-hidden="true" /> Reflection submitted
                        </Badge>
                    )}
                </div>
            </div>

            <div className="border-t border-teal/15 px-4 py-3.5 space-y-3">
                {isOpenEnded ? (
                    <div className="flex flex-col sm:flex-row sm:items-center gap-3">
                        <Button
                            type="button"
                            variant="outline"
                            size="sm"
                            onClick={() => onCheckin(nextDay)}
                            disabled={tickedToday || isBusy}
                            className="min-h-11 sm:min-h-9 text-xs font-semibold cursor-pointer transition duration-200 ease-in-out"
                        >
                            <Check className="size-3.5" aria-hidden="true" />
                            {tickedToday ? 'Today is ticked' : 'I worked on it today'}
                        </Button>
                        {checkins.length > 0 && (
                            <ul className="flex flex-wrap gap-1.5" aria-label="Days you worked on it">
                                {checkins.map(checkin => (
                                    <li key={checkin.id} className="px-2 py-1 rounded-md bg-success/10 text-success font-mono text-[11px]">
                                        {shortDate(checkin.checkinDate)}
                                    </li>
                                ))}
                            </ul>
                        )}
                    </div>
                ) : (
                    <div className="space-y-2">
                        <ol className="flex flex-wrap gap-1.5" aria-label={`${log.title} days`}>
                            {Array.from({ length: log.days ?? 0 }, (_, index) => index + 1).map(day => {
                                const checkin = checkins.find(item => item.dayNumber === day)
                                const isNext = !checkin && day === nextDay
                                const canTick = isNext && !tickedToday && !isBusy
                                return (
                                    <li key={day}>
                                        <button
                                            type="button"
                                            onClick={() => onCheckin(day)}
                                            disabled={!canTick}
                                            aria-label={checkin ? `Day ${day}, ticked on ${shortDate(checkin.checkinDate)}` : `Tick day ${day}`}
                                            className={cn(
                                                'flex flex-col items-center justify-center min-h-11 min-w-11 px-2 rounded-md font-mono text-[11px] font-medium transition-all duration-200 ease-in-out',
                                                checkin && 'bg-success/15 text-success cursor-default',
                                                canTick && 'bg-background border border-teal/40 text-teal hover:bg-teal/10 cursor-pointer',
                                                !checkin && !canTick && 'bg-muted/60 text-muted-foreground cursor-default'
                                            )}
                                        >
                                            <span className="inline-flex items-center gap-0.5">
                                                {checkin && <Check className="size-3" aria-hidden="true" />}D{day}
                                            </span>
                                            {checkin && <span className="text-[10px] font-normal opacity-80">{shortDate(checkin.checkinDate)}</span>}
                                        </button>
                                    </li>
                                )
                            })}
                        </ol>
                        {!allDaysDone && tickedToday && (
                            <p className="text-[11px] text-muted-foreground">Today is ticked. Tick day {nextDay} on the next day you write.</p>
                        )}
                    </div>
                )}

                <details className="group">
                    <summary className="flex items-center gap-1.5 text-xs font-semibold text-teal cursor-pointer list-none min-h-11 sm:min-h-0 [&::-webkit-details-marker]:hidden">
                        How to keep it
                        <ChevronDown className="size-3.5 transition-transform duration-200 ease-in-out group-open:rotate-180" aria-hidden="true" />
                    </summary>
                    <div className="mt-2 text-sm [&_p]:text-sm [&_li]:text-sm [&_p]:mb-3">
                        <ReactMarkdown remarkPlugins={[remarkGfm]} components={READING_COMPONENTS}>
                            {log.instructions}
                        </ReactMarkdown>
                    </div>
                </details>
            </div>

            {spec && (
                <div className="border-t border-teal/15 px-4 py-4 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
                        <p className="flex items-center gap-2 whitespace-nowrap text-sm font-semibold text-foreground">
                            <PenLine className="size-4 text-teal" aria-hidden="true" />
                            {log.logType === 'portfolio' ? 'Portfolio reflection' : 'Log reflection'}
                        </p>
                        <span className="font-mono text-[11px] text-muted-foreground">
                            {spec.minWords}–{spec.maxWords} words · Week {spec.week}
                        </span>
                    </div>

                    {!isReflectionWeek ? (
                        <p className="text-xs text-muted-foreground">
                            You write this in Week {spec.week}, after reading back through your {log.title.toLowerCase()}.
                        </p>
                    ) : (
                        <>
                            <ul className="list-disc pl-5 space-y-1 text-xs leading-5 text-foreground/85 marker:text-teal">
                                {spec.prompts.map(prompt => <li key={prompt}>{prompt}</li>)}
                            </ul>

                            {showForm ? (
                                <div className="space-y-2">
                                    <Textarea
                                        value={draft}
                                        onChange={event => setDraft(event.target.value)}
                                        rows={log.logType === 'portfolio' ? 12 : 7}
                                        aria-label={`${log.title} reflection`}
                                        placeholder="Write your reflection here."
                                        className="text-sm leading-6 bg-background"
                                    />
                                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                                        <span
                                            className={cn(
                                                'font-mono text-[11px]',
                                                words < spec.minWords ? 'text-muted-foreground' : words > spec.maxWords ? 'text-warning' : 'text-success'
                                            )}
                                        >
                                            {words} words
                                            {words < spec.minWords && ` · ${spec.minWords - words} more to go`}
                                            {words > spec.maxWords && ` · aim for ${spec.maxWords} or fewer`}
                                        </span>
                                        <div className="flex gap-2">
                                            {reflection && (
                                                <Button
                                                    type="button"
                                                    variant="ghost"
                                                    size="sm"
                                                    onClick={() => {
                                                        setDraft(reflection.text)
                                                        setIsEditing(false)
                                                    }}
                                                    className="min-h-11 sm:min-h-9 text-xs cursor-pointer transition duration-200 ease-in-out"
                                                >
                                                    Cancel
                                                </Button>
                                            )}
                                            <Button
                                                type="button"
                                                size="sm"
                                                onClick={handleSubmit}
                                                disabled={words < spec.minWords || isBusy}
                                                className="min-h-11 sm:min-h-9 text-xs font-semibold cursor-pointer transition duration-200 ease-in-out"
                                            >
                                                {reflection ? 'Save changes' : 'Submit reflection'}
                                            </Button>
                                        </div>
                                    </div>
                                </div>
                            ) : reflection && (
                                <div className="space-y-2">
                                    <p className="whitespace-pre-line rounded-lg border border-border/70 bg-background/60 p-3 text-sm leading-6 text-foreground/85">
                                        {reflection.text}
                                    </p>
                                    <div className="flex items-center justify-between gap-2">
                                        <span className="text-[11px] text-muted-foreground">
                                            {reflection.submittedAt && `Submitted ${new Date(reflection.submittedAt).toLocaleDateString(undefined, { day: 'numeric', month: 'short' })}`}
                                        </span>
                                        <Button
                                            type="button"
                                            variant="outline"
                                            size="sm"
                                            onClick={() => setIsEditing(true)}
                                            className="min-h-11 sm:min-h-9 text-xs cursor-pointer transition duration-200 ease-in-out"
                                        >
                                            Edit
                                        </Button>
                                    </div>
                                </div>
                            )}
                        </>
                    )}

                    {spec.note && (
                        <p className="flex items-start gap-1.5 text-[11px] leading-5 text-muted-foreground">
                            <Lock className="size-3 mt-1 shrink-0" aria-hidden="true" />
                            {spec.note}
                        </p>
                    )}
                </div>
            )}
        </section>
    )
}
