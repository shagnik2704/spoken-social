import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { ArrowRight, Check, CheckCircle2, ChevronDown, Info, LayoutList, Video } from 'lucide-react'
import { toast } from 'sonner'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Card, CardContent } from '@/components/ui/card'
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from '@/components/ui/collapsible'
import { Skeleton } from '@/components/ui/skeleton'
import api from '@/lib/axios'
import {
    assessmentLabel,
    courseContentPath,
    getGuideWeek,
    getNextStep,
    getWeekLiveSessions,
    getWeekLogs,
    getWeekNotes,
    getWeekTopic,
    hasCourseContentPage,
    isTutorialCompleted,
    localDateIso,
    moduleLabel,
    tutorialPath,
} from '@/lib/learnerPack'
import { cn } from '@/lib/utils'
import { useLearnerPackStore } from '@/store/learnerPackStore'
import { useUserStore } from '@/store/userStore'
import type { HabitLogsResponse, HabitLogType, LearnerPackOverviewTutorial } from '@/types'
import { CourseGuideCard } from './CourseGuideCard'
import { CourseMaterialsCard } from './CourseMaterialsCard'
import { HabitLogCard } from './HabitLogCard'
import { ProgressRing } from './ProgressRing'
import { TutorialRow } from './TutorialRow'
import { AssessmentRow } from './AssessmentRow'

type HabitLogs = Pick<HabitLogsResponse, 'logs' | 'reflections'>

const EMPTY_LOGS: HabitLogs = { logs: {}, reflections: {} }

const errorDetail = (error: unknown): string | undefined => {
    const detail = (error as { response?: { data?: { detail?: unknown } } })?.response?.data?.detail
    return typeof detail === 'string' ? detail : undefined
}

interface WeekNoteProps {
    icon: React.ElementType
    title: string
    text?: string
}

const WeekNote: React.FC<WeekNoteProps> = ({ icon: Icon, title, text }) => (
    <div className="flex items-start gap-3 p-3.5 rounded-xl border border-border/70 bg-muted/20">
        <span className="size-8 shrink-0 rounded-lg bg-primary/10 text-primary border border-primary/20 flex items-center justify-center">
            <Icon className="size-4" aria-hidden="true" />
        </span>
        <div className="min-w-0 pt-0.5">
            <p className="text-sm font-semibold text-foreground">{title}</p>
            {text && <p className="mt-0.5 text-xs leading-5 text-muted-foreground">{text}</p>}
        </div>
    </div>
)

const tutorialRangeLabel = (tutorials: LearnerPackOverviewTutorial[]): string =>
    tutorials.length === 1
        ? `Tutorial ${tutorials[0].number}`
        : `Tutorials ${tutorials[0].number}–${tutorials[tutorials.length - 1].number}`

export const LearnerPackTracker: React.FC = () => {
    const activeCourseId = useUserStore(state => state.activeCourseId)
    const overview = useLearnerPackStore(state => (state.overviewCourseId === activeCourseId ? state.overview : null))
    const isLoadingOverview = useLearnerPackStore(state => state.isLoadingOverview)
    const fetchOverview = useLearnerPackStore(state => state.fetchOverview)

    const [habitLogs, setHabitLogs] = useState<HabitLogs>(EMPTY_LOGS)
    const [openWeeks, setOpenWeeks] = useState<Record<number, boolean>>({})
    const [opensAllWeeks] = useState(() => window.matchMedia('(min-width: 640px)').matches)
    const [isCheckingIn, setIsCheckingIn] = useState(false)

    const loadHabitLogs = useCallback(async (courseId: string): Promise<HabitLogs> => {
        const res = await api.get<HabitLogsResponse>(`/api/learner-pack/habit-logs/${courseId}`)
        return { logs: res.data.logs ?? {}, reflections: res.data.reflections ?? {} }
    }, [])

    useEffect(() => {
        if (!activeCourseId) return
        let isCancelled = false
        void fetchOverview(activeCourseId).then((ok) => {
            if (!ok && !isCancelled) toast.error('Could not load course curriculum.')
        })
        loadHabitLogs(activeCourseId)
            .then((logs) => {
                if (!isCancelled) setHabitLogs(logs)
            })
            .catch(() => undefined)
        return () => {
            isCancelled = true
        }
    }, [activeCourseId, fetchOverview, loadHabitLogs])

    const handleHabitCheckin = async (logType: HabitLogType, dayNumber: number): Promise<void> => {
        if (!activeCourseId) return
        try {
            setIsCheckingIn(true)
            await api.post('/api/learner-pack/habit-logs/checkin', {
                course_id: activeCourseId,
                log_type: logType,
                day_number: dayNumber,
                checkin_date: localDateIso(),
            })
            toast.success(`Day ${dayNumber} ticked`)
            setHabitLogs(await loadHabitLogs(activeCourseId))
        } catch (error) {
            toast.error(errorDetail(error) ?? 'Could not tick this day.')
        } finally {
            setIsCheckingIn(false)
        }
    }

    const handleHabitReflection = async (logType: HabitLogType, text: string): Promise<boolean> => {
        if (!activeCourseId) return false
        try {
            setIsCheckingIn(true)
            await api.post('/api/learner-pack/habit-logs/reflection', { course_id: activeCourseId, log_type: logType, text })
            toast.success('Reflection submitted')
            setHabitLogs(await loadHabitLogs(activeCourseId))
            return true
        } catch (error) {
            toast.error(errorDetail(error) ?? 'Could not submit your reflection.')
            return false
        } finally {
            setIsCheckingIn(false)
        }
    }

    if (!overview) {
        if (!isLoadingOverview) return null
        return (
            <Card aria-busy="true">
                <CardContent className="p-8 space-y-4">
                    <Skeleton className="h-6 w-1/3" />
                    <Skeleton className="h-4 w-1/2" />
                    <Skeleton className="h-32 w-full rounded-xl" />
                </CardContent>
            </Card>
        )
    }

    const courseId = overview.courseId
    const totalTuts = overview.tutorials.length
    const completedTuts = overview.tutorials.filter(tutorial => isTutorialCompleted(courseId, tutorial)).length
    const progressPercent = totalTuts > 0 ? Math.round((completedTuts / totalTuts) * 100) : 0

    const nextIncompleteTutorial = overview.tutorials.find(tutorial => !isTutorialCompleted(courseId, tutorial))
    const nextStep = nextIncompleteTutorial ? getNextStep(courseId, nextIncompleteTutorial) : null
    const allCompleted = totalTuts > 0 && !nextIncompleteTutorial
    const guide = overview.guide
    const currentWeek = nextIncompleteTutorial?.week

    return (
        <div className="space-y-6">
            <Card className="border border-border/80 bg-card shadow-xs overflow-hidden py-0 gap-0">
                <div className="h-1 bg-gradient-to-r from-primary via-primary-light to-primary/20" aria-hidden="true" />
                <CardContent className="p-5 sm:p-7 flex flex-wrap items-center gap-4 sm:gap-6">
                    <ProgressRing
                        percent={progressPercent}
                        label={`${completedTuts} of ${totalTuts} tutorials completed`}
                    />
                    <div className="min-w-0 space-y-1">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">
                            Your course
                        </p>
                        <h2 className="text-xl sm:text-2xl font-bold tracking-tight text-foreground font-sans truncate">
                            {overview.title}
                        </h2>
                        <p className="text-xs sm:text-sm text-muted-foreground">
                            <span className="font-mono font-semibold text-foreground">{completedTuts}</span> of{' '}
                            <span className="font-mono font-semibold text-foreground">{totalTuts}</span> tutorials completed
                            <span className="hidden sm:inline"> · {overview.totalWeeks}-week curriculum</span>
                        </p>
                    </div>
                    {hasCourseContentPage(courseId) && (
                        <Button
                            asChild
                            variant="outline"
                            size="sm"
                            className="w-full sm:w-auto sm:ml-auto min-h-11 sm:min-h-9 gap-1.5 px-3 text-xs font-semibold cursor-pointer transition duration-200 ease-in-out"
                        >
                            <Link to={courseContentPath(courseId)}>
                                <LayoutList className="size-4 text-primary" />
                                See all course content
                            </Link>
                        </Button>
                    )}
                </CardContent>

                {nextIncompleteTutorial && nextStep && (
                    <div className="border-t border-border/80 bg-primary/[0.04] px-5 sm:px-7 py-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                        <div className="space-y-1 min-w-0">
                            <div className="flex items-center gap-2 text-xs text-muted-foreground font-medium flex-wrap">
                                <span className="inline-flex items-center gap-1.5 font-semibold text-primary">
                                    <span className="size-1.5 rounded-full bg-primary" aria-hidden="true" />
                                    Up next
                                </span>
                                <span aria-hidden="true">·</span>
                                <span>Week {nextIncompleteTutorial.week}</span>
                                <span aria-hidden="true">·</span>
                                <span className="text-foreground/90">{nextStep.stepLabel}</span>
                            </div>
                            <h3 className="text-base sm:text-lg font-bold text-foreground truncate">
                                <span className="font-mono text-muted-foreground mr-1.5">#{nextIncompleteTutorial.number}</span>
                                {nextIncompleteTutorial.title}
                            </h3>
                        </div>
                        <Button
                            asChild
                            size="lg"
                            className="font-semibold text-sm gap-2 shrink-0 w-full sm:w-auto min-h-11 transition duration-200 ease-in-out"
                        >
                            <Link to={tutorialPath(courseId, nextIncompleteTutorial.number, nextStep.step)}>
                                {nextStep.isStarted ? 'Continue' : 'Start lesson'}
                                <ArrowRight className="size-4" />
                            </Link>
                        </Button>
                    </div>
                )}

                {allCompleted && (
                    <div className="border-t border-success/25 bg-success/[0.05] px-5 sm:px-7 py-4 flex items-center gap-3">
                        <CheckCircle2 className="size-5 text-success shrink-0" />
                        <div>
                            <h3 className="text-sm font-bold text-foreground">All tutorials completed</h3>
                            <p className="text-xs text-muted-foreground">You have finished all {totalTuts} tutorials in this course.</p>
                        </div>
                    </div>
                )}
            </Card>

            <CourseMaterialsCard courseId={courseId} urls={overview.materials} />

            {guide && <CourseGuideCard guide={guide} defaultOpen={completedTuts === 0} />}

            <ol className="space-y-3">
                {Array.from({ length: overview.totalWeeks }, (_, index) => index + 1).map((weekNum) => {
                    const tutorials = overview.tutorials.filter(tutorial => tutorial.week === weekNum)
                    const weekLogs = getWeekLogs(overview.habitMilestones, weekNum)
                    const weekAssessments = (overview.assessments ?? []).filter(assessment => assessment.weekDue === weekNum)
                    const completedInWeek = tutorials.filter(tutorial => isTutorialCompleted(courseId, tutorial)).length
                    const submittedInWeek = weekAssessments.filter(assessment => assessment.submission).length
                    const reflectionsDue = weekLogs.filter(log => log.reflection?.week === weekNum)
                    const reflectionsDone = reflectionsDue.filter(log => habitLogs.reflections[log.logType]).length
                    const weekItems = tutorials.length + weekAssessments.length + reflectionsDue.length
                    const weekItemsDone = completedInWeek + submittedInWeek + reflectionsDone
                    const isWeekCompleted = weekItems > 0 && weekItemsDone === weekItems
                    const isCurrentWeek = currentWeek === weekNum
                    const weekModules = moduleLabel(getGuideWeek(guide, weekNum)?.modules ?? [])
                    const weekLiveSessions = getWeekLiveSessions(guide, weekNum)
                    const weekNotes = getWeekNotes(guide, weekNum, (overview.assessments ?? []).length > 0)
                    const isWeekOpen = openWeeks[weekNum] ?? (opensAllWeeks || isCurrentWeek)
                    const isUpcoming = currentWeek !== undefined && weekNum > currentWeek && !isWeekCompleted
                    const weekPercent = weekItems > 0 ? Math.round((weekItemsDone / weekItems) * 100) : 0
                    const dueLabel = weekAssessments.map(assessmentLabel).join(' and ')

                    return (
                        <li key={weekNum} className="relative pl-12">
                            {weekNum < overview.totalWeeks && (
                                <span
                                    aria-hidden="true"
                                    className={cn(
                                        'absolute left-[17px] top-[58px] -bottom-[26px] w-0.5 rounded-full transition-colors duration-500 ease-in-out',
                                        isWeekCompleted ? 'bg-success' : 'bg-border'
                                    )}
                                />
                            )}
                            <div className="absolute left-0 top-[18px] rounded-full bg-background">
                                <ProgressRing
                                    percent={weekPercent}
                                    size={36}
                                    strokeWidth={3}
                                    label={`Week ${weekNum}: ${weekItemsDone} of ${weekItems} items done`}
                                >
                                    {isWeekCompleted ? (
                                        <Check className="size-4 text-success" strokeWidth={3} />
                                    ) : (
                                        <span className={cn('text-[10px]', isCurrentWeek ? 'text-primary' : isUpcoming ? 'text-muted-foreground' : 'text-foreground')}>
                                            W{weekNum}
                                        </span>
                                    )}
                                </ProgressRing>
                            </div>
                        <Card
                            className={cn(
                                'relative border py-0 gap-0 overflow-hidden transition-all duration-200 ease-in-out',
                                isWeekCompleted
                                    ? 'border-success/30 bg-success/[0.02]'
                                    : isCurrentWeek
                                        ? 'border-primary/40 shadow-sm'
                                        : 'border-border hover:border-primary/25'
                            )}
                        >
                            {isCurrentWeek && <span aria-hidden="true" className="absolute inset-y-0 left-0 w-1 bg-primary" />}
                            <Collapsible
                                open={isWeekOpen}
                                onOpenChange={(open) => setOpenWeeks(prev => ({ ...prev, [weekNum]: open }))}
                            >
                                <CollapsibleTrigger asChild>
                                    <button
                                        type="button"
                                        className={cn(
                                            'w-full flex items-center justify-between gap-3 p-4 text-left cursor-pointer transition-colors duration-200 ease-in-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring',
                                            isCurrentWeek ? 'bg-primary/[0.05] hover:bg-primary/[0.08]' : 'hover:bg-muted/30'
                                        )}
                                    >
                                        <div className="flex items-center gap-3 min-w-0">
                                            <div className="min-w-0">
                                                <h3 className={cn('text-sm font-semibold', isUpcoming ? 'text-foreground/70' : 'text-foreground')}>
                                                    {getWeekTopic(weekNum, courseId, guide)}
                                                </h3>
                                                <p className="text-xs text-muted-foreground">
                                                    {weekModules && <>{weekModules}<span aria-hidden="true"> · </span></>}
                                                    {tutorials.length > 0 ? (
                                                        <>
                                                            {tutorialRangeLabel(tutorials)}
                                                            <span aria-hidden="true"> · </span>
                                                            <span className="font-mono">{completedInWeek}</span> of{' '}
                                                            <span className="font-mono">{tutorials.length}</span> completed
                                                            {dueLabel && <span className="text-teal font-medium"> · {dueLabel} due</span>}
                                                        </>
                                                    ) : dueLabel ? (
                                                        <span className="text-teal font-medium">{dueLabel} due{isCurrentWeek && ' this week'}</span>
                                                    ) : (
                                                        getGuideWeek(guide, weekNum)?.videos ?? 'No new videos'
                                                    )}
                                                    {isCurrentWeek && <span className="sm:hidden text-primary font-semibold"> · Current week</span>}
                                                </p>
                                            </div>
                                        </div>
                                        <div className="flex items-center gap-2 shrink-0">
                                            {isCurrentWeek && (
                                                <Badge variant="outline" className="hidden sm:inline-flex text-[11px] font-semibold bg-primary/10 text-primary border-primary/25">
                                                    Current week
                                                </Badge>
                                            )}
                                            {weekLiveSessions.map(session => (
                                                <Badge key={session.number} variant="outline" className="hidden sm:inline-flex text-[11px] font-medium bg-muted/50 text-muted-foreground border-border">
                                                    Live session {session.number}
                                                </Badge>
                                            ))}
                                            <ChevronDown className={cn('size-4 text-muted-foreground transition-transform duration-200 ease-in-out', isWeekOpen && 'rotate-180')} />
                                        </div>
                                    </button>
                                </CollapsibleTrigger>

                                <CollapsibleContent className="px-4 pb-4 pt-1 space-y-3">
                                    {tutorials.map(tutorial => (
                                        <TutorialRow
                                            key={tutorial.id}
                                            courseId={courseId}
                                            tutorial={tutorial}
                                            isUpNext={tutorial.id === nextIncompleteTutorial?.id}
                                            xpRewards={overview.xpRewards}
                                        />
                                    ))}

                                    {weekAssessments.map(assessment => (
                                        <AssessmentRow
                                            key={assessment.id}
                                            courseId={courseId}
                                            assessment={assessment}
                                            isDueThisWeek={isCurrentWeek}
                                        />
                                    ))}

                                    {weekLiveSessions.map(session => (
                                        <WeekNote key={`live-${session.number}`} icon={Video} title={`Live session ${session.number}`} text={session.text} />
                                    ))}

                                    {weekLogs.map(log => (
                                        <HabitLogCard
                                            key={log.logType}
                                            log={log}
                                            weekNumber={weekNum}
                                            checkins={habitLogs.logs[log.logType] ?? []}
                                            reflection={habitLogs.reflections[log.logType]}
                                            isBusy={isCheckingIn}
                                            onCheckin={day => handleHabitCheckin(log.logType, day)}
                                            onSubmitReflection={text => handleHabitReflection(log.logType, text)}
                                        />
                                    ))}

                                    {weekNotes.map(note => (
                                        <WeekNote key={note} icon={Info} title={note} />
                                    ))}
                                </CollapsibleContent>
                            </Collapsible>
                        </Card>
                        </li>
                    )
                })}
            </ol>
        </div>
    )
}
