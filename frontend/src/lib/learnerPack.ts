import { BookOpen, FileText, FolderArchive, Wrench, type LucideIcon } from 'lucide-react'
import type { AssessmentSummary, CourseGuide, CourseGuideWeek, CourseMaterialUrls, HabitMilestone, LearnerPackOverviewTutorial, QuizOption, RadioValue, XpRewards } from '@/types'

export type TutorialStepId = 'video' | 'reading' | 'activity' | 'assignment' | 'quiz'

const TUTORIAL_STEP_IDS: readonly TutorialStepId[] = ['video', 'reading', 'activity', 'assignment', 'quiz']

export const isTutorialStepId = (value?: string): value is TutorialStepId =>
    TUTORIAL_STEP_IDS.includes(value as TutorialStepId)

export const LINUX_COURSE_ID = 'linux'
export const CREATIVE_AI_COURSE_ID = 'being-creative-with-ai'
export const INTERACTIVE_AI_COURSE_ID = 'interactive-ai-tools'
export const EMPATHY_COURSE_ID = 'empathy-growth-mindset'
export const DEEP_LEARNING_COURSE_ID = 'deep-learning-frameworks'
const SETUP_TUTORIAL_COUNT = 2

export const QUIZ_PASS_SCORE = 3
export const TERMINAL_MAX_CHARS = 20000
export const SCREENSHOT_MAX_BYTES = 5 * 1024 * 1024

export const isLinuxCourse = (courseId?: string | null): boolean => courseId === LINUX_COURSE_ID
export const isCreativeAiCourse = (courseId?: string | null): boolean => courseId === CREATIVE_AI_COURSE_ID
export const isInteractiveAiCourse = (courseId?: string | null): boolean => courseId === INTERACTIVE_AI_COURSE_ID
export const isEmpathyCourse = (courseId?: string | null): boolean => courseId === EMPATHY_COURSE_ID
export const isDeepLearningCourse = (courseId?: string | null): boolean => courseId === DEEP_LEARNING_COURSE_ID
export const hasPracticeSubmission = (courseId?: string | null): boolean =>
    isCreativeAiCourse(courseId) || isInteractiveAiCourse(courseId) || isDeepLearningCourse(courseId)

export const isSetupTutorial = (courseId: string | null | undefined, tutorialNumber: number): boolean =>
    isLinuxCourse(courseId) && tutorialNumber <= SETUP_TUTORIAL_COUNT

export const isDone = (value: RadioValue | boolean | undefined): boolean => value === true || value === 'yes'

const LINUX_WEEK_TOPICS: Record<number, string> = {
    1: 'VirtualBox & Ubuntu Linux Installation',
    2: 'Ubuntu Desktop, Synaptic & Lab 1',
    3: 'Basic Commands, Date & Time',
    4: 'Command Structure, Utilities & Lab 2',
    5: 'File System & Regular Files',
    6: 'Streams, Pipes, Processes & Lab 3',
    7: 'Linux Environment & System Administration',
    8: 'Permissions, Ownership & Lab 4',
    9: 'Simple Filters & Introduction to grep',
    10: 'Mastering grep & Introduction to sed',
    11: 'sed Text Editing, Lab 5 & Capstone Start',
    12: 'Capstone Project Submission & Final Exam Revision',
}

const INTERACTIVE_AI_WEEK_TOPICS: Record<number, string> = {
    1: 'Getting Started with Jupyter & Libraries',
    2: 'Jupyter Kernels, Markdown & Lab 1',
    3: 'Loading CSV Datasets & Visual Graphs',
    4: 'Interactive Experimentation & Debugging',
    5: 'Basic Learning Workflows, Project Structure & Lab 2',
    6: 'VS Code Setup, Files & Folders',
    7: 'Integrated Terminal, Extensions & Python Workflow',
    8: 'Debugging Applications & Lab 3',
    9: 'Git Version Control, Multiple Files & Refactoring',
    10: 'GitHub Integration & Student Result System',
    11: 'Lab 4, Capstone Start & Live Session 2',
    12: 'Capstone Project & Final Exam Revision',
}

const DEEP_LEARNING_WEEK_TOPICS: Record<number, string> = {
    1: 'Python Basics: IPython, Operators, Strings & Lists',
    2: 'Sequences, Dictionaries, Sets & Lab 1',
    3: 'Control Flow, Functions, Debugging & Lab 2',
    4: 'Plotting with Matplotlib, Modules & Scripts',
    5: 'NumPy Arrays, Matrices & Image Manipulation',
    6: 'Files, Data Parsing, Statistics, Fitting & Lab 3',
    7: 'PyTorch Tensors, Tables & Calculations',
    8: 'Tensor Indexing, Reshaping & DataLoaders',
    9: 'Optimizers, Training Loops, Evaluation & Loss Curves',
    10: 'Debugging, Saving Models, GPUs & Lab 4',
    11: 'TensorFlow Tensors, Datasets, Models & Capstone Start',
    12: 'Training, MNIST Model, Capstone & Final Exam Revision',
}

export const getGuideWeek = (guide: CourseGuide | null | undefined, weekNumber: number): CourseGuideWeek | undefined =>
    guide?.weeks.find(week => week.week === weekNumber)

// These guides give each week its module name, so neighbouring weeks repeat; the per-week titles win.
const WEEK_TOPICS_OVER_GUIDE: Record<string, Record<number, string>> = {
    [INTERACTIVE_AI_COURSE_ID]: INTERACTIVE_AI_WEEK_TOPICS,
    [DEEP_LEARNING_COURSE_ID]: DEEP_LEARNING_WEEK_TOPICS,
}

export const getWeekTopic = (weekNumber: number, courseId?: string | null, guide?: CourseGuide | null): string => {
    const courseTopic = courseId ? WEEK_TOPICS_OVER_GUIDE[courseId]?.[weekNumber] : undefined
    if (courseTopic) return courseTopic
    const guideTopic = getGuideWeek(guide, weekNumber)?.topic
    if (guideTopic) return guideTopic
    if (isLinuxCourse(courseId)) {
        return LINUX_WEEK_TOPICS[weekNumber] || `Week ${weekNumber}`
    }
    return `Week ${weekNumber}`
}

export const moduleLabel = (modules: number[]): string => {
    if (modules.length === 0) return ''
    if (modules.length === 1) return `Module ${modules[0]}`
    return `Modules ${modules[0]}–${modules[modules.length - 1]}`
}

const SUBMISSION_NOTE = /^(?:Submit\s+)?(?:Lab \d+|the capstone project)$/i
const LOG_NOTE = /\b(?:log|journal|portfolio)\b/i

/** Schedule notes for a week that the week's own rows don't already show (submissions, logs and live sessions have rows). */
export const getWeekNotes = (guide: CourseGuide | null | undefined, weekNumber: number): string[] =>
    (getGuideWeek(guide, weekNumber)?.alsoThisWeek ?? '')
        .split(/\.\s+/)
        .map(note => note.replace(/\.$/, '').trim())
        .filter(note => note && !SUBMISSION_NOTE.test(note) && !/^Live session \d+$/i.test(note))
        .filter(note => !(guide?.logs?.length && LOG_NOTE.test(note)))

export const getWeekLogs = (logs: HabitMilestone[], weekNumber: number): HabitMilestone[] =>
    logs.filter(log => weekNumber >= log.startWeek && weekNumber <= log.endWeek)

export const localDateIso = (date: Date = new Date()): string =>
    `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`

export const countWords = (text: string): number => text.trim().split(/\s+/).filter(Boolean).length

export const getWeekLiveSessions = (guide: CourseGuide | null | undefined, weekNumber: number): CourseGuide['liveSessions'] =>
    guide?.liveSessions.filter(session => session.week === weekNumber) ?? []

export const resolveMediaUrl = (url?: string | null): string => {
    if (!url) return ''
    if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('blob:')) return url
    const apiUrl: string = import.meta.env.VITE_API_URL || ''
    if (apiUrl && !apiUrl.startsWith('/')) {
        return `${apiUrl.replace(/\/$/, '')}${url}`
    }
    return url
}

export interface ForumAskUrlOptions {
    courseId?: string | null
    forumCategory?: string | null
    courseTitle?: string | null
    tutorialTitle?: string | null
    videoUrl?: string | null
    videoPositionSeconds?: number
}

export const FORUM_SECOND_BUCKET = 10

const FORUM_CATEGORY_BY_SERIES: Record<string, string> = {
    '89': 'Python 3.4.3',
    '194': 'Linux Ubuntu',
    '197': 'Developing Empathy and Growth Mindset',
    '198': 'Being Creative with AI',
    '204': 'TensorFlow',
    '205': 'Jupyter Notebook',
    '206': 'PyTorch',
    '207': 'Visual Studio Code',
}

const forumCategoryForVideo = (videoUrl?: string | null): string | null => {
    const series = videoUrl?.match(/spoken-tutorial\.org\/media\/videos\/(\d+)\//)?.[1]
    return series ? FORUM_CATEGORY_BY_SERIES[series] ?? null : null
}

const FORUM_TUTORIAL_NAMES: Record<string, string> = {
    'Date and Time Commands in Linux': 'Date and Time Commands',
    'Jealousy and Admiration': 'Jealousy and admiration',
    'Generative AI': 'Introduction to Generative AI',
    'Lists and Dictionaries in Python': 'Lists and Dictionaries in Python using Colab',
    'Creating and Using a Gemini API Key': 'Creating and using a Gemini API Key',
    'RAG and its Uses': 'Rag and its Uses',
    'Understanding the RAG Pipeline': 'Understanding the RAG pipeline',
    'Setting up the RAG Environment': 'Setting up the RAG environment in Linux',
    'Building a Basic RAG System': 'Building a Basic RAG system',
    'Getting Started with IPython': 'Getting started with IPython',
    'Basic Datatypes and Operators': 'Basic datatypes and operators',
    'Input and Output': 'Input-output',
    'Getting Started with Strings': 'Getting started with strings',
    'Getting Started with Lists': 'Getting started with Lists',
    'Sequence Datatypes': 'Sequence datatypes',
    'Manipulating Strings': 'Manipulating strings',
    'Manipulating Lists': 'Manipulating lists',
    'Getting Started with Tuples': 'Getting started with tuples',
    'Getting Started with for': 'Getting started with for',
    'Using the plot Command Interactively': 'Using plot command interactively',
    'Embellishing a Plot': 'Embellishing a plot',
    'Saving Plots': 'Saving plots',
    'Multiple Plots': 'Multiple plots',
    'Additional Features of IPython': 'Additional features of IPython',
    'Getting Started with Arrays': 'Getting started with arrays',
    'Accessing Parts of Arrays': 'Accessing parts of arrays',
    'Image Manipulation using Arrays': 'Image manipulation using Arrays',
    'Getting Started with Files': 'Getting started with files',
    'Loading Data from Files': 'Loading Data From Files',
    'Parsing Data': 'Parsing data',
    'Other Types of Plots': 'Other Types Of Plots',
    'Least Square Fit': 'Least square fit',
    'Building the First Complete Training Loop': 'Building the Complete Training Loop',
    'Visualizing Learning Behaviour': 'Visualizing Learning Behaviour In PyTorch',
}

const forumTimeRanges = (positionSeconds: number): { minuteRange: string; secondRange: string } => {
    const total = Math.max(0, Math.floor(positionSeconds))
    const minute = Math.floor(total / 60)
    const second = Math.floor((total % 60) / FORUM_SECOND_BUCKET) * FORUM_SECOND_BUCKET
    return { minuteRange: `${minute}-${minute + 1}`, secondRange: `${second}-${second + FORUM_SECOND_BUCKET}` }
}

const courseForumCategory = (
    courseId?: string | null,
    forumCategory?: string | null,
    courseTitle?: string | null,
): string | null => {
    if (isLinuxCourse(courseId) || forumCategory?.toLowerCase() === 'linux' || courseTitle?.toLowerCase().includes('linux')) {
        return 'Linux Ubuntu'
    }
    if (forumCategory) return forumCategory.replace(/-/g, ' ')
    return courseTitle ?? null
}

export const getForumAskUrl = (options: ForumAskUrlOptions): string => {
    const {
        courseId,
        forumCategory,
        courseTitle,
        tutorialTitle,
        videoUrl,
        videoPositionSeconds = 0,
    } = options
    const { minuteRange, secondRange } = forumTimeRanges(videoPositionSeconds)

    const category = forumCategoryForVideo(videoUrl) ?? courseForumCategory(courseId, forumCategory, courseTitle)

    const parts: string[] = []
    if (category) {
        parts.push(`category=${encodeURIComponent(category)}`)
    }
    if (tutorialTitle) {
        parts.push(`tutorial=${encodeURIComponent(FORUM_TUTORIAL_NAMES[tutorialTitle] ?? tutorialTitle)}`)
    }
    parts.push(`minute_range=${encodeURIComponent(minuteRange)}`)
    parts.push(`second_range=${encodeURIComponent(secondRange)}`)

    return parts.length > 0
        ? `https://forums.spoken-tutorial.org/new-question/?${parts.join('&')}`
        : 'https://forums.spoken-tutorial.org/new-question/'
}

export const getForumCategoryUrl = (forumCategory?: string | null, courseTitle?: string | null, videoUrl?: string | null): string => {
    let category = forumCategoryForVideo(videoUrl) ?? forumCategory
    if (!category && courseTitle?.toLowerCase().includes('linux')) {
        category = 'Linux'
    }
    if (category) {
        return `https://forums.spoken-tutorial.org/filter/${encodeURIComponent(category.replace(/ /g, '-'))}/`
    }
    return 'https://forums.spoken-tutorial.org/'
}

export const coursePath = (courseId: string): string => `/courses/${courseId}`

export const isLessonPath = (pathname: string): boolean => /^\/courses\/[^/]+\/tutorials\//.test(pathname)

export const tutorialPath = (courseId: string, tutorialNumber: number, step?: TutorialStepId): string =>
    `${coursePath(courseId)}/tutorials/${tutorialNumber}${step ? `/${step}` : ''}`

export const getActivityLabel = (courseId: string | null | undefined, _tutorialNumber?: number): string => {
    if (isLinuxCourse(courseId)) return 'Assignment'
    if (hasPracticeSubmission(courseId)) return 'Practice task'
    return 'Activity & reflection'
}

export const isTutorialCompleted = (courseId: string | null | undefined, tutorial: LearnerPackOverviewTutorial): boolean => {
    const progress = tutorial.userProgress
    return (
        progress.status === 'completed' ||
        progress.quizPassed ||
        (isSetupTutorial(courseId, tutorial.number) && progress.reflectionSubmitted)
    )
}

export type OverviewStepKind = 'lesson' | 'setup' | 'lab' | 'activity' | 'assignment' | 'quiz'

export interface OverviewStep {
    kind: OverviewStepKind
    label: string
    done: boolean
}

const getActivityKind = (courseId: string | null | undefined, _tutorialNumber?: number): OverviewStepKind => {
    if (isLinuxCourse(courseId)) return 'assignment'
    return 'activity'
}

export const getOverviewSteps = (courseId: string | null | undefined, tutorial: LearnerPackOverviewTutorial): OverviewStep[] => {
    const progress = tutorial.userProgress
    const steps: OverviewStep[] = [
        { kind: 'lesson', label: 'Lesson', done: progress.watched },
        { kind: getActivityKind(courseId, tutorial.number), label: getActivityLabel(courseId, tutorial.number), done: progress.reflectionSubmitted },
    ]
    if (tutorial.hasAssignment) {
        steps.push({ kind: 'assignment', label: 'Assignment', done: Boolean(progress.assignmentDone) })
    }
    if (!isSetupTutorial(courseId, tutorial.number)) {
        steps.push({ kind: 'quiz', label: 'Quiz', done: progress.quizPassed })
    }
    return steps
}

export type XpFlag = 'watched' | 'activityDone' | 'assignmentDone' | 'practiced'
export type XpFlags = Record<XpFlag, boolean>

const STEP_XP_FLAGS: Record<TutorialStepId, XpFlag[]> = {
    video: ['watched'],
    reading: ['watched'],
    activity: ['activityDone', 'assignmentDone'],
    assignment: ['assignmentDone'],
    quiz: ['practiced'],
}

export interface TutorialXp {
    earned: number
    total: number
    forumBonus: number
    available: XpFlag[]
}

export const getTutorialXpFlags = (courseId: string | null | undefined, hasQuiz: boolean): XpFlag[] => {
    const flags: XpFlag[] = ['watched']
    if (!isLinuxCourse(courseId)) flags.push('activityDone')
    flags.push('assignmentDone')
    if (hasQuiz) flags.push('practiced')
    return flags
}

export const getTutorialXp = (rewards: XpRewards, available: XpFlag[], earned: XpFlags, serverXp: number): TutorialXp => {
    const coreEarned = available.reduce((sum, flag) => sum + (earned[flag] ? rewards[flag] : 0), 0)
    return {
        earned: coreEarned,
        total: available.reduce((sum, flag) => sum + rewards[flag], 0),
        forumBonus: Math.max(0, serverXp - coreEarned),
        available,
    }
}

export const getOverviewTutorialXp = (
    courseId: string | null | undefined,
    tutorial: LearnerPackOverviewTutorial,
    rewards: XpRewards,
): TutorialXp => {
    const progress = tutorial.userProgress
    return getTutorialXp(
        rewards,
        getTutorialXpFlags(courseId, !isSetupTutorial(courseId, tutorial.number)),
        {
            watched: progress.watched,
            activityDone: Boolean(progress.activityDone),
            assignmentDone: Boolean(progress.assignmentDone),
            practiced: Boolean(progress.practiced),
        },
        progress.xpEarned,
    )
}

export const getStepXp = (
    stepIds: TutorialStepId[],
    available: XpFlag[],
    earned: XpFlags,
    rewards: XpRewards,
): Partial<Record<TutorialStepId, number>> => {
    const result: Partial<Record<TutorialStepId, number>> = {}
    const claimed = new Set<XpFlag>()
    for (const stepId of stepIds) {
        for (const flag of STEP_XP_FLAGS[stepId]) {
            if (!available.includes(flag) || earned[flag] || claimed.has(flag)) continue
            claimed.add(flag)
            result[stepId] = (result[stepId] ?? 0) + rewards[flag]
        }
    }
    return result
}

export const withXp = (label: string, xp: number): string => (xp > 0 ? `${label} (+${xp} XP)` : label)

export interface NextStepInfo {
    stepLabel: string
    step: TutorialStepId
    isStarted: boolean
}

export const getNextStep = (courseId: string | null | undefined, tutorial: LearnerPackOverviewTutorial): NextStepInfo => {
    const progress = tutorial.userProgress
    if (isTutorialCompleted(courseId, tutorial)) {
        return { stepLabel: 'Review', step: 'video', isStarted: true }
    }
    if (!progress.watched) {
        return { stepLabel: 'Watch video', step: 'video', isStarted: false }
    }
    if (!progress.readingCompleted) {
        return { stepLabel: 'Reading notes', step: 'reading', isStarted: true }
    }
    if (!progress.reflectionSubmitted) {
        return { stepLabel: getActivityLabel(courseId, tutorial.number), step: 'activity', isStarted: true }
    }
    if (tutorial.hasAssignment && !progress.assignmentDone) {
        return { stepLabel: 'Assignment', step: 'assignment', isStarted: true }
    }
    return { stepLabel: 'Quiz', step: 'quiz', isStarted: true }
}

const optionText = (value: unknown): string => {
    if (typeof value === 'string') return value
    if (value && typeof value === 'object' && 'text' in value && typeof value.text === 'string') return value.text
    return ''
}

export const normalizeQuizOptions = (raw: unknown): QuizOption[] => {
    if (Array.isArray(raw)) {
        return raw.map((option: unknown) => {
            if (typeof option === 'string') return { id: option, text: option }
            const id = option && typeof option === 'object' && 'id' in option && typeof option.id === 'string' ? option.id : ''
            return { id, text: optionText(option) }
        })
    }
    if (raw && typeof raw === 'object') {
        return Object.entries(raw)
            .map(([id, value]) => ({ id, text: optionText(value) }))
            .sort((a, b) => a.id.localeCompare(b.id))
    }
    return []
}

export const fileNameFromUrl = (url: string): string => url.split('/').pop()?.split('?')[0] || url

export interface TryItInstructions {
    intro: string
    steps: string[]
    submit?: string
}

const TRY_IT_SUBMIT_RE = /\n*(?:\*\*)?What to submit[^:]*:(?:\*\*)?\s*([\s\S]+)$/i

export const parseTryItInstructions = (raw: string): TryItInstructions => {
    let body = raw
    let submit: string | undefined
    const submitMatch = TRY_IT_SUBMIT_RE.exec(raw)
    if (submitMatch) {
        submit = submitMatch[1].replace(/^\*\*\s*/, '').trim()
        body = raw.slice(0, submitMatch.index).trim()
    }
    const stepMarker = /(?:\*\*Step\s+\d+:\*\*|^\d+\.\s+)/m
    const firstStep = body.search(stepMarker)
    const steps = firstStep === -1 ? [] : body.slice(firstStep).split(stepMarker).map(part => part.trim()).filter(Boolean)
    if (steps.length > 0) return { intro: body.slice(0, firstStep).trim(), steps, submit }
    return { intro: '', steps: body ? [body] : [], submit }
}

export interface CourseMaterial {
    key: 'course-document' | 'code' | 'instruction' | 'installation'
    title: string
    format: 'ZIP' | 'PDF'
    description: string
    url: string
    isDownload: boolean
    icon: LucideIcon
}

export const buildMaterials = (urls?: CourseMaterialUrls | null): CourseMaterial[] => {
    if (!urls) return []
    const materials: CourseMaterial[] = []
    if (urls.codeFilesUrl) {
        const isTutorialSpecific = urls.codeFilesUrl.includes('tutorial-')
        materials.push({
            key: 'code',
            format: 'ZIP',
            title: isTutorialSpecific ? 'Lab practice files' : 'Course files',
            description: isTutorialSpecific ? 'Files used in this tutorial (.zip)' : 'Practice files used in the labs (.zip)',
            url: urls.codeFilesUrl,
            isDownload: true,
            icon: FolderArchive,
        })
    }
    if (urls.instructionSheetUrl) {
        materials.push({
            key: 'instruction',
            format: 'PDF',
            title: 'Instruction sheet',
            description: 'Command reference and lab guidelines (PDF)',
            url: urls.instructionSheetUrl,
            isDownload: false,
            icon: FileText,
        })
    }
    if (urls.installationSheetUrl) {
        materials.push({
            key: 'installation',
            format: 'PDF',
            title: 'Installation sheet',
            description: 'Step-by-step setup instructions (PDF)',
            url: urls.installationSheetUrl,
            isDownload: false,
            icon: Wrench,
        })
    }
    return materials
}

export const COURSE_CONTENT_PAGE_ENABLED = true

export const hasCourseContentPage = (courseId?: string | null): boolean =>
    COURSE_CONTENT_PAGE_ENABLED && isLinuxCourse(courseId)

export const courseContentPath = (courseId: string): string => `${coursePath(courseId)}/content`

const LINUX_COURSE_DOCUMENT: CourseMaterial = {
    key: 'course-document',
    format: 'PDF',
    title: 'Full course content',
    description: 'All 20 tutorials: readings, practice tasks, labs and quizzes (PDF)',
    url: '/downloads/courses/linux/Linux-Full-Course-Content.pdf',
    isDownload: false,
    icon: BookOpen,
}

export const buildCourseDocuments = (courseId: string | null | undefined, urls?: CourseMaterialUrls | null): CourseMaterial[] =>
    isLinuxCourse(courseId) ? [LINUX_COURSE_DOCUMENT, ...buildMaterials(urls)] : buildMaterials(urls)

const SPOKEN_TUTORIAL_FOSS: Record<string, string> = { '194': 'Linux+Ubuntu' }

export const spokenTutorialWatchUrl = (videoUrl?: string | null): string | null => {
    const match = videoUrl?.match(/^https:\/\/spoken-tutorial\.org\/media\/videos\/(\d+)\/\d+\/(.+)-English\.webm$/)
    const foss = match && SPOKEN_TUTORIAL_FOSS[match[1]]
    return foss ? `https://spoken-tutorial.org/watch/${foss}/${match[2].replace(/-/g, '+')}/English/` : null
}

export interface GuideVideo {
    key: string
    label: string
    title: string
    description: string
    durationLabel: string
    url: string
    thumbnailUrl: string
}

const GUIDE_VIDEOS: GuideVideo[] = [
    {
        key: 'side-by-side',
        label: 'Watch first',
        title: 'Side-by-Side Method',
        description: 'How to learn with Spoken Tutorials',
        durationLabel: '11:37',
        url: 'https://spoken-tutorial.org/watch/Spoken+Tutorial+Technology/Side+by+Side+Method/English/',
        thumbnailUrl: 'https://spoken-tutorial.org/media/videos/32/714/Side-by-Side-Method-Big.png',
    },
    {
        key: 'forums',
        label: 'Have doubts?',
        title: 'Spoken Tutorial Forums',
        description: 'How to use the forum',
        durationLabel: '12:48',
        url: 'https://spoken-tutorial.org/watch/Spoken+Tutorial+Technology/Spoken+Tutorial+Forums/English/',
        thumbnailUrl: 'https://spoken-tutorial.org/media/videos/32/1450/Spoken-Tutorial-Forums-Big.png',
    },
]

const isPractisedInSoftware = (courseId?: string | null): boolean =>
    isLinuxCourse(courseId) || isCreativeAiCourse(courseId) || isInteractiveAiCourse(courseId) || isDeepLearningCourse(courseId)

const hasForumGuide = (courseId?: string | null): boolean =>
    isPractisedInSoftware(courseId) || isEmpathyCourse(courseId)

export const getGuideVideos = (courseId?: string | null): GuideVideo[] =>
    GUIDE_VIDEOS.filter((video) => (video.key === 'side-by-side' ? isPractisedInSoftware(courseId) : hasForumGuide(courseId)))

export interface LabTaskItem {
    text: string
    commands: string[]
}

export interface LabTask {
    intro: string
    items: LabTaskItem[]
    submit: string
}

const TASK_PREAMBLE = /^This is the practice task for Tutorial \d+\.\s*/i
const SUBMIT_PREFIX = /^Submit:\s*/i
const COMMAND_LINE = /^(?:\$ |\.\/|[a-z]).{0,160}$/

const isCommandLine = (line: string): boolean => COMMAND_LINE.test(line) && !/[.:?!]$/.test(line)

export const parseLabTask = (raw: string): LabTask => {
    const task: LabTask = { intro: '', items: [], submit: '' }
    const paragraphs = raw.replace(/\r\n?/g, '\n').split(/\n\s*\n/).map(part => part.trim()).filter(Boolean)
    paragraphs.forEach((paragraph, index) => {
        if (SUBMIT_PREFIX.test(paragraph)) {
            task.submit = paragraph.replace(SUBMIT_PREFIX, '')
            return
        }
        const text = index === 0 ? paragraph.replace(TASK_PREAMBLE, '') : paragraph
        if (!text) return
        const lines = text.split('\n').map(line => line.trim()).filter(Boolean)
        if (lines.every(isCommandLine)) {
            const commands = lines.map(line => line.replace(/^\$ /, ''))
            const lastItem = task.items[task.items.length - 1]
            if (lastItem) lastItem.commands.push(...commands)
            else task.items.push({ text: task.intro, commands })
            if (!lastItem) task.intro = ''
            return
        }
        if (index === 0 && text !== paragraph) task.intro = text
        else task.items.push({ text, commands: [] })
    })
    return task
}

export const normalizeReadMore = (raw: unknown[] | null | undefined): string[] =>
    (raw ?? [])
        .map((item) => {
            if (typeof item === 'string') return item
            if (item && typeof item === 'object') {
                const record = item as Record<string, unknown>
                if (typeof record.text === 'string') return record.text
                const parts = [record.title, record.author, record.desc].filter((part): part is string => typeof part === 'string' && part.length > 0)
                return parts.join(' — ')
            }
            return ''
        })
        .map(text => text.trim())
        .filter(Boolean)

export const assessmentPath = (courseId: string, key: string): string => `${coursePath(courseId)}/assessments/${key}`

export const assessmentLabel = (assessment: Pick<AssessmentSummary, 'kind' | 'number'>): string =>
    assessment.kind === 'lab' && assessment.number ? `Lab ${assessment.number}` : 'Capstone project'

export const GEMINI_KEY_PATTERN = /AIza[0-9A-Za-z_-]{35}/
