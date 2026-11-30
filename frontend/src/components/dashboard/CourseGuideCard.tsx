import { useId, useState } from 'react'
import {
    BookMarked,
    BriefcaseBusiness,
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
    <section className="space-y-3">
        <h3 className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-muted-foreground">
            <Icon className="size-3.5 text-teal" aria-hidden="true" />
            {title}
        </h3>
        {children}
    </section>
)

const Paragraphs: React.FC<{ items: string[]; className?: string }> = ({ items, className }) => (
    <div className="space-y-1.5">
        {items.map(paragraph => (
            <p key={paragraph} className={cn('text-xs leading-5 text-foreground/85', className)}>{paragraph}</p>
        ))}
    </div>
)

const GuideMarkdown: React.FC<{ markdown: string }> = ({ markdown }) => (
    <div className="text-sm [&_p]:text-xs [&_p]:leading-5 [&_p]:mb-2.5 [&_li]:text-xs [&_li]:leading-5 [&_td]:text-xs [&_th]:text-xs">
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
                        <li key={need} className="p-3 rounded-lg border border-border/70 bg-background/40 text-xs leading-5 text-foreground/85">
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
                        <li key={step} className="flex gap-3 text-xs leading-5 text-foreground/85">
                            <span className="size-6 shrink-0 rounded-md bg-teal/10 text-teal border border-teal/20 flex items-center justify-center font-mono text-[11px] font-semibold">
                                {index + 1}
                            </span>
                            <span className="pt-0.5">{step}</span>
                        </li>
                    ))}
                </ol>
                {guide.stepsNote && (
                    <p className="flex items-start gap-2 p-3 rounded-lg bg-muted/50 text-xs leading-5 text-muted-foreground">
                        <Info className="size-3.5 mt-0.5 shrink-0 text-primary" aria-hidden="true" />
                        {guide.stepsNote}
                    </p>
                )}
            </GuideSection>
        )}
        {hasItems(guide.support) && (
            <GuideSection icon={HeartHandshake} title="If something upsets you">
                <div className="space-y-2 p-3.5 rounded-lg border border-teal/25 bg-teal/[0.05]">
                    {guide.support.map((paragraph, index) => (
                        <p
                            key={paragraph}
                            className={cn('text-xs leading-5', index === guide.support!.length - 1 ? 'font-semibold text-foreground' : 'text-foreground/85')}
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
                <dl className="grid gap-px overflow-hidden rounded-lg border border-border/70 bg-border/70 sm:grid-cols-2">
                    {guide.facts.map(fact => (
                        <div key={fact.label} className="bg-card p-3">
                            <dt className="text-[11px] font-medium uppercase tracking-wider text-muted-foreground">{fact.label}</dt>
                            <dd className="mt-0.5 text-xs leading-5 text-foreground">{fact.value}</dd>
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
                    {guide.outcomesIntro && <p className="text-xs leading-5 text-muted-foreground">{guide.outcomesIntro}</p>}
                    <ol className="space-y-2">
                        {guide.outcomes.map((outcome, index) => (
                            <li key={outcome} className="flex gap-3 text-xs leading-5 text-foreground/85">
                                <span className="w-5 shrink-0 font-mono text-[11px] font-semibold text-teal pt-px">{index + 1}</span>
                                <span>{outcome}</span>
                            </li>
                        ))}
                    </ol>
                    {guide.outcomesNote && <p className="text-xs leading-5 text-foreground/85">{guide.outcomesNote}</p>}
                    {hasItems(guide.skillsMap) && (
                        <ul className="divide-y divide-border/60 rounded-lg border border-border/70">
                            {guide.skillsMap.map(row => (
                                <li key={row.module} className="p-3 space-y-1">
                                    <p className="text-sm font-semibold text-foreground">{row.module}</p>
                                    <p className="text-xs leading-5 text-muted-foreground">
                                        <span className="font-medium text-foreground/85">WHO life skills:</span> {row.lifeSkills}
                                    </p>
                                    <p className="text-xs leading-5 text-muted-foreground">
                                        <span className="font-medium text-foreground/85">Skills at work:</span> {row.workSkills}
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
                        <ul className="list-disc pl-5 space-y-1 text-xs leading-5 text-foreground/85 marker:text-teal">
                            {guide.audience.items.map(item => <li key={item}>{item}</li>)}
                        </ul>
                    )}
                    {guide.audience.note && <p className="text-xs leading-5 text-foreground/85">{guide.audience.note}</p>}
                    {hasItems(guide.audience.roles) && (
                        <div className="space-y-2">
                            <p className="flex items-center gap-1.5 text-xs font-medium text-foreground">
                                <BriefcaseBusiness className="size-3.5 text-teal" aria-hidden="true" />
                                Roles this course can lead to
                            </p>
                            <ul className="flex flex-wrap gap-1.5">
                                {guide.audience.roles.map(role => (
                                    <li key={role} className="px-2.5 py-1 rounded-md border border-border/70 bg-background/40 text-xs text-foreground/85">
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
                    {guide.hours.intro && <p className="text-xs leading-5 text-foreground/85">{guide.hours.intro}</p>}
                    <ul className="space-y-2.5">
                        {guide.hours.rows.map(row => {
                            const hours = Number(row.hours) || 0
                            return (
                                <li key={row.activity} className="space-y-1">
                                    <div className="flex items-baseline justify-between gap-3 text-xs">
                                        <span className="text-foreground/85">{row.activity}</span>
                                        <span className="shrink-0 font-mono font-semibold text-foreground">{row.hours} h</span>
                                    </div>
                                    {totalHours > 0 && (
                                        <div className="h-1.5 rounded-full bg-muted overflow-hidden" aria-hidden="true">
                                            <div className="h-full rounded-full bg-teal/70" style={{ width: `${Math.min(100, (hours / totalHours) * 100)}%` }} />
                                        </div>
                                    )}
                                    {row.submit && <p className="text-[11px] text-muted-foreground">You submit: {row.submit}</p>}
                                </li>
                            )
                        })}
                    </ul>
                    {guide.hours.total && (
                        <p className="flex justify-between border-t border-border/70 pt-2 text-xs font-semibold text-foreground">
                            <span>Total</span>
                            <span className="font-mono">{guide.hours.total} h</span>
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
                    <ul className="divide-y divide-border/60 rounded-lg border border-border/70">
                        {guide.labs.items.map(lab => (
                            <li key={lab.name} className="flex items-start justify-between gap-4 p-3">
                                <span className="min-w-0">
                                    <span className="block text-sm font-medium text-foreground">{lab.name}</span>
                                    <span className="block text-xs text-muted-foreground">{lab.covers}</span>
                                </span>
                                <span className="shrink-0 font-mono text-xs font-semibold text-foreground">{lab.week}</span>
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
                            <li key={log.logType} className="p-3 rounded-lg border border-border/70 bg-background/40">
                                <p className="text-sm font-semibold text-foreground">{log.title}</p>
                                <p className="text-[11px] text-muted-foreground">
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
                        <li key={module.number} className="p-3.5 rounded-lg border border-border/70 bg-background/40">
                            <p className="text-[11px] font-medium text-muted-foreground">
                                <span className="font-mono font-semibold text-teal">Module {module.number}</span>
                                {hasItems(module.weeks) && <><span aria-hidden="true"> · </span>{weekRange(module.weeks)}</>}
                                {hasItems(module.tutorials) && <><span aria-hidden="true"> · </span>{tutorialRange(module.tutorials)}</>}
                            </p>
                            <p className="mt-0.5 text-sm font-semibold text-foreground">{module.title}</p>
                            {module.summary.map((paragraph, index) => (
                                <p key={index} className="mt-1.5 text-xs leading-5 text-muted-foreground">{paragraph}</p>
                            ))}
                        </li>
                    ))}
                </ol>
            </GuideSection>
        )}
        {hasItems(guide.weeks) && (
            <GuideSection icon={CalendarRange} title="The 12 weeks at a glance">
                <ol className="divide-y divide-border/60 rounded-lg border border-border/70">
                    {guide.weeks.map(week => (
                        <li key={week.week} className="grid grid-cols-[3.25rem_1fr] gap-3 p-3 text-xs leading-5">
                            <span className="font-mono font-semibold text-teal">Wk {week.week}</span>
                            <span className="min-w-0">
                                <span className="block text-foreground/90">{week.videos}</span>
                                {week.alsoThisWeek && <span className="block text-muted-foreground">{week.alsoThisWeek}</span>}
                            </span>
                        </li>
                    ))}
                </ol>
            </GuideSection>
        )}
        {hasItems(guide.liveSessions) && (
            <GuideSection icon={Video} title="Live sessions">
                {guide.liveSessionNote && <p className="text-xs leading-5 text-muted-foreground">{guide.liveSessionNote}</p>}
                <ul className="space-y-2">
                    {guide.liveSessions.map(session => (
                        <li key={session.number} className="text-xs leading-5 text-foreground/85">
                            <span className="font-semibold text-foreground">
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

const MarksTab: React.FC<{ guide: CourseGuide }> = ({ guide }) => (
    <>
        {hasItems(guide.marks) && (
            <GuideSection icon={Percent} title="What counts towards your marks">
                <ul className="divide-y divide-border/60 rounded-lg border border-border/70">
                    {guide.marks.map(row => (
                        <li key={row.what} className="flex items-start justify-between gap-4 p-3">
                            <span className="min-w-0">
                                <span className="block text-sm font-medium text-foreground">{row.what}</span>
                                <span className="block text-xs text-muted-foreground">{row.how}</span>
                            </span>
                            <span className="shrink-0 font-mono text-sm font-semibold text-foreground">{row.marks}</span>
                        </li>
                    ))}
                </ul>
                {guide.passRule && <p className="text-xs leading-5 text-muted-foreground">{guide.passRule}</p>}
                {guide.certificate && <p className="text-xs leading-5 text-foreground/85">{guide.certificate}</p>}
            </GuideSection>
        )}
        {(guide.finalExam || guide.examNote || guide.revision) && (
            <GuideSection icon={GraduationCap} title="Final exam">
                {guide.finalExam && <p className="text-xs leading-5 text-foreground/85">{guide.finalExam}</p>}
                {guide.examNote && guide.examNote !== guide.finalExam && <p className="text-xs leading-5 text-foreground/85">{guide.examNote}</p>}
                {guide.revision && (
                    <div className="space-y-1.5">
                        <p className="text-xs font-medium text-foreground">{guide.revision.intro}</p>
                        <ul className="list-disc pl-5 space-y-1 text-xs leading-5 text-muted-foreground marker:text-teal">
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
                        <li key={rule.title} className="p-3 rounded-lg border border-warning/25 bg-warning/[0.06] text-xs leading-5 text-foreground/85">
                            <span className="font-semibold text-foreground">{rule.title}</span> {rule.text}
                        </li>
                    ))}
                </ul>
            </GuideSection>
        )}
    </>
)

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
                        <h2 className="text-lg sm:text-xl font-bold tracking-tight text-foreground">How this course works</h2>
                        {guide.intro && (
                            <p className={cn('text-sm leading-6 text-foreground/80', !isOpen && 'line-clamp-2')}>{guide.intro}</p>
                        )}
                    </div>
                </div>
                <button
                    type="button"
                    onClick={() => setIsOpen(open => !open)}
                    aria-expanded={isOpen}
                    aria-controls={`${baseId}-guide`}
                    className="inline-flex items-center gap-1.5 min-h-11 sm:min-h-9 px-3 rounded-lg border border-teal/30 bg-teal/[0.06] text-xs font-semibold text-teal cursor-pointer transition duration-200 ease-in-out hover:bg-teal/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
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
                            className="flex gap-1 overflow-x-auto px-4 sm:px-6 border-b border-border/70 [scrollbar-width:none]"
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
                                            'shrink-0 min-h-11 px-3 -mb-px border-b-2 text-xs font-semibold whitespace-nowrap cursor-pointer transition-colors duration-200 ease-in-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring',
                                            isActive ? 'border-teal text-foreground' : 'border-transparent text-muted-foreground hover:text-foreground'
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
                        className="px-5 sm:px-7 py-5 space-y-7"
                    >
                        <current.Panel guide={guide} />
                    </div>
                </div>
            )}
        </Card>
    )
}
