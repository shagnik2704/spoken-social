import { Link } from 'react-router-dom'
import { ArrowRight, Lock } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { useUserStore } from '@/store/userStore'

interface CourseAccessEndedProps {
    courseId?: string | null
    courseTitle?: string
}

export const CourseAccessEnded: React.FC<CourseAccessEndedProps> = ({ courseId, courseTitle }) => {
    const hasOtherOpenCourse = useUserStore(state => state.courses.some(course => course.id !== courseId && course.status !== 'terminated'))

    return (
        <section className="rounded-2xl border border-border bg-card p-6 sm:p-8 shadow-sm">
            <div className="mx-auto max-w-md flex flex-col items-center text-center gap-4">
                <span className="size-12 rounded-full bg-muted text-muted-foreground flex items-center justify-center">
                    <Lock className="size-5" aria-hidden="true" />
                </span>
                <div className="space-y-2">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-muted-foreground">Access ended</p>
                    <h2 className="text-xl font-bold tracking-tight text-foreground">
                        Your access to {courseTitle || 'this course'} has ended
                    </h2>
                    <p className="text-sm leading-6 text-muted-foreground">
                        Your SWAYAM Plus enrolment for this course is no longer active, so its tutorials and submissions are closed.
                        Everything you completed is saved. If you enrol again on SWAYAM Plus, open the course from there and you'll pick up where you left off.
                    </p>
                </div>
                {hasOtherOpenCourse && (
                    <Button asChild variant="outline" className="min-h-11 gap-1.5 cursor-pointer transition duration-200 ease-in-out">
                        <Link to="/landing">
                            Go to my other courses
                            <ArrowRight className="size-4" />
                        </Link>
                    </Button>
                )}
            </div>
        </section>
    )
}
