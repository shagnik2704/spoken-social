// ============================================================
// Spoken Social — Shared Types
// ============================================================
// All types live here. Components import from '@/types'.
// This prevents the same type being redefined in 5 files.
// ============================================================

// ----- User & Auth -----

export type UserRole = 'student' | 'coordinator' | 'admin'

export interface User {
    id: string
    username: string
    displayName: string
    email: string
    bio: string
    departmentYear: string
    location: string
    website: string
    level: number
    levelTitle: string
    xpTotal: number
    xpForNextLevel: number
    xpToday: number
    xpThisWeek: number
    followers: number
    following: number
    postsCount: number
    role: UserRole
    effectiveRole: UserRole
    isImpersonating: boolean
    collegeId?: string | null
}

// ----- Courses -----

export type CourseStatus = 'in_progress' | 'completed' | 'not_started' | 'terminated'

export interface Course {
    id: string
    title: string
    status: CourseStatus
    progressPercent: number
    completedAt?: string | null
    forumCategory?: string | null
    batchId?: string | null
    batchName?: string | null
    batchStatus?: string
    batches?: Array<{
        id: string
        name?: string
        status?: string
        is_active?: boolean
        startDate?: string
        endDate?: string
    }>
    uiLayout?: 'standard_tracker' | 'learner_pack' | string
}

// ----- Badges -----

export interface Badge {
    id: string
    name: string
    description: string
    icon: string
    color: string
    earnedAt?: string | null
}

// ----- Posts & Feed -----

export type PostType = 'achievement' | 'question' | 'discussion' | 'milestone'

export interface Post {
    id: string
    author: {
        id: string
        name: string
        username: string
        level: number
        title: string
    }
    type: PostType
    content: string
    courseId?: string
    timestamp: string
    createdAt: number
    likes: number
    comments: number
    shares: number
    isLiked: boolean
    isBookmarked: boolean
    tags?: string[]
}

// ----- Leaderboard -----

export interface LeaderboardUser {
    id: string
    rank: number
    name: string
    username: string
    level: number
    levelTitle: string
    xp: number
    isCurrentUser: boolean
}

/**
 * The leaderboard endpoint returns an envelope rather than a bare array, so a
 * caller can page through the board and — crucially — see their own standing
 * even when they fall outside the page. The top-100 cutoff sits well above most
 * students' XP, so `yourEntry` is the only way the majority ever see a rank.
 * `yourRank` is null for students with no XP: they aren't ranked yet.
 */
export interface LeaderboardResponse {
    scope: { type: string; id: string | null; name: string | null }
    window: string
    windowStart: string | null
    entries: LeaderboardUser[]
    total: number
    limit: number
    offset: number
    yourRank: number | null
    yourEntry: LeaderboardUser | null
    generatedAt: string
}

// ----- Activity -----

export type ActivityType = 'achievement' | 'post' | 'badge' | 'course' | 'answer' | 'earned_badge' | 'completed_tutorial' | 'posted'

export interface Activity {
    id: string
    type: ActivityType
    text: string
    time: string
}



// ----- Upcoming Events -----

export type EventType = 'test' | 'workshop'

export interface UpcomingEvent {
    id: string
    type: EventType
    title: string
    date: string
    daysAway: number
    location: string
}

// ----- Trending & Suggestions -----

export interface TrendingTopic {
    tag: string
    posts: number
}

export interface SuggestedUser {
    name: string
    username: string
    title: string
    level: number
}

// ----- Stats -----

export interface ProfileStat {
    label: string
    value: string
    iconKey: string
    color: string
}

// Tutorial

export type RadioValue = 'yes' | 'no' | null

export type TutorialField = 'watched' | 'practiced' | 'assignmentDone' | 'forumAsked' | 'forumAnswered' | 'minitaskOpted'

export interface Tutorial {
    id: string
    number: number
    title: string
    status: string
    completed: boolean
    watched: RadioValue
    practiced: RadioValue
    assignmentDone: RadioValue
    forumAsked: RadioValue
    forumAnswered: RadioValue
    minitaskOpted: RadioValue
    activityDone?: RadioValue | boolean
    readingDone?: RadioValue | boolean
    xpEarned: number
}

// ----- Forum Activity (verified via webhooks) -----

export interface ForumPost {
    id: number
    forumPostId: number
    activityType: 'question' | 'answer'
    title: string | null
    forumUrl: string
    postedAt: string | null
    xpAwarded: boolean
    xpAmount: number
}

export type ForumActivityMap = Record<string, ForumPost[]>

// ----- Learner Pack Types -----

export interface QuizOption {
    id: string
    text: string
}

export interface QuizQuestionData {
    id: string
    questionNumber: number
    questionText: string
    options: QuizOption[]
    selectedOption?: string
    correctOption?: string
    explanation?: string
    isCorrect?: boolean
}

export interface TutorialContentData {
    weekNumber: number
    readingTitle: string
    readingMarkdown: string
    readingTimeMinutes: number
    tryItInstructions: string
    reflectionPrompt: string
    reflectionMinSentences: number
    keyTerms: { term: string; meaning: string }[]
    readMore: unknown[]
    assignmentInstructions?: string | null
}

export interface LearnerPackTutorialDetail {
    tutorialId: string
    tutorialNumber: number
    title: string
    courseId: string
    forumCategory?: string | null
    videoUrl?: string | null
    videoPosterUrl?: string | null
    videoPageUrl?: string | null
    videoDurationSeconds?: number | null
    codeFilesUrl?: string | null
    instructionSheetUrl?: string | null
    installationSheetUrl?: string | null
    assignmentUrl?: string | null
    assignmentInstructions?: string | null
    content: TutorialContentData | null
    quiz: {
        hasAttempted: boolean
        score: number | null
        totalQuestions: number
        passed: boolean
        submittedAt: string | null
        questions: QuizQuestionData[]
    }
    userReflection: {
        reflectionText: string
        submissionType?: string | null
        imageUrl?: string | null
        wordCount: number
        submittedAt: string
    } | null
    userTutorial: Tutorial
}

export interface LearnerPackOverviewTutorial {
    id: string
    number: number
    title: string
    week: number
    hasContent: boolean
    readingTitle?: string
    readingTimeMinutes?: number
    videoUrl?: string | null
    videoPosterUrl?: string | null
    hasVideo?: boolean
    hasCodeFiles?: boolean
    hasInstructionSheet?: boolean
    hasAssignment?: boolean
    userProgress: {
        watched: boolean
        readingCompleted: boolean
        reflectionSubmitted: boolean
        reflectionWordCount: number
        assignmentDone?: boolean
        activityDone?: boolean
        practiced?: boolean
        quizPassed: boolean
        quizScore: number | null
        status: string
        xpEarned: number
    }
}

export type HabitLogType = 'emotion' | 'belief' | 'empathy' | 'breathing' | 'portfolio'

export interface HabitLogReflectionSpec {
    week: number
    minWords: number
    maxWords: number
    prompts: string[]
    note: string
}

/** A log kept in the learner's private notebook, ticked on the days they write in it. `days` is null when open-ended. */
export interface HabitMilestone {
    logType: HabitLogType
    title: string
    startWeek: number
    endWeek: number
    days: number | null
    instructions: string
    reflection: HabitLogReflectionSpec | null
}

export interface CourseMaterialUrls {
    codeFilesUrl?: string | null
    instructionSheetUrl?: string | null
    installationSheetUrl?: string | null
}

export interface XpRewards {
    watched: number
    activityDone: number
    assignmentDone: number
    practiced: number
    forumAsked: number
    forumAnswered: number
}

export interface LearnerPackOverview {
    courseId: string
    title: string
    uiLayout: string
    forumCategory?: string | null
    xpRewards?: XpRewards
    totalWeeks: number
    tutorials: LearnerPackOverviewTutorial[]
    habitMilestones: HabitMilestone[]
    materials?: CourseMaterialUrls
    assessments?: AssessmentSummary[]
    guide?: CourseGuide | null
}

export interface CourseGuideWeek {
    week: number
    topic: string
    modules: number[]
    videos: string
    alsoThisWeek: string
}

export interface CourseGuideModule {
    number: number
    title: string
    summary: string[]
    tutorials: number[]
    weeks: number[]
}

export interface CourseGuideLabs {
    text: string[]
    items: Array<{ name: string; covers: string; week: string }>
}

export interface CourseGuideHours {
    total: string | null
    intro: string | null
    rows: Array<{ activity: string; hours: string; submit: string | null }>
}

export interface CourseGuideAudience {
    items: string[]
    note: string | null
    roles: string[]
}

export interface CourseGuide {
    intro?: string | null
    needs?: string[]
    stepsNote?: string | null
    labs?: CourseGuideLabs | null
    examNote?: string | null
    typing?: string | null
    facts?: Array<{ label: string; value: string }>
    about?: string | null
    outcomesIntro?: string | null
    outcomes?: string[]
    outcomesNote?: string | null
    skillsMap?: Array<{ module: string; lifeSkills: string; workSkills: string }>
    audience?: CourseGuideAudience | null
    hours?: CourseGuideHours | null
    certificate?: string | null
    marks: Array<{ what: string; marks: string; how: string }>
    passRule?: string | null
    safetyRules: Array<{ title: string; text: string }>
    weeks: CourseGuideWeek[]
    modules: CourseGuideModule[]
    liveSessions: Array<{ number: number; week?: number; text: string }>
    liveSessionNote?: string | null
    revision?: { intro: string; items: string[] } | null
    finalExam?: string | null
    steps?: string[]
    logsIntro?: string[]
    support?: string[]
    logs?: HabitMilestone[]
}

export interface HabitLogCheckinItem {
    id: string
    dayNumber: number
    checkinDate: string
}

export interface HabitLogReflection {
    text: string
    submittedAt: string | null
}

export interface HabitLogsResponse {
    courseId: string
    logs: Partial<Record<HabitLogType, HabitLogCheckinItem[]>>
    reflections: Partial<Record<HabitLogType, HabitLogReflection>>
}

export type AssessmentKind = 'lab' | 'capstone'

export interface AssessmentSubmissionSummary {
    status: string
    submittedAt: string | null
    score: number | null
    feedback: string | null
    reviewedAt: string | null
}

export interface AssessmentSubmission extends AssessmentSubmissionSummary {
    text: string
    linkUrl: string | null
    fileUrl: string | null
    fileName: string | null
}

export interface AssessmentSummary {
    id: string
    key: string
    kind: AssessmentKind
    number: number | null
    title: string
    weekDue: number
    covers: string | null
    submission: AssessmentSubmissionSummary | null
}

export interface AssessmentDetail extends Omit<AssessmentSummary, 'submission'> {
    instructionsMarkdown: string
    submission: AssessmentSubmission | null
}

