import { useId, useState } from 'react'
import {
    BookMarked,
    BriefcaseBusiness,
    CheckCircle2,
    CalendarRange,
    ChevronDown,
    Clock,
    FlaskConical,
    GraduationCap,
    HeartHandshake,
    Info,
    Keyboard,
    Layers,
    ListChecks,
    NotebookPen,
    Percent,
    ShieldCheck,
    Target,
    Users,
    Video,
    Wrench,
} from 'lucide-react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Card } from '@/components/ui/card'
import { READING_COMPONENTS } from '@/components/tutorial/readingMarkdown'
import { EXAM_EMPHASIS, getExamFacts, getIntroFacts, type GuideFact } from '@/lib/courseGuideFacts'
import { cn } from '@/lib/utils'
import type { CourseGuide } from '@/types'

const tutorialRange = (tutorials: number[]): string =>
    tutorials.length === 1 ? `Tutorial ${tutorials[0]}` : `Tutorials ${tutorials[0]}–${tutorials[tutorials.length - 1]}`

const weekRange = (weeks: number[]): string =>
    weeks.length === 1 ? `Week ${weeks[0]}` : `Weeks ${weeks[0]}–${weeks[weeks.length - 1]}`

const hasItems = <T,>(items: T[] | null | undefined): items is T[] => Array.isArray(items) && items.length > 0

interface GuideSectionProps {
    icon: React.ElementType
    title: string
    children: React.ReactNode
}

const GuideSection: React.FC<GuideSectionProps> = ({ icon: Icon, title, children }) => (
    <section className="space-y-4">
        <h3 className="flex items-center gap-3 text-base sm:text-lg font-bold tracking-tight text-foreground">
            <span className="size-9 shrink-0 rounded-lg bg-teal/12 text-teal border border-teal/25 flex items-center justify-center">
                <Icon className="size-4.5" aria-hidden="true" />
            </span>
            {title}
        </h3>
        <div className="space-y-3.5 sm:pl-12 [&_p]:max-w-[70ch]">{children}</div>
    </section>
)

const SubHeading: React.FC<{ icon?: React.ElementType; children: React.ReactNode }> = ({ icon: Icon, children }) => (
    <h4 className="flex items-center gap-1.5 text-sm font-semibold text-foreground">
        {Icon && <Icon className="size-4 text-teal" aria-hidden="true" />}
        {children}
    </h4>
)

type CalloutTone = 'note' | 'highlight' | 'warning'

const CALLOUT_TONES: Record<CalloutTone, string> = {
    note: 'border-primary bg-primary/[0.06]',
    highlight: 'border-teal bg-teal/[0.08]',
    warning: 'border-warning bg-warning/[0.08]',
}

const Callout: React.FC<{ tone?: CalloutTone; children: React.ReactNode }> = ({ tone = 'note', children }) => (
    <div className={cn('max-w-[70ch] pl-4 pr-3.5 py-3 border-l-4 rounded-r-lg text-sm leading-6 text-foreground/90', CALLOUT_TONES[tone])}>
        {children}
    </div>
)

const FactStrip: React.FC<{ facts: GuideFact[]; className?: string }> = ({ facts, className }) => (
    <dl className={cn('flex flex-wrap gap-2', className)}>
        {facts.map(fact => (
            <div key={fact.label} className="flex items-baseline gap-1.5 px-3 py-2 rounded-lg border border-teal/30 bg-teal/[0.07]">
                <dd className="font-mono text-base font-bold text-teal">{fact.value}</dd>
                <dt className="text-xs font-medium text-foreground/80">{fact.label}</dt>
            </div>
        ))}
    </dl>
)

const Emphasized: React.FC<{ text: string; patterns: RegExp[] }> = ({ text, patterns }) => {
    const combined = new RegExp(`(${patterns.map(pattern => pattern.source).join('|')})`, 'g')
    return (
        <>
            {text.split(combined).map((part, index) =>
                index % 2 === 1 ? <strong key={index} className="font-semibold text-foreground">{part}</strong> : part
            )}
        </>
    )
}

const Paragraphs: React.FC<{ items: string[]; className?: string }> = ({ items, className }) => (
    <div className="space-y-2">
        {items.map(paragraph => (
            <p key={paragraph} className={cn('text-sm leading-6 text-foreground/85', className)}>{paragraph}</p>
        ))}
    </div>
)

const NumberBadge: React.FC<{ children: React.ReactNode }> = ({ children }) => (
    <span className="size-7 shrink-0 rounded-full bg-teal text-background flex items-center justify-center font-mono text-xs font-bold">
        {children}
    </span>
)

const GuideMarkdown: React.FC<{ markdown: string }> = ({ markdown }) => (
    <div className="[&_p]:text-sm [&_p]:leading-6 [&_p]:mb-3 [&_li]:text-sm [&_li]:leading-6 [&_td]:text-sm [&_th]:text-sm [&_h3]:text-base [&_h3]:mt-6 [&_h4]:text-sm">
        <ReactMarkdown remarkPlugins={[remarkGfm]} components={READING_COMPONENTS}>
            {markdown}
        </ReactMarkdown>
    </div>
)

const StartTab: React.FC<{ guide: CourseGuide }> = ({ guide }) => (
    <>
        {hasItems(guide.needs) && (
            <GuideSection icon={Wrench} title="What you need">
                <ul className="grid gap-2 sm:grid-cols-2">
                    {guide.needs.map(need => (
                        <li key={need} className="flex gap-2.5 p-3.5 rounded-lg border border-border bg-muted/30 text-sm leading-6 text-foreground/90 transition-colors duration-200 ease-in-out hover:border-teal/40">
                            <CheckCircle2 className="size-4 mt-1 shrink-0 text-teal" aria-hidden="true" />
                            {need}
                        </li>
                    ))}
                </ul>
            </GuideSection>
        )}
        {hasItems(guide.steps) && (
            <GuideSection icon={ListChecks} title="For each tutorial">
                <ol className="space-y-2">
                    {guide.steps.map((step, index) => (
                        <li key={step} className="flex gap-3 text-sm leading-6 text-foreground/90">
                            <NumberBadge>{index + 1}</NumberBadge>
                            <span className="pt-0.5">{step}</span>
                        </li>
                    ))}
                </ol>
                {guide.stepsNote && (
                    <Callout>{guide.stepsNote}</Callout>
                )}
            </GuideSection>
        )}
        {hasItems(guide.support) && (
            <GuideSection icon={HeartHandshake} title="If something upsets you">
                <div className="space-y-2 pl-4 pr-3.5 py-3.5 border-l-4 border-teal rounded-r-lg bg-teal/[0.08]">
                    {guide.support.map((paragraph, index) => (
                        <p
                            key={paragraph}
                            className={cn('text-sm leading-6', index === guide.support!.length - 1 ? 'font-semibold text-foreground' : 'text-foreground/85')}
                        >
                            {paragraph}
                        </p>
                    ))}
                </div>
            </GuideSection>
        )}
        {guide.typing && (
            <GuideSection icon={Keyboard} title="Typing code">
                <GuideMarkdown markdown={guide.typing} />
            </GuideSection>
        )}
    </>
)

const AboutTab: React.FC<{ guide: CourseGuide }> = ({ guide }) => {
    const totalHours = Number(guide.hours?.total) || 0
    return (
        <>
            {hasItems(guide.facts) && (
                <dl className="grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-2">
                    {guide.facts.map(fact => (
                        <div key={fact.label} className="bg-card p-3.5">
                            <dt className="text-[11px] font-semibold uppercase tracking-wider text-teal">{fact.label}</dt>
                            <dd className="mt-1 text-sm font-semibold leading-6 text-foreground">{fact.value}</dd>
                        </div>
                    ))}
                </dl>
            )}
            {guide.about && (
                <GuideSection icon={Info} title="About the course">
                    <GuideMarkdown markdown={guide.about} />
                </GuideSection>
            )}
            {hasItems(guide.outcomes) && (
                <GuideSection icon={Target} title="What you'll be able to do">
                    {guide.outcomesIntro && <p className="text-sm leading-6 text-foreground/85">{guide.outcomesIntro}</p>}
                    <ol className="space-y-2.5">
                        {guide.outcomes.map((outcome, index) => (
                            <li key={outcome} className="flex gap-3 text-sm leading-6 text-foreground/90">
                                <NumberBadge>{index + 1}</NumberBadge>
                                <span className="pt-0.5">{outcome}</span>
                            </li>
                        ))}
                    </ol>
                    {guide.outcomesNote && <Callout tone="highlight">{guide.outcomesNote}</Callout>}
                    {hasItems(guide.skillsMap) && (
                        <ul className="divide-y divide-border/60 rounded-xl border border-border">
                            {guide.skillsMap.map(row => (
                                <li key={row.module} className="p-3.5 space-y-1">
                                    <p className="text-sm font-bold text-foreground">{row.module}</p>
                                    <p className="text-sm leading-6 text-muted-foreground">
                                        <span className="font-semibold text-teal">WHO life skills:</span> {row.lifeSkills}
                                    </p>
                                    <p className="text-sm leading-6 text-muted-foreground">
                                        <span className="font-semibold text-teal">Skills at work:</span> {row.workSkills}
                                    </p>
                                </li>
                            ))}
                        </ul>
                    )}
                </GuideSection>
            )}
            {guide.audience && (hasItems(guide.audience.items) || hasItems(guide.audience.roles) || guide.audience.note) && (
                <GuideSection icon={Users} title="Who it's for">
                    {hasItems(guide.audience.items) && (
                        <ul className="list-disc pl-5 space-y-1.5 text-sm leading-6 text-foreground/90 marker:text-teal">
                            {guide.audience.items.map(item => <li key={item}>{item}</li>)}
                        </ul>
                    )}
                    {guide.audience.note && <p className="text-sm leading-6 text-foreground/85">{guide.audience.note}</p>}
                    {hasItems(guide.audience.roles) && (
                        <div className="space-y-2">
                            <SubHeading icon={BriefcaseBusiness}>Roles this course can lead to</SubHeading>
                            <ul className="flex flex-wrap gap-1.5">
                                {guide.audience.roles.map(role => (
                                    <li key={role} className="px-3 py-1.5 rounded-full border border-teal/30 bg-teal/[0.07] text-xs font-semibold text-foreground">
                                        {role}
                                    </li>
                                ))}
                            </ul>
                        </div>
                    )}
                </GuideSection>
            )}
            {guide.hours && hasItems(guide.hours.rows) && (
                <GuideSection icon={Clock} title={guide.hours.total ? `How the ${guide.hours.total} hours add up` : 'How the hours add up'}>
                    {guide.hours.intro && <p className="text-sm leading-6 text-foreground/85">{guide.hours.intro}</p>}
                    <ul className="space-y-2.5">
                        {guide.hours.rows.map(row => {
                            const hours = Number(row.hours) || 0
                            return (
                                <li key={row.activity} className="space-y-1">
                                    <div className="flex items-baseline justify-between gap-3 text-sm">
                                        <span className="font-medium text-foreground">{row.activity}</span>
                                        <span className="shrink-0 font-mono font-bold text-teal">{row.hours} h</span>
                                    </div>
                                    {totalHours > 0 && (
                                        <div className="h-2 rounded-full bg-muted overflow-hidden" aria-hidden="true">
                                            <div className="h-full rounded-full bg-teal" style={{ width: `${Math.min(100, (hours / totalHours) * 100)}%` }} />
                                        </div>
                                    )}
                                    {row.submit && <p className="text-xs text-muted-foreground"><span className="font-semibold text-foreground/80">You submit:</span> {row.submit}</p>}
                                </li>
                            )
                        })}
                    </ul>
                    {guide.hours.total && (
                        <p className="flex justify-between px-3.5 py-2.5 rounded-lg bg-teal/[0.08] border border-teal/25 text-sm font-bold text-foreground">
                            <span>Total</span>
                            <span className="font-mono text-teal">{guide.hours.total} h</span>
                        </p>
                    )}
                </GuideSection>
            )}
        </>
    )
}

const ScheduleTab: React.FC<{ guide: CourseGuide }> = ({ guide }) => (
    <>
        {guide.labs && (hasItems(guide.labs.text) || hasItems(guide.labs.items)) && (
            <GuideSection icon={FlaskConical} title="Labs and capstone project">
                <Paragraphs items={guide.labs.text} />
                {hasItems(guide.labs.items) && (
                    <ul className="divide-y divide-border/60 rounded-xl border border-border">
                        {guide.labs.items.map(lab => (
                            <li key={lab.name} className="flex items-start justify-between gap-4 p-3.5">
                                <span className="min-w-0">
                                    <span className="block text-sm font-bold text-foreground">{lab.name}</span>
                                    <span className="block text-sm text-muted-foreground">{lab.covers}</span>
                                </span>
                                <span className="shrink-0 px-2.5 py-1 rounded-full bg-teal/10 text-teal font-mono text-xs font-bold">{lab.week}</span>
                            </li>
                        ))}
                    </ul>
                )}
            </GuideSection>
        )}
        {hasItems(guide.logsIntro) && (
            <GuideSection icon={NotebookPen} title="Logs and portfolio">
                <Paragraphs items={guide.logsIntro} />
                {hasItems(guide.logs) && (
                    <ul className="grid gap-2 sm:grid-cols-2">
                        {guide.logs.map(log => (
                            <li key={log.logType} className="p-3.5 rounded-lg border border-border bg-muted/30">
                                <p className="text-sm font-bold text-foreground">{log.title}</p>
                                <p className="mt-0.5 text-xs text-muted-foreground">
                                    {weekRange(log.startWeek === log.endWeek ? [log.startWeek] : [log.startWeek, log.endWeek])}
                                    {log.days !== null && <> · <span className="font-mono">{log.days}</span> days</>}
                                    {log.reflection && <> · <span className="font-mono">{log.reflection.minWords}–{log.reflection.maxWords}</span>-word reflection</>}
                                </p>
                            </li>
                        ))}
                    </ul>
                )}
            </GuideSection>
        )}
        {hasItems(guide.modules) && (
            <GuideSection icon={Layers} title="Modules">
                <ol className="space-y-2">
                    {guide.modules.map(module => (
                        <li key={module.number} className="p-4 rounded-xl border border-border bg-muted/20 transition-colors duration-200 ease-in-out hover:border-teal/40">
                            <p className="flex flex-wrap items-center gap-x-1 text-xs font-medium text-muted-foreground">
                                <span className="mr-1 px-2 py-0.5 rounded-full bg-teal text-background font-mono font-bold">Module {module.number}</span>
                                {hasItems(module.weeks) && <><span aria-hidden="true"> · </span>{weekRange(module.weeks)}</>}
                                {hasItems(module.tutorials) && <><span aria-hidden="true"> · </span>{tutorialRange(module.tutorials)}</>}
                            </p>
                            <p className="mt-2 text-base font-bold tracking-tight text-foreground">{module.title}</p>
                            {module.summary.map((paragraph, index) => (
                                <p key={index} className="mt-1.5 text-sm leading-6 text-foreground/80">{paragraph}</p>
                            ))}
                        </li>
                    ))}
                </ol>
            </GuideSection>
        )}
        {hasItems(guide.weeks) && (
            <GuideSection icon={CalendarRange} title="The 12 weeks at a glance">
                <ol className="divide-y divide-border/60 rounded-xl border border-border overflow-hidden">
                    {guide.weeks.map(week => (
                        <li key={week.week} className="grid grid-cols-[3.75rem_1fr] gap-3 p-3.5 text-sm leading-6 even:bg-muted/25">
                            <span className="self-start px-2 py-0.5 rounded-md bg-teal/10 text-teal text-center font-mono text-xs font-bold">Wk {week.week}</span>
                            <span className="min-w-0">
                                <span className="block font-medium text-foreground">{week.videos}</span>
                                {week.alsoThisWeek && <span className="block text-muted-foreground">{week.alsoThisWeek}</span>}
                            </span>
                        </li>
                    ))}
                </ol>
            </GuideSection>
        )}
        {hasItems(guide.liveSessions) && (
            <GuideSection icon={Video} title="Live sessions">
                {guide.liveSessionNote && <Callout>{guide.liveSessionNote}</Callout>}
                <ul className="space-y-2.5">
                    {guide.liveSessions.map(session => (
                        <li key={session.number} className="text-sm leading-6 text-foreground/85">
                            <span className="font-bold text-teal">
                                Live session {session.number}
                                {session.week !== undefined && <> · week <span className="font-mono">{session.week}</span></>}:
                            </span>{' '}
                            {session.text}
                        </li>
                    ))}
                </ul>
            </GuideSection>
        )}
    </>
)

const MarksTab: React.FC<{ guide: CourseGuide }> = ({ guide }) => {
    const examFacts = getExamFacts(guide.finalExam)
    return (
        <>
            {hasItems(guide.marks) && (
                <GuideSection icon={Percent} title="What counts towards your marks">
                    <ul className="divide-y divide-border/60 rounded-xl border border-border">
                        {guide.marks.map(row => (
                            <li key={row.what} className="flex items-center justify-between gap-4 p-3.5">
                                <span className="min-w-0">
                                    <span className="block text-sm font-bold text-foreground">{row.what}</span>
                                    <span className="block text-sm text-muted-foreground">{row.how}</span>
                                </span>
                                <span className="shrink-0 font-mono text-xl font-bold text-teal">{row.marks}</span>
                            </li>
                        ))}
                    </ul>
                    {guide.passRule && <Callout tone="warning">{guide.passRule}</Callout>}
                    {guide.certificate && <Callout tone="highlight">{guide.certificate}</Callout>}
                </GuideSection>
            )}
            {(guide.finalExam || guide.examNote || guide.revision) && (
                <GuideSection icon={GraduationCap} title="Final exam">
                    {examFacts.length > 0 && <FactStrip facts={examFacts} />}
                    {guide.finalExam && (
                        <p className="text-sm leading-6 text-foreground/85">
                            <Emphasized text={guide.finalExam} patterns={EXAM_EMPHASIS} />
                        </p>
                    )}
                    {guide.examNote && guide.examNote !== guide.finalExam && (
                        <Callout tone="highlight">
                            <span className="block font-semibold text-foreground">How to prepare</span>
                            <Emphasized text={guide.examNote} patterns={EXAM_EMPHASIS} />
                        </Callout>
                    )}
                    {guide.revision && (
                        <div className="space-y-1.5">
                            <SubHeading>{guide.revision.intro}</SubHeading>
                            <ul className="list-disc pl-5 space-y-1 text-sm leading-6 text-foreground/85 marker:text-teal">
                                {guide.revision.items.map(item => <li key={item}>{item}</li>)}
                            </ul>
                        </div>
                    )}
                </GuideSection>
            )}
            {hasItems(guide.safetyRules) && (
                <GuideSection icon={ShieldCheck} title="Who sees your work">
                    <ul className="grid gap-2 sm:grid-cols-2">
                        {guide.safetyRules.map(rule => (
                            <li key={rule.title} className="p-3.5 rounded-lg border border-warning/30 border-l-4 border-l-warning bg-warning/[0.06] text-sm leading-6 text-foreground/85">
                                <span className="block font-bold text-foreground">{rule.title}</span> {rule.text}
                            </li>
                        ))}
                    </ul>
                </GuideSection>
            )}
        </>
    )
}

type TabId = 'start' | 'about' | 'schedule' | 'marks'

const TABS: Array<{ id: TabId; label: string; has: (guide: CourseGuide) => boolean; Panel: React.FC<{ guide: CourseGuide }> }> = [
    {
        id: 'start',
        label: 'Start here',
        has: guide => hasItems(guide.needs) || hasItems(guide.steps) || hasItems(guide.support) || Boolean(guide.typing),
        Panel: StartTab,
    },
    {
        id: 'about',
        label: 'About the course',
        has: guide => hasItems(guide.facts) || Boolean(guide.about) || hasItems(guide.outcomes) || Boolean(guide.audience) || hasItems(guide.hours?.rows),
        Panel: AboutTab,
    },
    {
        id: 'schedule',
        label: 'Schedule',
        has: guide => Boolean(guide.labs) || hasItems(guide.logsIntro) || hasItems(guide.modules) || hasItems(guide.weeks) || hasItems(guide.liveSessions),
        Panel: ScheduleTab,
    },
    {
        id: 'marks',
        label: 'Marks and exam',
        has: guide => hasItems(guide.marks) || Boolean(guide.finalExam) || hasItems(guide.safetyRules),
        Panel: MarksTab,
    },
]

interface CourseGuideCardProps {
    guide: CourseGuide
    defaultOpen?: boolean
}

export const CourseGuideCard: React.FC<CourseGuideCardProps> = ({ guide, defaultOpen = false }) => {
    const [isOpen, setIsOpen] = useState(defaultOpen)
    const tabs = TABS.filter(tab => tab.has(guide))
    const [activeTab, setActiveTab] = useState<TabId>(tabs[0]?.id ?? 'start')
    const baseId = useId()
    const current = tabs.find(tab => tab.id === activeTab) ?? tabs[0]
    const introFacts = getIntroFacts(guide.intro)

    const handleTabKey = (event: React.KeyboardEvent<HTMLDivElement>): void => {
        if (event.key !== 'ArrowRight' && event.key !== 'ArrowLeft') return
        const index = tabs.findIndex(tab => tab.id === current?.id)
        const next = tabs[(index + (event.key === 'ArrowRight' ? 1 : tabs.length - 1)) % tabs.length]
        setActiveTab(next.id)
        document.getElementById(`${baseId}-tab-${next.id}`)?.focus()
    }

    return (
        <Card className="relative border border-teal/30 bg-card shadow-sm py-0 gap-0 overflow-hidden transition-all duration-300 ease-in-out hover:border-teal/50">
            <div className="absolute inset-y-0 left-0 w-1 bg-teal" aria-hidden="true" />
            <div className="p-5 sm:px-7 sm:py-6 space-y-4">
                <div className="flex items-start gap-3.5">
                    <span className="size-11 shrink-0 rounded-xl bg-teal/10 text-teal border border-teal/20 flex items-center justify-center">
                        <BookMarked className="size-5" aria-hidden="true" />
                    </span>
                    <div className="min-w-0 space-y-1.5">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-teal">Course guide</p>
                        <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-foreground">How this course works</h2>
                        {introFacts.length > 0 && <FactStrip facts={introFacts} className="pt-1.5" />}
                        {guide.intro && (
                            <p className={cn('max-w-[70ch] pt-1 text-sm leading-6 text-foreground/80', !isOpen && 'line-clamp-2')}>{guide.intro}</p>
                        )}
                    </div>
                </div>
                <button
                    type="button"
                    onClick={() => setIsOpen(open => !open)}
                    aria-expanded={isOpen}
                    aria-controls={`${baseId}-guide`}
                    className="inline-flex items-center gap-1.5 min-h-11 sm:min-h-10 px-4 rounded-lg border border-teal/40 bg-teal/10 text-sm font-semibold text-teal cursor-pointer transition duration-200 ease-in-out hover:bg-teal/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                    {isOpen ? 'Hide the guide' : 'Read the full guide'}
                    <ChevronDown className={cn('size-4 transition-transform duration-200 ease-in-out', isOpen && 'rotate-180')} aria-hidden="true" />
                </button>
            </div>

            {isOpen && current && (
                <div id={`${baseId}-guide`} className="border-t border-border/70">
                    {tabs.length > 1 && (
                        <div
                            role="tablist"
                            aria-label="Course guide"
                            onKeyDown={handleTabKey}
                            className="flex gap-1 overflow-x-auto mx-4 sm:mx-7 mt-4 p-1 rounded-xl bg-muted/60 border border-border [scrollbar-width:none]"
                        >
                            {tabs.map(tab => {
                                const isActive = tab.id === current.id
                                return (
                                    <button
                                        key={tab.id}
                                        id={`${baseId}-tab-${tab.id}`}
                                        type="button"
                                        role="tab"
                                        aria-selected={isActive}
                                        aria-controls={`${baseId}-panel-${tab.id}`}
                                        tabIndex={isActive ? 0 : -1}
                                        onClick={() => setActiveTab(tab.id)}
                                        className={cn(
                                            'flex-1 shrink-0 min-h-10 px-3.5 rounded-lg text-sm font-semibold whitespace-nowrap cursor-pointer transition-all duration-200 ease-in-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring',
                                            isActive ? 'bg-card text-teal shadow-sm ring-1 ring-teal/30' : 'text-muted-foreground hover:text-foreground hover:bg-card/50'
                                        )}
                                    >
                                        {tab.label}
                                    </button>
                                )
                            })}
                        </div>
                    )}
                    <div
                        id={`${baseId}-panel-${current.id}`}
                        role={tabs.length > 1 ? 'tabpanel' : undefined}
                        aria-labelledby={tabs.length > 1 ? `${baseId}-tab-${current.id}` : undefined}
                        className="px-5 sm:px-7 py-6 space-y-8 [&>section+section]:border-t [&>section+section]:border-border/70 [&>section+section]:pt-8"
                    >
                        <current.Panel guide={guide} />
                    </div>
                </div>
            )}
        </Card>
    )
}
