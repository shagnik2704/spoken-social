import { cn } from '@/lib/utils'
import { Echo, type EchoPose } from './Echo'

interface ErrorScreenProps {
    pose: EchoPose
    eyebrow: string
    title: string
    children: React.ReactNode
    actions?: React.ReactNode
    fullScreen?: boolean
    titleId?: string
}

export const ErrorScreen: React.FC<ErrorScreenProps> = ({ pose, eyebrow, title, children, actions, fullScreen = false, titleId }) => (
    <section
        className={cn(
            'flex items-center justify-center px-4 py-10 sm:py-16',
            fullScreen ? 'min-h-dvh bg-background text-foreground' : 'min-h-full'
        )}
    >
        <div className="w-full max-w-md flex flex-col items-center text-center gap-6">
            <Echo pose={pose} className="w-44 sm:w-52 h-auto" />
            <div className="space-y-2">
                <p className="font-mono text-xs font-semibold uppercase tracking-wider text-teal">{eyebrow}</p>
                <h1 id={titleId} className="text-2xl sm:text-3xl font-bold tracking-tight text-foreground">{title}</h1>
                <div className="text-sm sm:text-base leading-6 sm:leading-7 text-muted-foreground">{children}</div>
            </div>
            {actions && <div className="flex flex-col sm:flex-row items-stretch sm:items-center justify-center gap-2 w-full sm:w-auto">{actions}</div>}
        </div>
    </section>
)
