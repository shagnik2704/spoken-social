import { EMPATHY_COURSE_ID, LINUX_COURSE_ID } from '@/lib/learnerPack'

export interface CourseWalkthrough {
    videoUrl: string
    posterUrl: string
    captionsUrl?: string
    durationLabel: string
    summary: string
    published: boolean
}

const WALKTHROUGHS: Record<string, CourseWalkthrough> = {
    [LINUX_COURSE_ID]: {
        videoUrl: '/walkthroughs/linux.mp4',
        posterUrl: '/walkthroughs/linux-poster.svg',
        durationLabel: '4:39',
        summary: 'Weeks, steps, XP and the forum',
        published: true,
    },
    [EMPATHY_COURSE_ID]: {
        videoUrl: '/walkthroughs/empathy-growth-mindset.mp4',
        posterUrl: '/walkthroughs/empathy-growth-mindset-poster.svg',
        durationLabel: '4:39',
        summary: 'Weeks, logs and the forum',
        published: true,
    },
}

export const getCourseWalkthrough = (courseId?: string | null): CourseWalkthrough | null => {
    if (!courseId) return null
    const walkthrough = WALKTHROUGHS[courseId]
    if (!walkthrough || !(walkthrough.published || import.meta.env.DEV)) return null
    return walkthrough
}

export const WALKTHROUGH_WATCHED_FRACTION = 0.8
