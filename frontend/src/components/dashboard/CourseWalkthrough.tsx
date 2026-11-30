import { useState } from 'react'
import { Play, PlayCircle, VideoOff, X } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogTitle } from '@/components/ui/dialog'
import { useWalkthroughSeen } from '@/hooks/useWalkthroughSeen'
import { getCourseWalkthrough, WALKTHROUGH_WATCHED_FRACTION, type CourseWalkthrough as Walkthrough } from '@/lib/walkthroughs'
import { cn } from '@/lib/utils'
import { useUserStore } from '@/store/userStore'

interface WalkthroughPlayerProps {
    walkthrough: Walkthrough
    courseTitle: string
    open: boolean
    onOpenChange: (open: boolean) => void
    onWatched: () => void
}

const WalkthroughPlayer: React.FC<WalkthroughPlayerProps> = ({ walkthrough, courseTitle, open, onOpenChange, onWatched }) => {
    const [failedUrl, setFailedUrl] = useState<string | null>(null)
    const hasFailed = failedUrl === walkthrough.videoUrl

    const handleTimeUpdate = (event: React.SyntheticEvent<HTMLVideoElement>): void => {
        const { currentTime, duration } = event.currentTarget
        if (duration > 0 && currentTime / duration >= WALKTHROUGH_WATCHED_FRACTION) onWatched()
    }

    return (
        <Dialog open={open} onOpenChange={onOpenChange}>
            <DialogContent showCloseButton={false} className="sm:max-w-4xl p-0 gap-0 overflow-hidden bg-card">
                <div className="flex items-center justify-between gap-3 pl-4 sm:pl-5 pr-1.5 py-1.5 border-b border-border">
                    <div className="min-w-0">
                        <DialogTitle className="text-sm font-semibold text-foreground truncate">{courseTitle} · Course tour</DialogTitle>
                        <DialogDescription className="text-xs text-muted-foreground truncate">{walkthrough.summary}</DialogDescription>
                    </div>
                    <DialogClose asChild>
                        <Button variant="ghost" size="icon" className="size-11 shrink-0 cursor-pointer transition duration-200 ease-in-out" aria-label="Close course tour">
                            <X className="size-4" />
                        </Button>
                    </DialogClose>
                </div>
                {hasFailed ? (
                    <div className="aspect-video flex flex-col items-center justify-center gap-2 bg-terminal text-terminal-fg px-6 text-center">
                        <VideoOff className="size-6 text-terminal-muted" aria-hidden="true" />
                        <p className="text-sm font-semibold">The course tour isn't available yet</p>
                        <p className="text-xs text-terminal-muted">Check back soon. Everything it covers is already on your dashboard.</p>
                    </div>
                ) : (
                    <video
                        key={walkthrough.videoUrl}
                        src={walkthrough.videoUrl}
                        poster={walkthrough.posterUrl}
                        controls
                        autoPlay
                        playsInline
                        preload="metadata"
                        onTimeUpdate={handleTimeUpdate}
                        onEnded={onWatched}
                        onError={() => setFailedUrl(walkthrough.videoUrl)}
                        className="block w-full aspect-video bg-terminal"
                    >
                        {walkthrough.captionsUrl && (
                            <track kind="captions" src={walkthrough.captionsUrl} srcLang="en" label="English" default />
                        )}
                    </video>
                )}
            </DialogContent>
        </Dialog>
    )
}

interface CourseWalkthroughProps {
    courseId?: string | null
    courseTitle?: string
    className?: string
}

export const CourseWalkthrough: React.FC<CourseWalkthroughProps> = ({ courseId, courseTitle, className }) => {
    const userId = useUserStore(state => state.user?.id)
    const walkthrough = getCourseWalkthrough(courseId)
    const [seen, markSeen] = useWalkthroughSeen(userId, courseId)
    const [isOpen, setIsOpen] = useState(false)

    if (!walkthrough) return null

    const openPlayer = (): void => setIsOpen(true)

    return (
        <>
            {seen ? (
                <div className={cn('shrink-0', className)}>
                    <Button
                        variant="outline"
                        size="sm"
                        onClick={openPlayer}
                        className="min-h-11 lg:min-h-9 gap-1.5 px-3 text-xs font-semibold cursor-pointer transition duration-200 ease-in-out"
                    >
                        <PlayCircle className="size-4 text-teal" />
                        Course tour
                        <span className="font-mono font-medium text-muted-foreground">{walkthrough.durationLabel}</span>
                    </Button>
                </div>
            ) : (
                <section
                    aria-label="Course tour"
                    className={cn(
                        'basis-full w-full max-w-3xl mx-auto rounded-2xl border border-primary/25 bg-card shadow-sm p-3 sm:p-4 transition-all duration-300 ease-in-out hover:border-primary/45',
                        className
                    )}
                >
                    <div className="grid grid-cols-[7.5rem_1fr] sm:grid-cols-[15rem_1fr] items-center gap-x-3.5 sm:gap-x-5 gap-y-3">
                        <button
                            type="button"
                            onClick={openPlayer}
                            aria-label={`Play the ${walkthrough.durationLabel} course tour`}
                            className="group relative block w-full sm:row-span-2 aspect-video rounded-xl overflow-hidden bg-terminal border border-border cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                        >
                            <img src={walkthrough.posterUrl} alt="" className="absolute inset-0 size-full object-cover" />
                            <span className="absolute inset-0 flex items-center justify-center bg-terminal/35 group-hover:bg-terminal/15 transition-colors duration-200 ease-in-out">
                                <span className="size-9 sm:size-12 rounded-full bg-white/95 text-terminal flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform duration-200 ease-in-out">
                                    <Play className="size-4 sm:size-5 fill-current translate-x-0.5" />
                                </span>
                            </span>
                            <span className="absolute right-1.5 bottom-1.5 px-1.5 py-0.5 rounded-md bg-terminal/80 text-terminal-fg font-mono text-[11px]">
                                {walkthrough.durationLabel}
                            </span>
                        </button>
                        <div className="min-w-0 space-y-0.5 sm:space-y-1 sm:self-end">
                            <p className="text-[10px] sm:text-[11px] font-semibold uppercase tracking-wider text-teal">New here? Start with this</p>
                            <h2 className="text-base sm:text-xl font-bold tracking-tight text-foreground">Take the course tour</h2>
                            <p className="text-xs sm:text-sm text-muted-foreground">{walkthrough.summary}</p>
                        </div>
                        <div className="col-span-2 sm:col-span-1 sm:col-start-2 sm:self-start flex items-center gap-2">
                            <Button
                                onClick={openPlayer}
                                className="flex-1 sm:flex-none min-h-11 sm:min-h-10 px-4 text-sm font-semibold cursor-pointer transition duration-200 ease-in-out"
                            >
                                <Play className="size-4 fill-current" />
                                Watch the tour
                            </Button>
                            <Button
                                variant="ghost"
                                onClick={markSeen}
                                className="min-h-11 sm:min-h-10 px-3 text-sm text-muted-foreground hover:text-foreground cursor-pointer transition duration-200 ease-in-out"
                            >
                                I've got it
                            </Button>
                        </div>
                    </div>
                </section>
            )}
            <WalkthroughPlayer
                walkthrough={walkthrough}
                courseTitle={courseTitle ?? 'Course'}
                open={isOpen}
                onOpenChange={setIsOpen}
                onWatched={markSeen}
            />
        </>
    )
}
